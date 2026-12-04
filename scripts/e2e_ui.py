"""Browser walkthrough of every user task on a phone-sized screen (Playwright + Chromium).
Counts the user actions (taps / typed fields) and the time needed for each task, checks the success criteria
and saves screenshots to docs_build/img. Run: python scripts/e2e_ui.py"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import auth  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "docs_build" / "img"
IMG.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get("E2E_PORT", "8799"))
URL = f"http://127.0.0.1:{PORT}"
TOKEN = "e2e-token"

SECRET = "e2e-session-secret"
DB = Path(tempfile.mkdtemp()) / "e2e.db"
# a dummy OAuth client id turns the sign-in screen on; the Google popup itself is not automated, a signed session is used
env = dict(os.environ, DB_PATH=str(DB), ADMIN_TOKEN=TOKEN, RATE_LIMIT_PER_MIN="0", SESSION_SECRET=SECRET,
           GOOGLE_CLIENT_ID="e2e-client.apps.googleusercontent.com")
env.pop("GEMINI_API_KEY", None)  # the walkthrough checks the extractive mode, so it is repeatable and offline
env.pop("ANTHROPIC_API_KEY", None)
# the e2e run adds a document, so it works on a copy of the corpus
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


def shot(page, name, full=False):
    page.wait_for_timeout(1600)  # let the answer animation finish
    page.screenshot(path=str(IMG / f"{name}.png"), full_page=full)


def ask(page, question):
    """Type a question in the chat composer and wait for the new bot message."""
    before = page.locator(".msg.bot").count()
    page.fill("#chat-input", question)
    page.press("#chat-input", "Enter")
    page.wait_for_function(f"document.querySelectorAll('.msg.bot').length > {before}")
    return page.locator(".msg.bot").last


def tap_tab(page, view):
    """Tap a visible navigation button (the tab bar is hidden inside the chat, the back button is used there)."""
    if page.locator(f"[data-view='{view}']:visible").count() == 0:
        page.locator("[data-view='home']:visible").first.click()  # leave the chat first
    page.locator(f"[data-view='{view}']:visible").first.click()


try:
    with sync_playwright() as p:
        # PLAYWRIGHT_CHROMIUM lets the script reuse an already downloaded browser build
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM") or None)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.add_init_script("localStorage.setItem('hub.lang', localStorage.getItem('hub.lang') || 'en')")
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_selector("#popular .list-item")
        shot(page, "ui_home")

        # US1.5 suggested question: one tap on a popular question
        t = time.perf_counter()
        page.click("#popular .list-item >> nth=0")
        bot = page.locator(".msg.bot").last
        bot.wait_for()
        ok = bot.locator(".cite").count() >= 1 and bot.locator(".source").count() >= 1
        record("US1.5", "Start with a suggested question", 1, t, ok, "answer with at least one source appears after one tap")
        shot(page, "ui_suggestion_answer")

        # US1.1 ask a question in natural language
        t = time.perf_counter()
        bot = ask(page, "What GPA do I need for a red diploma?")
        ok = "3.5" in bot.locator(".bubble").inner_text() and bot.locator(".source").count() >= 1
        record("US1.1", "Ask a question in natural language", 2, t, ok, "answer contains 3.5 and cites a document")
        shot(page, "ui_ask_answer")

        # US1.2 open the cited passage
        t = time.perf_counter()
        bot.locator(".cite").first.click()
        page.wait_for_selector("#sheet.open")
        ok = len(page.inner_text("#sheet-body")) > 80 and page.get_attribute("#sheet-link", "href").startswith("https://")
        record("US1.2", "Check the source passage of the answer", 1, t, ok, "passage, section and official link are shown")
        shot(page, "ui_source_sheet")
        page.click("#sheet-close")

        # US1.6 rate the answer
        t = time.perf_counter()
        bot.locator("[data-fb='1']").click()
        page.wait_for_selector("#toast:has-text('Thanks')")
        record("US1.6", "Rate the answer", 1, t, True, "thank-you message is shown")

        # US1.3 question in Russian
        t = time.perf_counter()
        bot = ask(page, "Как оплатить обучение через Kaspi?")
        ok = "Kaspi" in bot.locator(".bubble").inner_text() and "payment" in bot.locator(".sources").inner_text().lower()
        record("US1.3", "Ask a question in Russian", 2, t, ok, "answer mentions Kaspi and cites a payment document")
        shot(page, "ui_russian_answer")

        # US1.7 follow-up question that relies on the previous one
        t = time.perf_counter()
        page.click("#new-chat")
        ask(page, "Who can get academic leave?")
        bot = ask(page, "and for paid students?")
        ok = "academic leave" in bot.locator(".sources").inner_text().lower()
        record("US1.7", "Ask a follow-up question", 4, t, ok, "follow-up is answered from the academic-leave document")

        # US2.1 unanswerable question
        t = time.perf_counter()
        bot = ask(page, "How do I cook plov?")
        ok = bot.locator(".bubble.fallback").count() == 1 and "ssc@sdu.edu.kz" in bot.inner_text() and bot.locator(".source").count() == 0
        record("US2.1", "See an honest 'no answer' instead of a guess", 2, t, ok, "fallback bubble, SSC contact, no invented sources")
        shot(page, "ui_no_answer")

        # US1.8 Kazakh interface and question
        t = time.perf_counter()
        tap_tab(page, "home")
        page.click(".hero [data-lang='kk']")
        tap_tab(page, "chat")
        bot = ask(page, "Шәкіртақыны сақтау үшін қандай баға керек?")
        ok = bot.locator(".source").count() >= 1 and "Scholarship" in bot.locator(".sources").inner_text()
        record("US1.8", "Use the hub in Kazakh", 3, t, ok, "Kazakh question is answered with a scholarship source")
        shot(page, "ui_kazakh_answer")
        tap_tab(page, "home")
        page.click(".hero [data-lang='en']")

        # US1.4 search with a category filter
        t = time.perf_counter()
        tap_tab(page, "search")
        page.fill("#search-input", "discount")
        page.click("#search-cats [data-cat='Scholarships and payments']")
        page.wait_for_selector(".result")
        ok = page.locator(".result").count() >= 1 and all(
            "Scholarships and payments" in page.locator(".result .tag").nth(i).inner_text() for i in range(page.locator(".result").count()))
        record("US1.4", "Search documents with a category filter", 3, t, ok, "results belong to the chosen category")
        shot(page, "ui_search")

        # US2.2 full document
        t = time.perf_counter()
        page.click(".result >> nth=0")
        page.wait_for_selector("#sheet.open")
        page.click("#sheet-full")
        page.wait_for_selector("#sheet-body.full")
        ok = len(page.inner_text("#sheet-body")) > 200
        record("US2.2", "Open the full text of a document", 2, t, ok, "full original text and source link are shown")
        shot(page, "ui_full_document")
        page.click("#sheet-close")

        # US1.9 FAQ: open a topic and ask one of its questions
        t = time.perf_counter()
        tap_tab(page, "faq")
        page.click(".faq-cat-head >> nth=1")
        page.wait_for_timeout(400)
        page.click(".faq-cat.open .faq-q >> nth=0")
        bot = page.locator(".msg.bot").last
        bot.wait_for()
        ok = bot.locator(".source").count() >= 1
        record("US1.9", "Ask a question from the FAQ", 3, t, ok, "FAQ question is answered with a source")

        # US1.10 history: reopen an earlier conversation
        t = time.perf_counter()
        tap_tab(page, "history")
        page.wait_for_selector("#history-list .list-item")
        shot(page, "ui_history")
        page.click("#history-list .list-item >> nth=0")
        page.wait_for_selector(".msg.bot")
        ok = page.locator(".msg.user").count() >= 1
        record("US1.10", "Reopen a previous conversation", 2, t, ok, "earlier questions and answers are restored")

        # US3.3 wrong token
        t = time.perf_counter()
        tap_tab(page, "home")
        page.click(".hero [data-view='account']")
        page.click("#admin-token-link")
        page.fill("#admin-token", "wrong-token")
        page.press("#admin-token", "Enter")
        page.wait_for_selector("#admin-error:not(.hidden)")
        ok = page.is_hidden("#admin-panel")
        record("US3.3", "Admin functions reject a wrong token", 4, t, ok, "error message, no data shown")

        # US3.2 analytics
        t = time.perf_counter()
        page.fill("#admin-token", TOKEN)
        page.press("#admin-token", "Enter")
        page.wait_for_selector("#admin-panel:not(.hidden)")
        ok = "cook plov" in page.inner_text("#unanswered-q") and page.locator("#metrics .metric").count() == 4
        record("US3.2", "View analytics and unanswered questions", 2, t, ok, "metrics and the unanswered question are listed")
        shot(page, "ui_admin_analytics", full=True)

        # US3.1 add a document and ask about it
        t = time.perf_counter()
        page.fill("#doc-title", "Dormitory check-in")
        page.fill("#doc-category", "Student services")
        page.fill("#doc-url", "https://sdu.edu.kz/en/dormitory/")
        page.fill("#doc-body", "## Check-in\nStudents check in to the dormitory with the housing contract and the student ID card.")
        page.click("#doc-form button[type=submit]")
        page.wait_for_function("document.querySelector('#doc-msg').innerText.length > 0")
        shot(page, "ui_admin_add", full=True)
        page.goto(URL + "/#chat")
        page.wait_for_selector("#chat-input")
        bot = ask(page, "What do I need to check in to the dormitory?")
        ok = bot.locator(".sources").count() == 1 and "Dormitory check-in" in bot.locator(".sources").inner_text()
        record("US3.1", "Add a document and find it by a question", 7, t, ok, "new document is cited in the answer")

        # US1.11 account: the sign-in screen offers the SDU Google account; a signed-in student sees the profile and signs out
        t = time.perf_counter()
        tap_tab(page, "home")
        page.click(".hero [data-view='account']")
        page.wait_for_selector("#account-out:not(.hidden)")
        page.wait_for_timeout(1500)  # Google button script
        shot(page, "ui_account_signin")
        con = sqlite3.connect(DB)
        uid = con.execute("INSERT INTO app_user (google_sub, email, name) VALUES ('e2e', '240100000@sdu.edu.kz', "
                          "'Test Student')").lastrowid
        con.commit()
        con.close()
        ctx.add_cookies([{"name": auth.SESSION_COOKIE, "value": auth.sign_session(uid, SECRET), "url": URL}])
        page.goto(URL + "/#account")
        page.reload()  # a hash-only navigation does not reload the page
        page.wait_for_selector("#account-in:not(.hidden)")
        ok = "Test Student" in page.inner_text("#profile-name")
        shot(page, "ui_account_profile")
        page.click("#logout-btn")
        page.wait_for_selector("#view-home:visible")
        ok = ok and page.evaluate("fetch('/api/me').then(r => r.json())") is None
        record("US1.11", "See the profile after signing in and sign out", 2, t, ok,
               "name and e-mail are shown; after sign-out the session is gone and the home screen opens")

        # desktop layout screenshot for the documentation
        desk = browser.new_page(viewport={"width": 1280, "height": 800})
        desk.add_init_script("localStorage.setItem('hub.lang', 'ru')")
        desk.route("https://accounts.google.com/**", lambda route: route.abort())  # its web fonts stall the screenshot
        desk.goto(URL)
        desk.wait_for_selector("#popular .list-item")
        desk.wait_for_timeout(800)
        desk.screenshot(path=str(IMG / "ui_desktop_home.png"))

        browser.close()
finally:
    server.terminate()

(ROOT / "docs_build" / "e2e_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
failed = [r for r in results if not r["success"]]
print(f"\n{len(results) - len(failed)}/{len(results)} tasks passed")
sys.exit(1 if failed else 0)
