"""Retrieval / answer-or-abstain evaluation on a gold set of questions (run: python scripts/evaluate.py)."""
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

# (question, acceptable source slugs)
ANSWERABLE = [
    ("What is the grade FX and what points does it need?", {"grades-fx-retake"}),
    ("Can I retake a course to improve my grade?", {"grades-fx-retake"}),
    ("Until when can I appeal my final grade in the fall semester?", {"academic-calendar-2026-27", "grades-fx-retake"}),
    ("Which grades do I need to get a diploma with honors?", {"gpa-red-diploma"}),
    ("How is GPA calculated?", {"gpa-red-diploma"}),
    ("How long is a medical certificate valid?", {"certificates-documents"}),
    ("How do I get a transcript after graduation?", {"certificates-documents"}),
    ("What should I do if I lost my diploma?", {"certificates-documents"}),
    ("How much is the fine for a new student card?", {"certificates-documents"}),
    ("Is it free to drop a course?", {"registration-add-drop"}),
    ("How long is the summer semester?", {"registration-add-drop"}),
    ("Can I close a subject by winning an olympiad?", {"registration-add-drop"}),
    ("What are the reasons for suspending a state scholarship?", {"scholarship-rules"}),
    ("How much is the travel allowance for grant students?", {"scholarship-rules"}),
    ("When does the scholarship restart after summer retakes?", {"scholarship-rules"}),
    ("Until when should I submit documents for a tuition discount?", {"discounts-vacant-grants"}),
    ("Do discounts cover the dormitory?", {"discounts-vacant-grants"}),
    ("Can I pay tuition with Halyk QR?", {"payments"}),
    ("How long does a cash payment in a bank take to appear?", {"payments"}),
    ("What are the reasons to be expelled from the university?", {"academic-leave-expulsion"}),
    ("Who can get academic leave?", {"academic-leave-expulsion"}),
    ("Can students stay on campus in the evening?", {"academic-leave-expulsion"}),
    ("What is the first day of classes in September 2026?", {"academic-calendar-2026-27"}),
    ("When is late registration for fall courses with payment?", {"academic-calendar-2026-27"}),
    ("When were the spring 2026 final exams?", {"academic-calendar-2026-27"}),
    ("What is a formal offline examination?", {"exam-rules-integrity"}),
    ("Which documents regulate academic integrity at SDU?", {"exam-rules-integrity"}),
    ("How many partner universities are there for exchange?", {"mobility-career"}),
    ("How many ECTS does Beta Career give?", {"mobility-career"}),
    ("Where can I report a technical problem with the portal?", {"ssc-contacts"}),
    ("What e-mail should the IT school students use?", {"ssc-contacts"}),
    ("In which city is the university located?", {"about-sdu"}),
    ("Как получить справку онлайн?", {"certificates-documents"}),
    ("Какой срок действия медицинской справки?", {"certificates-documents"}),
    ("Когда начинаются занятия осенью?", {"academic-calendar-2026-27"}),
    ("Что такое FX и как пересдать?", {"grades-fx-retake"}),
    ("Какой GPA нужен для красного диплома?", {"gpa-red-diploma"}),
    ("Что будет, если пропустить пересдачу?", {"grades-fx-retake"}),
    # Added in release 2 (documents from the SDU Handbook 2026-2027 and SSC content)
    ("How many ECTS credits should I take per semester?", {"handbook-registration-portal"}),
    ("I forgot my portal password, what should I do?", {"handbook-registration-portal", "ssc-contacts"}),
    ("Who is eligible for academic mobility?", {"handbook-mobility-iro", "mobility-career"}),
    ("Where is the medical center and when does it work?", {"handbook-medical-service"}),
    ("How long can I keep a library book?", {"library-services"}),
    ("When is the library open on Sunday?", {"library-services"}),
    ("How much does a new student ID card cost?", {"ssc-processes", "certificates-documents"}),
    ("Какие требования для вакантного гранта?", {"ssc-processes", "discounts-vacant-grants"}),
    ("Кітапханадан неше кітап алуға болады?", {"library-services"}),
    ("Академиялық ұтқырлық үшін қандай GPA керек?", {"handbook-mobility-iro", "mobility-career"}),
    ("Шәкіртақыны сақтау үшін қандай баға керек?", {"scholarship-rules"}),
]
UNANSWERABLE = [
    "What is the weather in Almaty tomorrow?", "How do I cook plov?", "Who is the best football player in the world?",
    "Explain quantum computing", "What is the bitcoin price today?", "Write me a poem about spring",
    "Как приготовить плов?", "Какой курс доллара сегодня?", "Tell me a joke", "How to learn guitar quickly?",
    "Ертең Алматыда ауа райы қандай?", "Футболдан кім чемпион болды?",
]

app = create_app(Settings(db_path=Path(tempfile.mkdtemp()) / "eval.db", rate_limit_per_min=0))
client = TestClient(app)
rows, latencies = [], []
for question, slugs in ANSWERABLE:
    t = time.perf_counter()
    r = client.post("/api/ask", json={"query": question}).json()
    latencies.append((time.perf_counter() - t) * 1000)
    cited = [c["slug"] for c in r["citations"]]
    rows.append({"q": question, "answered": r["answered"], "top1_ok": bool(cited) and cited[0] in slugs,
                 "any_ok": any(s in slugs for s in cited), "confidence": r["confidence"]})
refused = [not client.post("/api/ask", json={"query": q}).json()["answered"] for q in UNANSWERABLE]

n = len(rows)
result = {
    "answerable_questions": n,
    "answered_rate": round(sum(r["answered"] for r in rows) / n, 3),
    "top1_source_correct": round(sum(r["top1_ok"] for r in rows) / n, 3),
    "correct_source_cited": round(sum(r["any_ok"] for r in rows) / n, 3),
    "unanswerable_questions": len(UNANSWERABLE),
    "correctly_refused": round(sum(refused) / len(refused), 3),
    "median_latency_ms": round(statistics.median(latencies), 1),
    "p95_latency_ms": round(sorted(latencies)[int(0.95 * n) - 1], 1),
    "failures": [r for r in rows if not r["any_ok"]],
}
print(json.dumps(result, indent=2, ensure_ascii=False))
out = Path(__file__).resolve().parent.parent / "docs_build" / "eval.json"
out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
