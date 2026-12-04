"""Customer acceptance tests (QA tests), one per user story, written as Given / When / Then.
They drive the system through its public HTTP interface, exactly as the web page does."""

ADMIN = {"X-Admin-Token": "secret-test-token"}


def test_us1_1_student_asks_question_and_gets_answer(client):
    # Given the knowledge base is loaded
    # When the student asks a question in natural language
    r = client.post("/api/ask", json={"query": "How do I get a certificate from the university online?"}).json()
    # Then the system shows an answer built from the documents
    assert r["answered"] and ("QR" in r["answer"] or "online" in r["answer"].lower())


def test_us1_2_student_can_verify_the_sources(client):
    # Given the student received an answer
    r = client.post("/api/ask", json={"query": "What GPA is needed for a red diploma?"}).json()
    # When the student looks at the sources
    first = r["citations"][0]
    # Then each source has a document title, a section, a link and the original passage
    assert first["document"] and first["section"] and first["url"].startswith("https://") and "3.5" in first["snippet"]


def test_us1_3_student_asks_in_russian(client):
    # Given a student who writes in Russian
    # When the student asks "Как оплатить обучение через Kaspi?"
    r = client.post("/api/ask", json={"query": "Как оплатить обучение через Kaspi?"}).json()
    # Then the system detects Russian and answers from the payment document
    assert r["language"] == "ru" and r["answered"] and r["citations"][0]["slug"] in {"payments", "handbook-payment-procedure"}


def test_us1_4_student_searches_documents_with_category_filter(client):
    # Given the category "Scholarships and payments"
    # When the student searches "discount" in this category
    results = client.get("/api/search", params={"q": "discount", "category": "Scholarships and payments"}).json()
    # Then only documents of this category are returned
    assert results and {r["category"] for r in results} == {"Scholarships and payments"}


def test_us1_5_student_sees_suggested_questions(client):
    # Given a new visitor
    # When the page loads the suggestions
    suggestions = client.get("/api/suggestions").json()
    # Then at least five ready-made questions are offered, including a Russian one
    assert len(suggestions) >= 5 and any(any("а" <= ch <= "я" for ch in s.lower()) for s in suggestions)


def test_us1_6_student_rates_the_answer(client):
    # Given an answered question
    qid = client.post("/api/ask", json={"query": "When do classes start in fall 2026?"}).json()["query_id"]
    # When the student presses "helpful"
    r = client.post("/api/feedback", json={"query_id": qid, "helpful": True})
    # Then the feedback is saved and visible to the administrator in the analytics
    assert r.status_code == 201
    assert client.get("/api/admin/analytics", headers=ADMIN).json()["helpful_rate"] == 1.0


def test_us2_1_advisor_gets_no_guess_when_sources_are_missing(client):
    # Given a question that the documents do not cover
    r = client.post("/api/ask", json={"query": "Who won the football match yesterday?"}).json()
    # When the system cannot find a reliable source
    # Then it refuses to answer and points to the SSC e-mail instead of inventing facts
    assert not r["answered"] and not r["citations"] and "ssc@sdu.edu.kz" in r["answer"]


def test_us2_2_advisor_reads_full_text_of_a_document(client):
    # Given the list of documents of a category
    docs = client.get("/api/documents", params={"category": "Academic calendar"}).json()
    # When the advisor opens one document
    full = client.get(f"/api/documents/{docs[0]['slug']}").json()
    # Then the full original text and the source link are shown
    assert "2026" in full["body"] and full["source_url"].startswith("https://")


def test_us3_1_administrator_adds_document(client):
    # Given a valid administrator token
    body = {"title": "Dormitory check-in", "category": "Student services", "source_url": "https://sdu.edu.kz/en/dormitory/",
            "body": "## Check-in\nStudents check in to the dormitory with the housing contract and the student ID card."}
    # When the administrator adds a new document
    assert client.post("/api/admin/documents", json=body, headers=ADMIN).status_code == 201
    # Then the document is immediately found by a question
    r = client.post("/api/ask", json={"query": "What do I need to check in to the dormitory?"}).json()
    assert r["answered"] and r["citations"][0]["slug"] == "dormitory-check-in"


def test_us3_2_administrator_sees_analytics(client):
    # Given several questions were asked, one of them unanswerable
    client.post("/api/ask", json={"query": "How to cook pasta?"})
    client.post("/api/ask", json={"query": "How do I apply for an FX retake exam?"})
    # When the administrator opens the analytics
    stats = client.get("/api/admin/analytics", headers=ADMIN).json()
    # Then totals, answered rate and the list of unanswered questions are shown
    assert stats["total_queries"] == 2 and stats["unanswered_queries"]


def test_us3_3_admin_functions_are_protected(client):
    # Given a user without the token
    # When he tries to add a document or open analytics
    r1 = client.post("/api/admin/documents", json={"title": "Hack", "category": "X1", "source_url": "https://x.y",
                                                   "body": "## A\nSome long enough body text here."})
    r2 = client.get("/api/admin/analytics")
    # Then access is denied
    assert r1.status_code == 401 and r2.status_code == 401
