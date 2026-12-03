import sys, tempfile, pathlib
sys.path.insert(0, ".")
from app.config import Settings
from app.main import create_app
from app.retrieval import expand_query
from fastapi.testclient import TestClient

tmp = pathlib.Path(tempfile.mkdtemp())
app = create_app(Settings(db_path=tmp/"t.db"))
c = TestClient(app)
good = [
 ("How do I apply for an FX retake exam?", "grades-fx-retake"),
 ("What GPA do I need for a red diploma?", "gpa-red-diploma"),
 ("How long does it take to get a reference online?", "certificates-documents"),
 ("When do classes start in the fall semester 2026?", "academic-calendar-2026-27"),
 ("Как оплатить обучение через Kaspi?", "payments"),
 ("Какие скидки есть на обучение?", "discounts-vacant-grants"),
 ("What is the SSC working hours?", "ssc-contacts"),
 ("How can I recover my password?", "ssc-contacts"),
 ("What happens if I lose my scholarship in spring?", "scholarship-rules"),
 ("Can I take academic leave?", "academic-leave-expulsion"),
 ("How much does it cost to drop a course after add/drop?", "registration-add-drop"),
 ("Как заказать справку с места учёбы?", "certificates-documents"),
 ("When is the retake exam in January 2027?", "academic-calendar-2026-27"),
 ("scholarsip travel allowance", "scholarship-rules"),
 ("Where is SDU located?", "about-sdu"),
 ("Is there an exchange program for students?", "mobility-career"),
]
bad = ["How to cook pasta?", "What is the price of bitcoin?", "Who won the football match yesterday?", "weather in Paris tomorrow", "best pizza near me", "how to write a python decorator"]
for q, slug in good:
    r = c.post("/api/ask", json={"query": q}).json()
    top = r["citations"][0]["slug"] if r["citations"] else None
    hits = app.router  # noqa
    print(f"{r['confidence']:.3f} ans={r['answered']!s:5} top={top!s:28} exp={slug:28} | {q}")
print("--- off topic")
for q in bad:
    r = c.post("/api/ask", json={"query": q}).json()
    print(f"{r['confidence']:.3f} ans={r['answered']!s:5} | {q}")
