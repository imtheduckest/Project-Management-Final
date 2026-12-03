"""Question answering over retrieved chunks. Every answer is built only from the sources and cites them."""
import re

from .ingest import SENTENCE_SPLIT
from .retrieval import Hit, tokenize

FALLBACK = (
    "I could not find a reliable answer to this question in the SDU documents available to me. "
    "Please contact the Student Service Center (SSC): ssc@sdu.edu.kz, weekdays 8:30-17:30."
)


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


def build_prompt(query: str, hits: list[Hit]) -> str:
    sources = "\n\n".join(f"[{i + 1}] {h.chunk.title} - {h.chunk.heading}\n{h.chunk.text}" for i, h in enumerate(hits[:4]))
    return (
        "You answer questions of SDU University students and staff. Use ONLY the sources below. "
        "Cite sources as [n] after each statement. If the sources do not contain the answer, say so and "
        "suggest contacting ssc@sdu.edu.kz. Answer in the language of the question.\n\n"
        f"SOURCES:\n{sources}\n\nQUESTION: {query}"
    )


def llm_answer(query: str, hits: list[Hit], api_key: str, model: str, client=None) -> tuple[str, list[int]]:
    """Optional generative answer (Anthropic API). Any failure falls back to the extractive answer."""
    try:
        if client is None:
            import anthropic

            client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=model, max_tokens=600, messages=[{"role": "user", "content": build_prompt(query, hits)}]
        )
        text = "".join(block.text for block in message.content if getattr(block, "text", None)).strip()
        used = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text) if 1 <= int(n) <= len(hits[:4])})
        if text and used:
            return text, used
    except Exception:  # network error, missing package, quota ... -> extractive fallback
        pass
    return extractive_answer(query, hits)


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
