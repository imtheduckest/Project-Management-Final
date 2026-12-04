"""Unit tests: answer building (UT-QA)."""
from types import SimpleNamespace

from app import qa


def test_ut_qa_1_answer_contains_citation_markers(retriever):
    hits = retriever.search("What GPA is needed for a red diploma?", top_k=3)
    answer, used = qa.extractive_answer("What GPA is needed for a red diploma?", hits)
    assert "3.5" in answer
    assert used and all(f"[{n}]" in answer for n in used)


def test_ut_qa_2_citations_point_to_real_chunks(retriever):
    hits = retriever.search("How long does an online reference take?", top_k=3)
    _, used = qa.extractive_answer("How long does an online reference take?", hits)
    citations = qa.make_citations(hits, used)
    assert citations[0]["url"].startswith("https://") and citations[0]["snippet"]


def test_ut_qa_3_prompt_contains_numbered_sources(retriever):
    hits = retriever.search("FX retake", top_k=2)
    prompt = qa.build_prompt("FX retake?", hits)
    assert "[1]" in prompt and "ONLY the sources" in prompt


def test_ut_qa_4_llm_answer_is_used_when_it_cites_sources(retriever):
    hits = retriever.search("FX retake", top_k=3)
    fake = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: SimpleNamespace(
        content=[SimpleNamespace(text="You apply on my.sdu.edu.kz and pay in advance [1].")])))
    answer, used, _ = qa.llm_answer("FX retake?", hits, "key", "model", client=fake)
    assert answer.startswith("You apply") and used == [1]


def test_ut_qa_5_llm_failure_falls_back_to_extractive(retriever):
    hits = retriever.search("FX retake", top_k=3)

    def boom(**kwargs):
        raise RuntimeError("network down")

    fake = SimpleNamespace(messages=SimpleNamespace(create=boom))
    answer, used, _ = qa.llm_answer("FX retake?", hits, "key", "model", client=fake)
    assert used and "[1]" in answer
