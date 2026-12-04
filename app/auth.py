"""Sign-in with SDU Google accounts and signed session cookies.

The browser gets an ID token from Google Identity Services; the server checks it with Google's tokeninfo endpoint
(signature, expiry and audience are validated by Google), then accepts only verified addresses of the SDU domain.
No passwords are stored: the session is an HMAC-signed cookie with the user id and an expiry time.
"""
import base64
import hashlib
import hmac
import json
import time
import urllib.parse
import urllib.request

SESSION_COOKIE = "hub_session"
SESSION_DAYS = 30
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class AuthError(Exception):
    """Sign-in refused; the message is safe to show to the user."""

    def __init__(self, message: str, status: int = 401):
        super().__init__(message)
        self.status = status


def fetch_google_claims(id_token: str, timeout: float = 10.0) -> dict:
    """Ask Google to validate the ID token and return its claims."""
    url = "https://oauth2.googleapis.com/tokeninfo?" + urllib.parse.urlencode({"id_token": id_token})
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # invalid or expired token -> HTTP 400 from Google
        raise AuthError("Google could not confirm this sign-in. Please try again.") from exc


def check_claims(claims: dict, client_id: str, domain: str) -> dict:
    """Validate the claims of a Google ID token and return the user profile."""
    if claims.get("aud") != client_id:
        raise AuthError("This sign-in was issued for another application.")
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise AuthError("Unknown token issuer.")
    if int(claims.get("exp", 0)) < time.time():
        raise AuthError("The sign-in has expired. Please try again.")
    email = str(claims.get("email", "")).lower()
    if str(claims.get("email_verified")).lower() != "true" or not email:
        raise AuthError("The Google account has no verified email.")
    # hd is set by Google only for Workspace accounts, so a personal Gmail can not pretend to be from the domain
    if domain and (claims.get("hd") != domain or not email.endswith("@" + domain)):
        raise AuthError(f"Please sign in with your @{domain} account.", status=403)
    return {
        "google_sub": str(claims.get("sub", "")), "email": email,
        "name": claims.get("name") or email.split("@")[0], "picture": claims.get("picture") or "",
    }


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign_session(user_id: int, secret: str, days: int = SESSION_DAYS) -> str:
    payload = _b64(json.dumps({"uid": user_id, "exp": int(time.time()) + days * 86400}).encode())
    signature = _b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())
    return f"{payload}.{signature}"


def read_session(cookie: str | None, secret: str) -> int | None:
    """Return the user id from a valid, unexpired session cookie, otherwise None."""
    if not cookie or "." not in cookie:
        return None
    payload, signature = cookie.rsplit(".", 1)
    expected = _b64(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        data = json.loads(_unb64(payload))
    except ValueError:
        return None
    if int(data.get("exp", 0)) < time.time():
        return None
    return int(data["uid"])
