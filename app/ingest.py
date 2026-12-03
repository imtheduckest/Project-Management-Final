"""Document ingestion: read Markdown files, split them into chunks and store them in SQLite."""
import re
import sqlite3
from pathlib import Path

MAX_WORDS_PER_CHUNK = 110
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Split a '---' delimited front matter block from the Markdown body."""
    if not text.startswith("---"):
        raise ValueError("Document must start with a front matter block")
    _, block, body = text.split("---", 2)
    meta = {}
    for line in block.strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    for required in ("title", "category", "source_url"):
        if not meta.get(required):
            raise ValueError(f"Missing front matter field: {required}")
    return meta, body.strip()


def chunk_body(body: str, max_words: int = MAX_WORDS_PER_CHUNK) -> list[tuple[str, str]]:
    """Return a list of (heading, text). One chunk per '## ' section; long sections are split by sentences."""
    sections: list[tuple[str, str]] = []
    heading, buf = "Overview", []
    for line in body.splitlines():
        if line.startswith("## "):
            if buf:
                sections.append((heading, " ".join(buf).strip()))
            heading, buf = line[3:].strip(), []
        elif line.strip():
            buf.append(line.strip())
    if buf:
        sections.append((heading, " ".join(buf).strip()))

    chunks: list[tuple[str, str]] = []
    for heading, text in sections:
        if len(text.split()) <= max_words:
            chunks.append((heading, text))
            continue
        current: list[str] = []
        for sentence in SENTENCE_SPLIT.split(text):
            if current and len(" ".join(current + [sentence]).split()) > max_words:
                chunks.append((heading, " ".join(current)))
                current = []
            current.append(sentence)
        if current:
            chunks.append((heading, " ".join(current)))
    return chunks


def load_markdown_file(path: Path) -> dict:
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    return {
        "slug": path.stem,
        "title": meta["title"],
        "category": meta["category"],
        "source_url": meta["source_url"],
        "source_note": meta.get("source_note", ""),
        "body": body,
    }


def rebuild_index_tables(conn: sqlite3.Connection, docs_dir: Path) -> tuple[int, int]:
    """Re-read every Markdown file and refill category, document and chunk tables."""
    conn.execute("DELETE FROM chunk")
    conn.execute("DELETE FROM document")
    conn.execute("DELETE FROM category")
    n_docs = n_chunks = 0
    for path in sorted(Path(docs_dir).glob("*.md")):
        doc = load_markdown_file(path)
        conn.execute("INSERT OR IGNORE INTO category(name) VALUES (?)", (doc["category"],))
        category_id = conn.execute("SELECT id FROM category WHERE name = ?", (doc["category"],)).fetchone()["id"]
        cur = conn.execute(
            "INSERT INTO document(slug, title, category_id, source_url, source_note, body) VALUES (?,?,?,?,?,?)",
            (doc["slug"], doc["title"], category_id, doc["source_url"], doc["source_note"], doc["body"]),
        )
        n_docs += 1
        for ordinal, (heading, text) in enumerate(chunk_body(doc["body"])):
            conn.execute(
                "INSERT INTO chunk(document_id, ordinal, heading, text) VALUES (?,?,?,?)",
                (cur.lastrowid, ordinal, heading, text),
            )
            n_chunks += 1
    conn.commit()
    return n_docs, n_chunks


def load_chunks(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """SELECT c.id, c.heading, c.text, d.slug, d.title, d.source_url, g.name AS category
           FROM chunk c JOIN document d ON d.id = c.document_id JOIN category g ON g.id = d.category_id
           ORDER BY d.id, c.ordinal"""
    ).fetchall()
    return [dict(r) for r in rows]
