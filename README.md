# SDU Process Knowledge Hub

AI-powered knowledge service for SDU University: students and staff ask questions in natural language
(English or Russian) and get answers built **only** from official documents, with links to the sources.

## Run locally
```bash
pip install -r requirements.txt
ADMIN_TOKEN=my-secret uvicorn app.main:app --port 8000
# open http://localhost:8000      (API docs: http://localhost:8000/docs)
```
Optional generative answers: `export ANTHROPIC_API_KEY=...` (without it the extractive answer builder is used).

## Tests
```bash
python -m pytest -q            # 42 unit / integration / acceptance tests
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
| ANTHROPIC_API_KEY / LLM_MODEL | unset / claude-sonnet-5-5 | optional LLM answer generation |
