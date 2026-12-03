"""Unit tests: retrieval and query processing (UT-RET)."""
from app.retrieval import detect_language, expand_query, stem, tokenize


def test_ut_ret_1_stemming_unifies_word_forms():
    assert stem("courses") == stem("course")
    assert stem("policies") == stem("policy")
    assert stem("closed") == stem("close")


def test_ut_ret_2_stopwords_are_removed():
    assert tokenize("What is the deadline for the retake?") == [stem("deadline"), stem("retake")]


def test_ut_ret_3_language_detection():
    assert detect_language("Как оплатить обучение?") == "ru"
    assert detect_language("How to pay tuition?") == "en"


def test_ut_ret_4_russian_words_are_expanded_to_english():
    expanded = expand_query("Когда пересдача?")
    assert "retake" in expanded and "FX" in expanded


def test_ut_ret_5_best_chunk_for_fx_question(retriever):
    hits = retriever.search("How do I apply for an FX retake exam?", top_k=3)
    assert hits[0].chunk.slug == "grades-fx-retake"
    assert hits[0].score >= 0.5


def test_ut_ret_6_scores_are_sorted_and_bounded(retriever):
    hits = retriever.search("scholarship conditions", top_k=5)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 1.0 for s in scores)


def test_ut_ret_7_category_filter_limits_results(retriever):
    hits = retriever.search("payment", top_k=5, category="Academic calendar")
    assert hits and all(h.chunk.category == "Academic calendar" for h in hits)


def test_ut_ret_8_typo_is_tolerated(retriever):
    hits = retriever.search("scholarsip travel allowence", top_k=3)
    assert hits[0].chunk.slug == "scholarship-rules"


def test_ut_ret_9_off_topic_query_scores_low(retriever):
    hits = retriever.search("how to cook pasta", top_k=1)
    assert not hits or hits[0].score < 0.5


def test_ut_ret_10_empty_query_gives_no_hits(retriever):
    assert retriever.search("the of and", top_k=3) == []
