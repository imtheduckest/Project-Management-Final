"""Question answering over retrieved chunks. Every answer is built only from the sources and cites them."""
import logging
import re

from .ingest import SENTENCE_SPLIT
from .retrieval import Hit, tokenize

log = logging.getLogger("uvicorn.error")

FALLBACKS = {
    "en": (
        "I could not find a reliable answer to this question in the SDU documents available to me. "
        "Please contact the Student Service Center (SSC): ssc@sdu.edu.kz, weekdays 8:30-17:30."
    ),
    "ru": (
        "Я не нашёл надёжного ответа на этот вопрос в доступных мне документах SDU. "
        "Обратитесь в Student Service Center (SSC): ssc@sdu.edu.kz, по будням 8:30-17:30."
    ),
    "kk": (
        "Бұл сұраққа SDU құжаттарынан сенімді жауап таба алмадым. "
        "Student Service Center (SSC) бөліміне хабарласыңыз: ssc@sdu.edu.kz, жұмыс күндері 8:30-17:30."
    ),
}
FALLBACK = FALLBACKS["en"]
EXTRACTIVE_NOTE = {
    "ru": "Выдержка из официальных документов SDU (на английском): ",
    "kk": "SDU ресми құжаттарынан үзінді (ағылшын тілінде): ",
    "en": "",
}
LANGUAGE_NAMES = {"en": "English", "ru": "Russian", "kk": "Kazakh"}


def fallback(language: str) -> str:
    return FALLBACKS.get(language, FALLBACK)


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if s.strip()]


def extractive_answer(query: str, hits: list[Hit], max_sentences: int = 4) -> tuple[str, list[int]]:
    """Pick the sentences from the top chunks that share most words with the question.
    Returns the answer text with [n] markers and the list of used citation numbers."""
    q_tokens = set(tokenize(query))
    candidates = []  # (score, hit_rank, sentence_index, sentence)
    for rank, hit in enumerate(hits[:3]):
        for s_idx, sentence in enumerate(split_sentences(hit.chunk.text)):
            s_tokens = set(tokenize(sentence))
            overlap = len(q_tokens & s_tokens) / max(1, len(q_tokens))
            if overlap > 0:
                candidates.append((overlap - 0.05 * rank, rank, s_idx, sentence))
    if not candidates:
        first = split_sentences(hits[0].chunk.text)[:2]
        candidates = [(0.0, 0, i, s) for i, s in enumerate(first)]
    best = sorted(candidates, key=lambda c: -c[0])[:max_sentences]
    best.sort(key=lambda c: (c[1], c[2]))  # keep the natural order of the documents
    used: list[int] = []
    parts = []
    for _, rank, _, sentence in best:
        n = rank + 1
        used.append(n)
        parts.append(f"{sentence} [{n}]")
    return " ".join(parts), sorted(set(used))


def build_prompt(query: str, hits: list[Hit], language: str = "en", history: list[dict] | None = None) -> str:
    sources = "\n\n".join(f"[{i + 1}] {h.chunk.title} - {h.chunk.heading}\n{h.chunk.text}" for i, h in enumerate(hits[:4]))
    previous = ""
    if history:
        turns = "\n".join(f"Student: {h.get('q', '')}\nAssistant: {h.get('a', '')}" for h in history[-3:])
        previous = f"EARLIER IN THIS CONVERSATION:\n{turns}\n\n"
    return (
        "You are the SDU University knowledge assistant for students and staff. Use ONLY the sources below. "
        "Cite sources as [n] right after each statement. If the question can be answered with yes or no, start "
        "the answer with that one word followed by a period. Keep the answer short (2-5 sentences) and practical. "
        "If the sources do not contain the answer, say so and suggest contacting ssc@sdu.edu.kz. "
        f"Write the whole answer in {LANGUAGE_NAMES.get(language, 'English')}.\n\n"
        f"{previous}SOURCES:\n{sources}\n\nQUESTION: {query}"
    )


def _gemini_generate(prompt: str, api_key: str, model: str, timeout: float = 20.0) -> str:
    """Call the Google Gemini REST API (generateContent) without extra dependencies."""
    import json
    import urllib.request

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps(
        {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": 700}}
    ).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": api_key}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(part.get("text", "") for part in parts).strip()


def _anthropic_generate(prompt: str, api_key: str, model: str, client=None) -> str:
    if client is None:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(model=model, max_tokens=700, messages=[{"role": "user", "content": prompt}])
    return "".join(block.text for block in message.content if getattr(block, "text", None)).strip()


def llm_answer(
    query: str,
    hits: list[Hit],
    api_key: str,
    model: str,
    client=None,
    provider: str = "anthropic",
    language: str = "en",
    history: list[dict] | None = None,
    generate=None,
) -> tuple[str, list[int], bool]:
    """Generative answer grounded in the retrieved chunks.
    Returns (answer, used citation numbers, generated_by_llm). Any failure falls back to the extractive answer."""
    prompt = build_prompt(query, hits, language, history)
    try:
        if generate is not None:
            text = generate(prompt)
        elif provider == "gemini":
            text = _gemini_generate(prompt, api_key, model)
        else:
            text = _anthropic_generate(prompt, api_key, model, client)
        used = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text) if 1 <= int(n) <= len(hits[:4])})
        if text and used:
            return text, used, True
        log.warning("LLM answer had no citations, using the extractive answer")
    except Exception as exc:  # network error, missing package, quota ... -> extractive fallback
        detail = ""
        if hasattr(exc, "read"):  # urllib HTTPError: the API explains the problem in the body (never contains the key)
            try:
                detail = exc.read().decode("utf-8", "replace")[:500]
            except Exception:
                pass
        log.warning("LLM call failed (%s): %s %s", provider, exc, detail)
    answer, used = extractive_answer(query, hits)
    return EXTRACTIVE_NOTE.get(language, "") + answer, used, False


def make_citations(hits: list[Hit], used: list[int]) -> list[dict]:
    citations = []
    for n in used:
        hit = hits[n - 1]
        citations.append(
            {
                "n": n,
                "document": hit.chunk.title,
                "slug": hit.chunk.slug,
                "section": hit.chunk.heading,
                "category": hit.chunk.category,
                "url": hit.chunk.source_url,
                "snippet": hit.chunk.text,
                "score": round(hit.score, 3),
            }
        )
    return citations
