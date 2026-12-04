# SDU Process Knowledge Hub

AI-powered knowledge service for SDU University: students and staff ask questions in natural language
(English, Russian or Kazakh) and get answers built **only** from official documents, with links to the sources.

Full project documentation (requirements, architecture, data model, UI, code, testing, maintenance):
[docs/DOCUMENTATION.md](docs/DOCUMENTATION.md); the Word version is `docs_build/Project_documentation.docx`.
Rebuild both after changes with `python scripts/build_docs.py` (generated tables, diagrams and test results are refreshed
automatically; see Appendix A of the documentation).

## Run locally
```bash
pip install -r requirements-dev.txt     # runtime + test tools (requirements.txt = runtime only)
ADMIN_TOKEN=my-secret uvicorn app.main:app --port 8000
# open http://localhost:8000      (API docs: http://localhost:8000/docs)
```
Optional generative answers: `export GEMINI_API_KEY=...` (free key from aistudio.google.com) or `export ANTHROPIC_API_KEY=...`.
Without a key the extractive answer builder is used.

## Tests
```bash
python -m pytest -q            # unit / integration / acceptance tests
python scripts/evaluate.py     # retrieval quality on a gold set of questions
python scripts/e2e_ui.py       # browser walkthrough of every user task + screenshots (needs Playwright + Chromium)
```

## Configuration (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| ADMIN_TOKEN | dev-admin-token | token for the admin API (change it!) |
| MIN_CONFIDENCE | 0.50 | below this score the system refuses to answer |
| TOP_K | 5 | number of chunks retrieved |
| DB_PATH / DOCS_DIR | data/hub.db / data/docs | SQLite file and the folder with Markdown documents |
| GEMINI_API_KEY | unset | Google Gemini answers (preferred when set) |
| ANTHROPIC_API_KEY | unset | Claude answers (used when no Gemini key) |
| LLM_MODEL | gemini-3.5-flash-lite / claude-sonnet-5-5 | model name override |
| RATE_LIMIT_PER_MIN | 20 | questions per minute per IP address (0 = off) |
| GOOGLE_CLIENT_ID | unset | OAuth client id for "Sign in with Google"; without it the site works without accounts |
| AUTH_DOMAIN | sdu.edu.kz | only verified Google Workspace accounts of this domain can sign in |
| SESSION_SECRET | random per start | signs the session cookie; set it in production so users stay signed in |
| ADMIN_EMAILS | unset | comma separated emails that open the admin page after signing in |

## Deploy (Render, free)
1. Sign in at render.com with GitHub, then **New → Blueprint** and pick this repository.
   Render reads `render.yaml`, builds the `Dockerfile` and redeploys on every push to the configured branch.
2. Enter `GEMINI_API_KEY` when asked (never commit it). `ADMIN_TOKEN` is generated: see *Environment* in the dashboard.
3. The free instance sleeps after 15 minutes without traffic (first request then takes ~1 minute), and its disk is
   temporary: analytics and documents added through the admin page are lost on redeploy. Permanent documents go to
   `data/docs/` in git.

## Accounts (sign in with the SDU Google account)
Students may use the hub anonymously or sign in with their `@sdu.edu.kz` Google account; then their conversation
history is stored in the account (table `conversation`) and shown on every device. The browser gets an ID token from
Google Identity Services, the server validates it with Google's `tokeninfo` endpoint and accepts only verified
accounts whose `hd` claim is `AUTH_DOMAIN`. No passwords are stored; the session is an HMAC-signed, HttpOnly cookie.

Setup: Google Cloud Console -> APIs & Services -> Credentials -> Create credentials -> OAuth client ID ->
Web application; Authorized JavaScript origins: `https://<your-site>` and `http://localhost:8000`.
Put the client id into `GOOGLE_CLIENT_ID`.
