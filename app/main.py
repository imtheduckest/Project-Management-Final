"""FastAPI application: REST API + static web interface of the SDU Knowledge Hub."""
import time
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, ingest, qa
from .config import BASE_DIR, Settings
from .retrieval import Chunk, HybridRetriever, detect_language, expand_query

SUGGESTED_QUESTIONS = [
    "How do I apply for an FX retake exam?",
    "What GPA do I need for a red diploma?",
    "How long does it take to get a reference online?",
    "When do classes start in the fall semester 2026?",
    "Как оплатить обучение через Kaspi?",
    "Какие скидки есть на обучение?",
]


class AskRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    category: str | None = None


class FeedbackRequest(BaseModel):
    query_id: int
    helpful: bool
    comment: str = Field(default="", max_length=500)


class NewDocument(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=80)
    source_url: str = Field(min_length=5, max_length=500)
    body: str = Field(min_length=20)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="SDU Process Knowledge Hub", version="1.0.0")
    conn = db.connect(settings.db_path)
    state: dict = {}

    def reindex() -> None:
        ingest.rebuild_index_tables(conn, settings.docs_dir)
        chunks = [Chunk(**row) for row in ingest.load_chunks(conn)]
        state["retriever"] = HybridRetriever(chunks)
        state["n_chunks"] = len(chunks)

    reindex()

    def require_admin(token: str | None) -> None:
        if token != settings.admin_token:
            raise HTTPException(status_code=401, detail="Invalid or missing admin token")

    @app.get("/api/health")
    def health():
        n_docs = conn.execute("SELECT COUNT(*) AS n FROM document").fetchone()["n"]
        return {"status": "ok", "documents": n_docs, "chunks": state["n_chunks"], "llm": bool(settings.anthropic_api_key)}

    @app.get("/api/categories")
    def categories():
        rows = conn.execute(
            """SELECT g.name, COUNT(d.id) AS documents FROM category g
               LEFT JOIN document d ON d.category_id = g.id GROUP BY g.id ORDER BY g.name"""
        ).fetchall()
        return [dict(r) for r in rows]

    @app.get("/api/suggestions")
    def suggestions():
        return SUGGESTED_QUESTIONS

    @app.get("/api/documents")
    def documents(category: str | None = None):
        sql = """SELECT d.slug, d.title, g.name AS category, d.source_url, d.updated_at
                 FROM document d JOIN category g ON g.id = d.category_id"""
        params: tuple = ()
        if category:
            sql += " WHERE g.name = ?"
            params = (category,)
        return [dict(r) for r in conn.execute(sql + " ORDER BY d.title", params).fetchall()]

    @app.get("/api/documents/{slug}")
    def document(slug: str):
        row = conn.execute(
            """SELECT d.slug, d.title, g.name AS category, d.source_url, d.source_note, d.body, d.updated_at
               FROM document d JOIN category g ON g.id = d.category_id WHERE d.slug = ?""",
            (slug,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document not found")
        return dict(row)

    @app.get("/api/search")
    def search(q: str = Query(min_length=2, max_length=200), category: str | None = None, limit: int = Query(5, ge=1, le=20)):
        hits = state["retriever"].search(expand_query(q), top_k=limit, category=category)
        return [
            {
                "document": h.chunk.title, "slug": h.chunk.slug, "section": h.chunk.heading,
                "category": h.chunk.category, "url": h.chunk.source_url,
                "snippet": h.chunk.text, "score": round(h.score, 3),
            }
            for h in hits
            if h.score >= settings.min_confidence * 0.6
        ]

    @app.post("/api/ask")
    def ask(req: AskRequest):
        started = time.perf_counter()
        language = detect_language(req.query)
        hits = state["retriever"].search(expand_query(req.query), top_k=settings.top_k, category=req.category)
        confidence = hits[0].score if hits else 0.0
        answered = confidence >= settings.min_confidence
        if answered:
            if settings.anthropic_api_key:
                answer, used = qa.llm_answer(req.query, hits, settings.anthropic_api_key, settings.llm_model)
            else:
                answer, used = qa.extractive_answer(req.query, hits)
            citations = qa.make_citations(hits, used)
        else:
            answer, citations = qa.FALLBACK, []
        latency_ms = round((time.perf_counter() - started) * 1000, 1)
        cur = conn.execute(
            "INSERT INTO query_log(query, language, answered, confidence, top_doc_slug, latency_ms) VALUES (?,?,?,?,?,?)",
            (req.query, language, int(answered), confidence, hits[0].chunk.slug if hits else None, latency_ms),
        )
        conn.commit()
        return {
            "query_id": cur.lastrowid, "query": req.query, "language": language, "answered": answered,
            "confidence": round(confidence, 3), "answer": answer, "citations": citations, "latency_ms": latency_ms,
        }

    @app.post("/api/feedback", status_code=201)
    def feedback(req: FeedbackRequest):
        if not conn.execute("SELECT 1 FROM query_log WHERE id = ?", (req.query_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Unknown query_id")
        conn.execute(
            "INSERT INTO feedback(query_log_id, helpful, comment) VALUES (?,?,?)",
            (req.query_id, int(req.helpful), req.comment),
        )
        conn.commit()
        return {"status": "saved"}

    @app.post("/api/admin/documents", status_code=201)
    def add_document(doc: NewDocument, x_admin_token: str | None = Header(default=None)):
        require_admin(x_admin_token)
        slug = ingest.slugify(doc.title)
        path = Path(settings.docs_dir) / f"{slug}.md"
        if path.exists():
            raise HTTPException(status_code=409, detail="A document with this title already exists")
        path.write_text(
            f"---\ntitle: {doc.title}\ncategory: {doc.category}\nsource_url: {doc.source_url}\n"
            f"source_note: Added by administrator\n---\n\n{doc.body.strip()}\n",
            encoding="utf-8",
        )
        reindex()
        return {"slug": slug, "chunks": state["n_chunks"]}

    @app.get("/api/admin/analytics")
    def analytics(x_admin_token: str | None = Header(default=None)):
        require_admin(x_admin_token)
        total = conn.execute("SELECT COUNT(*) AS n FROM query_log").fetchone()["n"]
        answered = conn.execute("SELECT COUNT(*) AS n FROM query_log WHERE answered = 1").fetchone()["n"]
        fb = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(helpful),0) AS up FROM feedback").fetchone()
        top = conn.execute(
            "SELECT query, COUNT(*) AS times FROM query_log GROUP BY lower(query) ORDER BY times DESC, id DESC LIMIT 5"
        ).fetchall()
        unanswered = conn.execute(
            "SELECT query, created_at FROM query_log WHERE answered = 0 ORDER BY id DESC LIMIT 10"
        ).fetchall()
        avg_latency = conn.execute("SELECT COALESCE(AVG(latency_ms),0) AS v FROM query_log").fetchone()["v"]
        return {
            "total_queries": total,
            "answered_rate": round(answered / total, 3) if total else 0.0,
            "feedback_count": fb["n"],
            "helpful_rate": round(fb["up"] / fb["n"], 3) if fb["n"] else 0.0,
            "avg_latency_ms": round(avg_latency, 1),
            "top_queries": [dict(r) for r in top],
            "unanswered_queries": [dict(r) for r in unanswered],
        }

    static_dir = BASE_DIR / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(static_dir / "index.html")

    return app


app = create_app()
