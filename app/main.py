"""FastAPI application: REST API + static web interface of the SDU Knowledge Hub."""
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, ingest, qa
from .config import BASE_DIR, Settings
from .retrieval import Chunk, HybridRetriever, detect_language, expand_query

# Curated FAQ catalogue (US 1.4). Every question is answered live by /api/ask, so answers always cite sources.
FAQ = [
    {"id": "exams", "icon": "exam", "title": {"en": "Exams and grades", "ru": "Экзамены и оценки", "kk": "Емтихан және бағалар"},
     "questions": [
        {"en": "How do I apply for an FX retake exam?", "ru": "Как подать заявку на пересдачу FX?", "kk": "FX қайта тапсыруға қалай өтініш беремін?"},
        {"en": "What happens if I get AW three times?", "ru": "Что будет, если получить AW три раза?", "kk": "AW бағасын үш рет алсам не болады?"},
        {"en": "How is GPA calculated?", "ru": "Как считается GPA?", "kk": "GPA қалай есептеледі?"},
     ]},
    {"id": "money", "icon": "money", "title": {"en": "Scholarships and payments", "ru": "Стипендии и оплата", "kk": "Шәкіртақы және төлем"},
     "questions": [
        {"en": "What grades do I need to keep the scholarship?", "ru": "Какие оценки нужны, чтобы сохранить стипендию?", "kk": "Шәкіртақыны сақтау үшін қандай баға керек?"},
        {"en": "How do I pay tuition with Kaspi?", "ru": "Как оплатить обучение через Kaspi?", "kk": "Оқу ақысын Kaspi арқылы қалай төлеймін?"},
        {"en": "What are the requirements for a vacant grant?", "ru": "Какие требования для вакантного гранта?", "kk": "Бос грантқа қандай талаптар бар?"},
     ]},
    {"id": "study", "icon": "calendar", "title": {"en": "Registration and calendar", "ru": "Регистрация и календарь", "kk": "Тіркелу және күнтізбе"},
     "questions": [
        {"en": "When do classes start in the fall semester 2026?", "ru": "Когда начинаются занятия осенью 2026?", "kk": "2026 күзгі семестрде сабақ қашан басталады?"},
        {"en": "How much does it cost to withdraw from a course?", "ru": "Сколько стоит отказаться от курса?", "kk": "Курстан бас тарту қанша тұрады?"},
        {"en": "How many ECTS credits can I take per semester?", "ru": "Сколько кредитов ECTS можно взять за семестр?", "kk": "Бір семестрде неше ECTS кредит алуға болады?"},
     ]},
    {"id": "services", "icon": "services", "title": {"en": "Documents and services", "ru": "Справки и сервисы", "kk": "Анықтамалар және қызметтер"},
     "questions": [
        {"en": "How do I get a reference online?", "ru": "Как получить справку онлайн?", "kk": "Анықтаманы онлайн қалай аламын?"},
        {"en": "I lost my student ID card. What should I do?", "ru": "Я потерял студенческий билет. Что делать?", "kk": "Студенттік куәлігімді жоғалттым. Не істеймін?"},
        {"en": "Who can get academic leave?", "ru": "Кому дают академический отпуск?", "kk": "Академиялық демалысты кім ала алады?"},
     ]},
    {"id": "abroad", "icon": "globe", "title": {"en": "Exchange and library", "ru": "Обмен и библиотека", "kk": "Алмасу және кітапхана"},
     "questions": [
        {"en": "What GPA do I need for academic mobility?", "ru": "Какой GPA нужен для академической мобильности?", "kk": "Академиялық ұтқырлық үшін қандай GPA керек?"},
        {"en": "How many books can I borrow from the library?", "ru": "Сколько книг можно взять в библиотеке?", "kk": "Кітапханадан неше кітап алуға болады?"},
        {"en": "How do I submit a medical certificate for missed classes?", "ru": "Как сдать медицинскую справку за пропуски?", "kk": "Сабақ қалдырғанда медициналық анықтаманы қалай тапсырамын?"},
     ]},
]

SUGGESTED_QUESTIONS = [
    "How do I apply for an FX retake exam?",
    "What GPA do I need for a red diploma?",
    "How long does it take to get a reference online?",
    "When do classes start in the fall semester 2026?",
    "Как оплатить обучение через Kaspi?",
    "Какие скидки есть на обучение?",
]


class Turn(BaseModel):
    q: str = Field(default="", max_length=500)
    a: str = Field(default="", max_length=3000)


class AskRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    category: str | None = None
    # Previous question/answer pairs of the same conversation (for follow-up questions, US 1.5)
    history: list[Turn] = Field(default_factory=list, max_length=6)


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

    recent_asks: dict[str, deque] = defaultdict(deque)

    def check_rate_limit(request: Request) -> None:
        """Sliding one-minute window per client IP; behind a proxy the first X-Forwarded-For address is used."""
        if settings.rate_limit_per_min <= 0:
            return
        forwarded = request.headers.get("x-forwarded-for", "")
        ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
        now = time.monotonic()
        window = recent_asks[ip]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= settings.rate_limit_per_min:
            raise HTTPException(status_code=429, detail="Too many questions, please wait a minute")
        window.append(now)
        if len(recent_asks) > 10000:  # forget idle clients so memory stays bounded
            for key in [k for k, v in recent_asks.items() if not v or now - v[-1] > 60]:
                del recent_asks[key]

    def require_admin(token: str | None) -> None:
        if token != settings.admin_token:
            raise HTTPException(status_code=401, detail="Invalid or missing admin token")

    @app.get("/api/health")
    def health():
        n_docs = conn.execute("SELECT COUNT(*) AS n FROM document").fetchone()["n"]
        return {
            "status": "ok", "documents": n_docs, "chunks": state["n_chunks"],
            "llm": bool(settings.llm_provider), "llm_provider": settings.llm_provider,
        }

    @app.get("/api/faq")
    def faq():
        return FAQ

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
    def ask(req: AskRequest, request: Request):
        check_rate_limit(request)
        started = time.perf_counter()
        language = detect_language(req.query)
        history = [turn.model_dump() for turn in req.history]
        retrieval_query = expand_query(req.query)
        hits = state["retriever"].search(retrieval_query, top_k=settings.top_k, category=req.category)
        # A short follow-up ("and for paid students?") is also searched together with the previous question;
        # the combined search wins when it is at least as confident as the question alone.
        if history and len(req.query.split()) <= 8:
            follow_up = expand_query(history[-1]["q"] + " " + req.query)
            combined = state["retriever"].search(follow_up, top_k=settings.top_k, category=req.category)
            if combined and (not hits or combined[0].score >= hits[0].score):
                hits = combined
        confidence = hits[0].score if hits else 0.0
        answered = confidence >= settings.min_confidence
        generated = False
        if answered:
            if settings.llm_provider:
                key = settings.gemini_api_key if settings.llm_provider == "gemini" else settings.anthropic_api_key
                answer, used, generated = qa.llm_answer(
                    req.query, hits, key, settings.llm_model_name,
                    provider=settings.llm_provider, language=language, history=history,
                )
            else:
                answer, used = qa.extractive_answer(req.query, hits)
                answer = qa.EXTRACTIVE_NOTE.get(language, "") + answer
            citations = qa.make_citations(hits, used)
        else:
            answer, citations = qa.fallback(language), []
        latency_ms = round((time.perf_counter() - started) * 1000, 1)
        cur = conn.execute(
            "INSERT INTO query_log(query, language, answered, confidence, top_doc_slug, latency_ms) VALUES (?,?,?,?,?,?)",
            (req.query, language, int(answered), confidence, hits[0].chunk.slug if hits else None, latency_ms),
        )
        conn.commit()
        return {
            "query_id": cur.lastrowid, "query": req.query, "language": language, "answered": answered,
            "confidence": round(confidence, 3), "answer": answer, "citations": citations, "latency_ms": latency_ms,
            "mode": "llm" if generated else "extractive",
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

    # PWA files must be served from the root so that the service worker controls the whole site.
    @app.get("/sw.js", include_in_schema=False)
    def service_worker():
        return FileResponse(static_dir / "sw.js", media_type="application/javascript", headers={"Cache-Control": "no-cache"})

    @app.get("/manifest.webmanifest", include_in_schema=False)
    def manifest():
        return FileResponse(static_dir / "manifest.webmanifest", media_type="application/manifest+json")

    return app


app = create_app()
