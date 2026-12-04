"""SQLite storage: documents, chunks, categories, users, conversations, query log and feedback."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS category (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS document (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    slug        TEXT NOT NULL UNIQUE,
    title       TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES category(id),
    source_url  TEXT NOT NULL,
    source_note TEXT DEFAULT '',
    body        TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS chunk (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES document(id) ON DELETE CASCADE,
    ordinal     INTEGER NOT NULL,
    heading     TEXT NOT NULL,
    text        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS query_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    query         TEXT NOT NULL,
    language      TEXT NOT NULL,
    answered      INTEGER NOT NULL,
    confidence    REAL NOT NULL,
    top_doc_slug  TEXT,
    latency_ms    REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS app_user (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    google_sub  TEXT NOT NULL UNIQUE,
    email       TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    picture     TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    last_login  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS conversation (
    id          TEXT NOT NULL,
    user_id     INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    turns_json  TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS feedback (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    query_log_id INTEGER NOT NULL REFERENCES query_log(id),
    helpful      INTEGER NOT NULL,
    comment      TEXT DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    # migration for databases created before accounts existed
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(query_log)")}
    if "user_id" not in columns:
        conn.execute("ALTER TABLE query_log ADD COLUMN user_id INTEGER REFERENCES app_user(id)")
        conn.commit()
    return conn
