"""Browser walkthrough of every user task (Playwright + Chromium).
Counts the user actions (clicks / typed fields) and the time needed for each task, checks the success criteria
and saves screenshots. Run: python scripts/e2e_ui.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "docs_build" / "img"
IMG.mkdir(parents=True, exist_ok=True)
PORT = 8765
URL = f"http://127.0.0.1:{PORT}"
TOKEN = "e2e-token"

env = dict(os.environ, DB_PATH=str(Path(tempfile.mkdtemp()) / "e2e.db"), ADMIN_TOKEN=TOKEN)
# the e2e run adds a document, so it works on a copy of the corpus
import shutil  # noqa: E402
docs_copy = Path(tempfile.mkdtemp()) / "docs"
shutil.copytree(ROOT / "data" / "docs", docs_copy)
env["DOCS_DIR"] = str(docs_copy)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=ROOT, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(60):
    try:
        urllib.request.urlopen(URL + "/api/health", timeout=1)
        break
    except Exception:
        time.sleep(0.5)

results = []


def record(story, task, steps, started, ok, criteria):
    results.append({"story": story, "task": task, "actions": steps, "seconds": round(time.perf_counter() - started, 2),
                    "success": bool(ok), "success_criteria": criteria})
    print(("PASS" if ok else "FAIL"), story, task, steps, "actions")


try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 900})
        page.goto(URL)
        page.wait_for_selector(".chip")
        page.screenshot(path=str(IMG / "ui_home.png"))

        # US1.5 suggested questions: one click on a chip
        t = time.perf_counter()
        page.click(".chip >> nth=0")
        page.wait_for_selector("#answer-text")
        ok = "[1]" in page.inner_text("#answer-text") and page.locator(".source").count() >= 1
        record("US1.5", "Start with a suggested question", 1, t, ok, "answer with at least one source appears after one click")
        page.screenshot(path=str(IMG / "ui_suggestion_answer.png"))

        # US1.1 + US1.2 ask a question and check the sources
        t = time.perf_counter()
        page.fill("#ask-input", "What GPA do I need for a red diploma?")
        page.click("#ask-btn")
        page.wait_for_selector("#answer-text")
        ok = "3.5" in page.inner_text("#answer-text") and page.locator(".source a").first.get_attribute("href").startswith("https://")
        record("US1.1", "Ask a question in natural language", 2, t, ok, "answer contains 3.5 and cites a document with a link")
        page.screenshot(path=str(IMG / "ui_ask_answer.png"), full_page=True)
        t = time.perf_counter()
        page.click(".cite >> nth=0")
        ok = page.locator("#src-1").is_visible() and len(page.inner_text("#src-1")) > 80
        record("US1.2", "Check the source passage of the answer", 1, t, ok, "source passage with section and link is visible")

        # US1.6 feedback
        t = time.perf_counter()
        page.click("#fb-yes")
        page.wait_for_selector("text=Thank you for your feedback")
        record("US1.6", "Rate the answer", 1, t, True, "thank-you message is shown")

        # US1.3 Russian
        t = time.perf_counter()
        page.fill("#ask-input", "Как оплатить обучение через Kaspi?")
        page.click("#ask-btn")
        page.wait_for_function("document.querySelector('#answer-text') && document.querySelector('#answer-text').innerText.includes('Kaspi')")
        ok = "Payment" in page.inner_text(".source .name") or "payment" in page.inner_text(".source .name").lower()
        record("US1.3", "Ask a question in Russian", 2, t, ok, "answer mentions Kaspi and cites the payments document")
        page.screenshot(path=str(IMG / "ui_russian_answer.png"), full_page=True)

        # US2.1 unanswerable question
        t = time.perf_counter()
        page.fill("#ask-input", "How do I cook plov?")
        page.click("#ask-btn")
        page.wait_for_selector(".badge.warn")
        ok = "ssc@sdu.edu.kz" in page.inner_text("#answer-text") and page.locator(".source").count() == 0
        record("US2.1", "See an honest 'no answer' instead of a guess", 2, t, ok, "warning badge, SSC contact, no invented sources")
        page.screenshot(path=str(IMG / "ui_no_answer.png"))

        # US1.4 search with category filter
        t = time.perf_counter()
        page.click("#tab-search")
        page.fill("#search-input", "discount")
        page.select_option("#search-category", value="Scholarships and payments")
        page.click("#search-btn")
        page.wait_for_selector(".result")
        ok = page.locator(".result").count() >= 1 and "Scholarships and payments" in page.inner_text(".result >> nth=0")
        record("US1.4", "Search documents with a category filter", 4, t, ok, "results belong to the chosen category")
        page.screenshot(path=str(IMG / "ui_search.png"), full_page=True)

        # US2.2 full document
        t = time.perf_counter()
        page.click(".full-btn >> nth=0")
        page.wait_for_selector(".fulltext pre")
        ok = len(page.inner_text(".fulltext pre")) > 200
        record("US2.2", "Open the full text of a document", 1, t, ok, "full original text and source link are shown")
        page.screenshot(path=str(IMG / "ui_full_document.png"), full_page=True)

        # US3.3 wrong token
        t = time.perf_counter()
        page.click("#tab-admin")
        page.fill("#admin-token", "wrong-token")
        page.click("#load-analytics")
        page.wait_for_selector("#analytics .msg")
        ok = "Invalid" in page.inner_text("#analytics")
        record("US3.3", "Admin functions reject a wrong token", 3, t, ok, "error message, no data shown")

        # US3.2 analytics
        t = time.perf_counter()
        page.fill("#admin-token", TOKEN)
        page.click("#load-analytics")
        page.wait_for_selector(".stats")
        ok = "Unanswered" in page.inner_text("#analytics") and "cook plov" in page.inner_text("#analytics")
        record("US3.2", "View analytics and unanswered questions", 2, t, ok, "totals and the unanswered question are listed")
        page.screenshot(path=str(IMG / "ui_admin_analytics.png"), full_page=True)

        # US3.1 add document and ask about it
        t = time.perf_counter()
        page.fill("#doc-title", "Dormitory check-in")
        page.fill("#doc-category", "Student services")
        page.fill("#doc-url", "https://sdu.edu.kz/en/dormitory/")
        page.fill("#doc-body", "## Check-in\nStudents check in to the dormitory with the housing contract and the student ID card.")
        page.click("#add-doc")
        page.wait_for_timeout(1500)
        print("ADMIN MSG:", page.inner_text("#admin-msg"))
        page.wait_for_function("document.querySelector('#admin-msg').innerText.includes('added')")
        page.screenshot(path=str(IMG / "ui_admin_add.png"), full_page=True)
        page.click("#tab-ask")
        page.fill("#ask-input", "What do I need to check in to the dormitory?")
        page.click("#ask-btn")
        page.wait_for_function("document.querySelector('#answer-text') && document.querySelector('#answer-text').innerText.includes('housing')")
        ok = "Dormitory check-in" in page.inner_text(".source .name")
        record("US3.1", "Add a document and find it by a question", 8, t, ok, "new document is cited in the answer")

        browser.close()
finally:
    server.terminate()

(ROOT / "docs_build" / "e2e_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
failed = [r for r in results if not r["success"]]
print(f"\n{len(results) - len(failed)}/{len(results)} tasks passed")
sys.exit(1 if failed else 0)
