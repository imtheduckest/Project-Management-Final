"""Integration tests: REST API with a real SQLite database and the real index (IT)."""


def test_it_1_health_reports_documents(client):
    data = client.get("/api/health").json()
    assert data["status"] == "ok" and data["documents"] >= 10 and data["chunks"] > data["documents"]


def test_it_2_ask_returns_answer_with_sources(client):
    data = client.post("/api/ask", json={"query": "How do I apply for an FX retake exam?"}).json()
    assert data["answered"] is True
    assert data["citations"] and data["citations"][0]["url"].startswith("https://sdu.edu.kz")


def test_it_3_unknown_topic_is_not_answered(client):
    data = client.post("/api/ask", json={"query": "What is the price of bitcoin?"}).json()
    assert data["answered"] is False and data["citations"] == []
    assert "ssc@sdu.edu.kz" in data["answer"]


def test_it_4_too_short_query_is_rejected(client):
    assert client.post("/api/ask", json={"query": "a"}).status_code == 422


def test_it_5_search_with_category_filter(client):
    results = client.get("/api/search", params={"q": "retake", "category": "Exams and grades"}).json()
    assert results and all(r["category"] == "Exams and grades" for r in results)


def test_it_6_documents_and_categories(client):
    assert len(client.get("/api/categories").json()) >= 5
    doc = client.get("/api/documents/grades-fx-retake").json()
    assert doc["title"].startswith("FX") and "25" in doc["body"]
    assert client.get("/api/documents/does-not-exist").status_code == 404


def test_it_7_feedback_is_stored_and_validated(client):
    qid = client.post("/api/ask", json={"query": "GPA for red diploma"}).json()["query_id"]
    assert client.post("/api/feedback", json={"query_id": qid, "helpful": True}).status_code == 201
    assert client.post("/api/feedback", json={"query_id": 99999, "helpful": True}).status_code == 404


def test_it_8_admin_endpoints_require_token(client):
    assert client.get("/api/admin/analytics").status_code == 401
    assert client.get("/api/admin/analytics", headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert client.get("/api/admin/analytics", headers={"X-Admin-Token": "secret-test-token"}).status_code == 200


def test_it_9_new_document_becomes_searchable(client):
    headers = {"X-Admin-Token": "secret-test-token"}
    body = {"title": "Library opening hours", "category": "Student services",
            "source_url": "https://sdu.edu.kz/en/library/",
            "body": "## Hours\nThe library is open on weekdays from 9:00 to 21:00 and on Saturdays from 10:00 to 16:00."}
    assert client.post("/api/admin/documents", json=body, headers=headers).status_code == 201
    data = client.post("/api/ask", json={"query": "What are the library opening hours on Saturday?"}).json()
    assert data["answered"] and data["citations"][0]["slug"] == "library-opening-hours"
    assert client.post("/api/admin/documents", json=body, headers=headers).status_code == 409


def test_it_10_analytics_count_questions_and_unanswered(client):
    headers = {"X-Admin-Token": "secret-test-token"}
    client.post("/api/ask", json={"query": "How to cook pasta?"})
    client.post("/api/ask", json={"query": "GPA for red diploma"})
    stats = client.get("/api/admin/analytics", headers=headers).json()
    assert stats["total_queries"] == 2 and stats["answered_rate"] == 0.5
    assert stats["unanswered_queries"][0]["query"] == "How to cook pasta?"
