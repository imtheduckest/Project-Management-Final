"""Tests for the second release: Kazakh language, FAQ, follow-up questions, Gemini provider and the PWA files."""
import json

from app import qa
from app.config import Settings
from app.retrieval import detect_language, expand_query


# ---------- language ----------
def test_ut_lang_1_detects_kazakh_russian_and_english():
    assert detect_language("Шәкіртақыны қалай аламын?") == "kk"
    assert detect_language("Академиялық демалысты кім ала алады?") == "kk"
    assert detect_language("Как пересдать FX?") == "ru"
    assert detect_language("How do I retake FX?") == "en"


def test_ut_lang_2_kazakh_words_are_expanded_to_english():
    expanded = expand_query("Кітапханадан неше кітап алуға болады?")
    assert "library" in expanded


def test_at_lang_3_kazakh_question_is_answered_with_kazakh_fallback_text(client):
    # Story: US1.8
    # Given a student who writes in Kazakh
    # When the student asks which grade keeps the scholarship
    r = client.post("/api/ask", json={"query": "Шәкіртақыны сақтау үшін қандай баға керек?"}).json()
    # Then Kazakh is detected and the answer cites a scholarship document
    assert r["language"] == "kk" and r["answered"]
    assert r["citations"][0]["category"] == "Scholarships and payments"


def test_at_lang_4_off_topic_question_is_refused_in_the_language_of_the_question(client):
    r = client.post("/api/ask", json={"query": "Как приготовить плов?"}).json()
    assert not r["answered"] and r["answer"] == qa.FALLBACKS["ru"]


# ---------- FAQ ----------
def test_api_faq_1_has_categories_with_questions_in_three_languages(client):
    faq = client.get("/api/faq").json()
    assert len(faq) >= 4
    for cat in faq:
        assert set(cat["title"]) == {"en", "ru", "kk"}
        assert all(set(q) == {"en", "ru", "kk"} for q in cat["questions"])


def test_at_faq_2_every_english_faq_question_is_answered_with_a_source(client):
    # Story: US1.9
    # Given the FAQ catalogue
    # When the student taps any FAQ question
    # Then the question is answered and the answer cites at least one source
    for cat in client.get("/api/faq").json():
        for q in cat["questions"]:
            r = client.post("/api/ask", json={"query": q["en"]}).json()
            assert r["answered"] and r["citations"], q["en"]


# ---------- new documents from the Handbook ----------
def test_at_docs_1_handbook_facts_are_found(client):
    cases = {
        "What GPA do I need for academic mobility?": "handbook-mobility-iro",
        "How many books can students borrow from the library?": "library-services",
        "Within how many days must I submit a medical certificate?": "handbook-medical-service",
        "What are the requirements for a vacant grant?": "ssc-processes",
    }
    for question, slug in cases.items():
        r = client.post("/api/ask", json={"query": question}).json()
        assert r["answered"] and slug in {c["slug"] for c in r["citations"]}, question


# ---------- follow-up questions ----------
def test_at_followup_1_short_follow_up_uses_the_previous_question(client):
    # Story: US1.7
    # Given the student asked "Who can get academic leave?"
    # When the student asks the short follow-up "and for paid students?"
    # Then the follow-up is answered from the academic-leave document
    first = "Who can get academic leave?"
    r = client.post("/api/ask", json={"query": "and for paid students?", "history": [{"q": first, "a": "..."}]}).json()
    assert r["answered"] and r["citations"][0]["slug"] == "academic-leave-expulsion"


def test_api_followup_2_history_is_limited(client):
    history = [{"q": "q", "a": "a"}] * 7
    assert client.post("/api/ask", json={"query": "FX retake", "history": history}).status_code == 422


# ---------- LLM providers ----------
def test_ut_llm_1_gemini_is_selected_when_its_key_is_set():
    s = Settings(gemini_api_key="g-key", anthropic_api_key="a-key", llm_model=None)
    assert s.llm_provider == "gemini" and s.llm_model_name.startswith("gemini")
    assert Settings(gemini_api_key=None, anthropic_api_key=None).llm_provider is None


def test_ut_llm_2_generated_answer_with_citations_is_used(retriever):
    hits = retriever.search("FX retake", top_k=3)
    seen = {}

    def fake_generate(prompt):
        seen["prompt"] = prompt
        return "Нет. Пересдача FX платная и подаётся через my.sdu.edu.kz [1]."

    answer, used, generated = qa.llm_answer("FX?", hits, "k", "m", language="ru", generate=fake_generate)
    assert generated and used == [1] and answer.startswith("Нет")
    assert "Write the whole answer in Russian" in seen["prompt"]


def test_ut_llm_3_answer_without_citations_falls_back_to_extractive(retriever):
    hits = retriever.search("FX retake", top_k=3)
    answer, used, generated = qa.llm_answer("FX?", hits, "k", "m", language="kk", generate=lambda p: "No sources here.")
    assert not generated and used and answer.startswith(qa.EXTRACTIVE_NOTE["kk"])


def test_ut_llm_4_gemini_request_format(monkeypatch, retriever):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"candidates": [{"content": {"parts": [{"text": "Yes. Apply online [1]."}]}}]}).encode()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["key"] = request.headers.get("X-goog-api-key")
        captured["body"] = json.loads(request.data)
        return FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    hits = retriever.search("FX retake", top_k=3)
    answer, used, generated = qa.llm_answer("FX?", hits, "secret", "gemini-3.5-flash-lite", provider="gemini")
    assert generated and answer.startswith("Yes")
    assert captured["url"].endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert captured["key"] == "secret" and "SOURCES" in captured["body"]["contents"][0]["parts"][0]["text"]


# ---------- PWA ----------
def test_api_pwa_1_manifest_and_service_worker_are_served_from_root(client):
    m = client.get("/manifest.webmanifest")
    assert m.status_code == 200 and m.json()["display"] == "standalone"
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and "javascript" in sw.headers["content-type"]
    for icon in m.json()["icons"]:
        assert client.get(icon["src"]).status_code == 200


# ---------- deployment ----------
def test_api_rate_1_too_many_questions_from_one_ip_get_429(settings):
    from fastapi.testclient import TestClient
    from app.main import create_app

    settings.rate_limit_per_min = 2
    c = TestClient(create_app(settings))
    headers = {"X-Forwarded-For": "10.0.0.1"}
    codes = [c.post("/api/ask", json={"query": "FX retake"}, headers=headers).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    # another student is not affected
    assert c.post("/api/ask", json={"query": "FX retake"}, headers={"X-Forwarded-For": "10.0.0.2"}).status_code == 200
