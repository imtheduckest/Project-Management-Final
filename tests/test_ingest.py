"""Unit tests: document ingestion (UT-ING)."""
import pytest

from app import ingest
from app.config import BASE_DIR


def test_ut_ing_1_front_matter_is_parsed():
    meta, body = ingest.parse_front_matter("---\ntitle: T\ncategory: C\nsource_url: http://x\n---\n\n## A\nText.")
    assert meta["title"] == "T" and meta["category"] == "C" and body.startswith("## A")


def test_ut_ing_2_missing_source_url_is_rejected():
    with pytest.raises(ValueError):
        ingest.parse_front_matter("---\ntitle: T\ncategory: C\n---\nbody")


def test_ut_ing_3_sections_become_chunks_with_headings():
    chunks = ingest.chunk_body("## One\nFirst text.\n\n## Two\nSecond text.")
    assert chunks == [("One", "First text."), ("Two", "Second text.")]


def test_ut_ing_4_long_section_is_split_by_sentences():
    long_text = " ".join(f"Sentence number {i} has a few words in it." for i in range(40))
    chunks = ingest.chunk_body("## Long\n" + long_text, max_words=60)
    assert len(chunks) > 1
    assert all(len(text.split()) <= 70 for _, text in chunks)


def test_ut_ing_5_every_corpus_document_has_a_public_source():
    for path in (BASE_DIR / "data" / "docs").glob("*.md"):
        doc = ingest.load_markdown_file(path)
        assert doc["source_url"].startswith("https://"), path.name
        assert doc["body"].strip(), path.name


def test_ut_ing_6_slugify():
    assert ingest.slugify("Hello, World 2026!") == "hello-world-2026"
