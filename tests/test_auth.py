"""Accounts: sign-in with an SDU Google account, session cookie, sign-out, synced history and admin by email."""
import time

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.main import create_app

CLIENT_ID = "test-client.apps.googleusercontent.com"


def claims(email="240103047@sdu.edu.kz", hd="sdu.edu.kz", **extra):
    base = {"aud": CLIENT_ID, "iss": "https://accounts.google.com", "exp": str(int(time.time()) + 600),
            "email": email, "email_verified": "true", "hd": hd, "sub": "sub-" + email, "name": "Test Student",
            "picture": "https://example.com/a.png"}
    base.update(extra)
    return base


@pytest.fixture()
def tokens():
    """Fake Google: the 'ID token' is a key in this dict."""
    return {"good": claims(), "admin": claims(email="admin@sdu.edu.kz"), "gmail": claims(email="someone@gmail.com", hd=None),
            "other-app": claims(aud="another-app"), "expired": claims(exp="1000")}


def sign_in(c, token="good"):
    return c.post("/api/auth/google", json={"credential": token + "-" * 20 if len(token) < 20 else token})


@pytest.fixture()
def padded_tokens(tokens):
    return {k + "-" * 20: v for k, v in tokens.items()}


@pytest.fixture()
def client_padded(settings, padded_tokens):
    settings.google_client_id = CLIENT_ID
    settings.admin_emails = frozenset({"admin@sdu.edu.kz"})
    return TestClient(create_app(settings, google_claims=lambda t: padded_tokens[t] if t in padded_tokens
                                 else (_ for _ in ()).throw(auth.AuthError("bad"))))


# ---------- unit tests ----------
def test_ut_auth_1_session_cookie_is_signed_and_expires():
    cookie = auth.sign_session(7, "secret")
    assert auth.read_session(cookie, "secret") == 7
    assert auth.read_session(cookie, "other-secret") is None
    assert auth.read_session(cookie[:-2] + "xx", "secret") is None
    assert auth.read_session(auth.sign_session(7, "secret", days=-1), "secret") is None


def test_ut_auth_2_only_verified_sdu_accounts_are_accepted():
    assert auth.check_claims(claims(), CLIENT_ID, "sdu.edu.kz")["email"] == "240103047@sdu.edu.kz"
    for bad in (claims(email="x@gmail.com", hd=None), claims(hd="evil.com"), claims(email_verified="false"),
                claims(aud="other"), claims(exp="1000"), claims(iss="https://evil.example")):
        with pytest.raises(auth.AuthError):
            auth.check_claims(bad, CLIENT_ID, "sdu.edu.kz")


# ---------- API / acceptance tests ----------
def test_at_auth_3_student_signs_in_sees_profile_and_signs_out(client_padded):
    # Story: US1.11
    # Given a student with a verified @sdu.edu.kz Google account
    # When the student signs in
    # Then the profile shows the name, the session cookie is HttpOnly, and after signing out the session is gone
    c = client_padded
    assert c.get("/api/me").json() is None
    r = sign_in(c)
    assert r.status_code == 200 and r.json()["email"] == "240103047@sdu.edu.kz" and not r.json()["is_admin"]
    assert auth.SESSION_COOKIE in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]
    assert c.get("/api/me").json()["name"] == "Test Student"
    c.post("/api/auth/logout")
    assert c.get("/api/me").json() is None


def test_at_auth_4_personal_gmail_and_foreign_tokens_are_refused(client_padded):
    # Story: US1.11
    # Given a personal Gmail account, a token of another app, an expired or a forged token
    # When it is used to sign in
    # Then sign-in is refused (403 for a non-SDU account, 401 otherwise) and nobody is signed in
    assert sign_in(client_padded, "gmail").status_code == 403
    assert sign_in(client_padded, "other-app").status_code == 401
    assert sign_in(client_padded, "expired").status_code == 401
    assert sign_in(client_padded, "unknown").status_code == 401
    assert client_padded.get("/api/me").json() is None


def test_at_auth_5_anonymous_students_can_still_ask(client_padded):
    # Story: US1.1
    # Given sign-in is enabled
    # When a student who did not sign in asks a question
    # Then the question is answered as before (sign-in is optional)
    r = client_padded.post("/api/ask", json={"query": "How do I retake FX?"})
    assert r.status_code == 200 and r.json()["answered"]


def test_at_auth_6_history_is_saved_in_the_account_and_private(client_padded, settings, padded_tokens):
    # Story: US1.10
    # Given a signed-in student
    # When a conversation is saved
    # Then it comes back from the account, another student does not see it, and it can be deleted
    c = client_padded
    assert c.get("/api/conversations").status_code == 401
    sign_in(c)
    turns = [{"q": "How do I retake FX?", "a": "Apply online [1]."}]
    assert c.put("/api/conversations/abc123", json={"title": "FX", "turns": turns}).status_code == 200
    assert c.get("/api/conversations").json()[0]["turns"] == turns
    # another student does not see it
    other = TestClient(c.app)
    padded_tokens["second" + "-" * 20] = claims(email="240100001@sdu.edu.kz")
    sign_in(other, "second")
    assert other.get("/api/conversations").json() == []
    c.delete("/api/conversations")
    assert c.get("/api/conversations").json() == []


def test_at_auth_7_admin_email_opens_analytics_without_token(client_padded):
    # Story: US3.3
    # Given ADMIN_EMAILS lists the administrator's e-mail
    # When a student and then the administrator sign in and open the analytics
    # Then only the administrator gets it, and the admin token still works without an account
    c = client_padded
    sign_in(c)
    assert c.get("/api/admin/analytics").status_code == 401
    c.post("/api/auth/logout")
    sign_in(c, "admin")
    r = c.get("/api/admin/analytics")
    assert r.status_code == 200 and r.json()["users"] == 2
    # the admin token still works without an account
    assert TestClient(c.app).get("/api/admin/analytics", headers={"X-Admin-Token": "secret-test-token"}).status_code == 200


def test_api_auth_8_sign_in_is_off_without_client_id(client):
    assert client.get("/api/health").json()["auth"]["google_client_id"] is None
    assert client.post("/api/auth/google", json={"credential": "x" * 30}).status_code == 503
