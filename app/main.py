"""FastAPI application: REST API + static web interface of the SDU Knowledge Hub."""
import hmac
import json
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import auth, db, ingest, qa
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


class GoogleSignIn(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)


class ConversationIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    turns: list[dict] = Field(max_length=60)


class NewDocument(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=80)
    source_url: str = Field(min_length=5, max_length=500)
    body: str = Field(min_length=20)


def create_app(settings: Settings | None = None, google_claims=None) -> FastAPI:
    """google_claims(id_token) -> dict validates a Google ID token; tests pass a fake one."""
    settings = settings or Settings()
    google_claims = google_claims or auth.fetch_google_claims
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

    def current_user(request: Request) -> dict | None:
        user_id = auth.read_session(request.cookies.get(auth.SESSION_COOKIE), settings.session_secret)
        if user_id is None:
            return None
        row = conn.execute("SELECT id, email, name, picture FROM app_user WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def require_user(request: Request) -> dict:
        user = current_user(request)
        if not user:
            raise HTTPException(status_code=401, detail="Please sign in")
        return user

    def is_admin(user: dict | None) -> bool:
        return bool(user) and user["email"] in settings.admin_emails

    def require_admin(token: str | None, request: Request | None = None) -> None:
        if token and hmac.compare_digest(token.encode(), settings.admin_token.encode()):
            return
        if request is not None and is_admin(current_user(request)):
            return
        raise HTTPException(status_code=401, detail="Invalid or missing admin token")

    @app.get("/api/health")
    def health():
        """Service status: number of documents and chunks, LLM provider and sign-in settings."""
        n_docs = conn.execute("SELECT COUNT(*) AS n FROM document").fetchone()["n"]
        return {
            "status": "ok", "documents": n_docs, "chunks": state["n_chunks"],
            "llm": bool(settings.llm_provider), "llm_provider": settings.llm_provider,
            "auth": {"google_client_id": settings.google_client_id, "domain": settings.auth_domain},
        }

    # ---------- accounts (sign-in with the SDU Google account) ----------
    @app.post("/api/auth/google")
    def sign_in(req: GoogleSignIn, request: Request, response: Response):
        """Sign in with a Google ID token of an SDU account; sets the session cookie."""
        if not settings.google_client_id:
            raise HTTPException(status_code=503, detail="Sign-in is not configured")
        try:
            profile = auth.check_claims(google_claims(req.credential), settings.google_client_id, settings.auth_domain)
        except auth.AuthError as exc:
            raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
        conn.execute(
            """INSERT INTO app_user(google_sub, email, name, picture) VALUES (:google_sub, :email, :name, :picture)
               ON CONFLICT(google_sub) DO UPDATE SET email = excluded.email, name = excluded.name,
               picture = excluded.picture, last_login = datetime('now')""",
            profile,
        )
        conn.commit()
        user = dict(conn.execute("SELECT id, email, name, picture FROM app_user WHERE google_sub = ?",
                                 (profile["google_sub"],)).fetchone())
        response.set_cookie(
            auth.SESSION_COOKIE, auth.sign_session(user["id"], settings.session_secret),
            max_age=auth.SESSION_DAYS * 86400, httponly=True, samesite="lax",
            secure=request.url.scheme == "https", path="/",
        )
        return {**user, "is_admin": is_admin(user)}

    @app.post("/api/auth/logout")
    def sign_out(response: Response):
        """Sign out: deletes the session cookie."""
        response.delete_cookie(auth.SESSION_COOKIE, path="/")
        return {"status": "signed out"}

    @app.get("/api/me")
    def me(request: Request):
        """The signed-in user (name, e-mail, admin flag) or null."""
        user = current_user(request)
        return {**user, "is_admin": is_admin(user)} if user else None

    # ---------- conversation history of a signed-in user ----------
    @app.get("/api/conversations")
    def list_conversations(request: Request):
        """Conversation history of the signed-in user, newest first."""
        user = require_user(request)
        rows = conn.execute(
            "SELECT id, title, turns_json, updated_at FROM conversation WHERE user_id = ? ORDER BY updated_at DESC LIMIT 50",
            (user["id"],),
        ).fetchall()
        return [{"id": r["id"], "title": r["title"], "turns": json.loads(r["turns_json"]), "updated_at": r["updated_at"]}
                for r in rows]

    @app.put("/api/conversations/{conv_id}")
    def save_conversation(conv_id: str, conv: ConversationIn, request: Request):
        """Create or update one conversation of the signed-in user."""
        user = require_user(request)
        if not (1 <= len(conv_id) <= 40) or not conv_id.replace("-", "").isalnum():
            raise HTTPException(status_code=422, detail="Bad conversation id")
        turns_json = json.dumps(conv.turns, ensure_ascii=False)
        if len(turns_json) > 200_000:
            raise HTTPException(status_code=413, detail="Conversation is too long")
        conn.execute(
            """INSERT INTO conversation(id, user_id, title, turns_json) VALUES (?,?,?,?)
               ON CONFLICT(user_id, id) DO UPDATE SET title = excluded.title, turns_json = excluded.turns_json,
               updated_at = datetime('now')""",
            (conv_id, user["id"], conv.title, turns_json),
        )
        conn.commit()
        return {"status": "saved"}

    @app.delete("/api/conversations")
    def clear_conversations(request: Request):
        """Delete the whole conversation history of the signed-in user."""
        user = require_user(request)
        conn.execute("DELETE FROM conversation WHERE user_id = ?", (user["id"],))
        conn.commit()
        return {"status": "cleared"}

    @app.get("/api/faq")
    def faq():
        """Frequently asked questions grouped by topic, in English, Russian and Kazakh."""
        return FAQ

    @app.get("/api/categories")
    def categories():
        """Document categories with the number of documents in each."""
        rows = conn.execute(
            """SELECT g.name, COUNT(d.id) AS documents FROM category g
               LEFT JOIN document d ON d.category_id = g.id GROUP BY g.id ORDER BY g.name"""
        ).fetchall()
        return [dict(r) for r in rows]

    @app.get("/api/suggestions")
    def suggestions():
        """Ready-made example questions for the home screen."""
        return SUGGESTED_QUESTIONS

    @app.get("/api/documents")
    def documents(category: str | None = None):
        """List of all documents in the knowledge base."""
        sql = """SELECT d.slug, d.title, g.name AS category, d.source_url, d.updated_at
                 FROM document d JOIN category g ON g.id = d.category_id"""
        params: tuple = ()
        if category:
            sql += " WHERE g.name = ?"
            params = (category,)
        return [dict(r) for r in conn.execute(sql + " ORDER BY d.title", params).fetchall()]

    @app.get("/api/documents/{slug}")
    def document(slug: str):
        """Full text of one document with its official source link."""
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
        """Hybrid document search with an optional category filter."""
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
        """Answer a question from the documents, with numbered citations, or refuse when no source is reliable."""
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
            """INSERT INTO query_log(query, language, answered, confidence, top_doc_slug, latency_ms, user_id)
               VALUES (?,?,?,?,?,?,?)""",
            (req.query, language, int(answered), confidence, hits[0].chunk.slug if hits else None, latency_ms,
             user["id"] if (user := current_user(request)) else None),
        )
        conn.commit()
        return {
            "query_id": cur.lastrowid, "query": req.query, "language": language, "answered": answered,
            "confidence": round(confidence, 3), "answer": answer, "citations": citations, "latency_ms": latency_ms,
            "mode": "llm" if generated else "extractive",
        }

    @app.post("/api/feedback", status_code=201)
    def feedback(req: FeedbackRequest):
        """Store a helpful / not helpful rating and an optional comment for an answer."""
        if not conn.execute("SELECT 1 FROM query_log WHERE id = ?", (req.query_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Unknown query_id")
        conn.execute(
            "INSERT INTO feedback(query_log_id, helpful, comment) VALUES (?,?,?)",
            (req.query_id, int(req.helpful), req.comment),
        )
        conn.commit()
        return {"status": "saved"}

    @app.post("/api/admin/documents", status_code=201)
    def add_document(doc: NewDocument, request: Request, x_admin_token: str | None = Header(default=None)):
        """Add or replace a document (admin); it is searchable immediately."""
        require_admin(x_admin_token, request)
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
    def analytics(request: Request, x_admin_token: str | None = Header(default=None)):
        """Usage analytics (admin): questions, answered rate, unanswered questions, feedback, users."""
        require_admin(x_admin_token, request)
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
            "users": conn.execute("SELECT COUNT(*) AS n FROM app_user").fetchone()["n"],
            "signed_in_queries": conn.execute("SELECT COUNT(*) AS n FROM query_log WHERE user_id IS NOT NULL").fetchone()["n"],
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
