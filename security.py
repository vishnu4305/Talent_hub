"""Passwords, signed-session helpers, CSRF protection, flash messages, login throttle."""
import hmac
import secrets
import time
from collections import defaultdict
from datetime import datetime, timezone
from urllib.parse import urlsplit
from fastapi import HTTPException, Request
from pwdlib import PasswordHash
from constants import LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_SECONDS

CANDIDATE_KEY = "candidate_id"
EMPLOYER_KEY = "employee_id"

def utcnow() -> datetime:
    """Naive UTC datetime (what the DATETIME columns store)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

# passwords
password_hasher = PasswordHash.recommended()  # Argon2
_DUMMY_HASH = password_hasher.hash("timing-equalizer")

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def verify_password(plain: str, stored: str) -> bool:
    if stored.startswith("$argon2"):
        try:
            return password_hasher.verify(plain, stored)
        except Exception:
            return False
    return hmac.compare_digest(plain.encode(), stored.encode())

def is_legacy_hash(stored: str) -> bool:
    return not stored.startswith("$argon2")

def burn_password_time(plain: str) -> None:
    """Spend the same time as a real check so 'unknown user' isn't detectable."""
    try:
        password_hasher.verify(plain, _DUMMY_HASH)
    except Exception:
        pass

# redirect safety
def safe_next(value, default: str = "") -> str:
    """A "where to go after login" value, only if it is a plain path on THIS site.
    Rejects absolute URLs, protocol-relative URLs (//evil.com), backslash tricks and control
    characters, so a crafted login link can't bounce someone to another website.
    """
    if not value or not isinstance(value, str) or len(value) > 300:
        return default
    if not value.startswith("/") or value.startswith("//") or "\\" in value:
        return default
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return default
    parts = urlsplit(value)
    if parts.scheme or parts.netloc:
        return default
    return value

# sessions
def login_session(request: Request, key: str, account_id: int) -> None:
    """Start a fresh signed session for exactly one account."""
    request.session.clear()
    request.session[key] = account_id
    request.session["csrf_token"] = secrets.token_urlsafe(32)

def logout_session(request: Request) -> None:
    request.session.clear()

# CSRF
def csrf_token(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token

async def csrf_protect(request: Request) -> None:
    """Router dependency: every state-changing request must carry the token."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    form = await request.form()
    sent = form.get("csrf_token", "")
    expected = request.session.get("csrf_token", "")
    if not expected or not isinstance(sent, str) or not hmac.compare_digest(sent, expected):
        raise HTTPException(
            status_code=403,
            detail="Your session expired or the form was invalid. Please go back, reload the page and try again.",
        )
# flash
def flash(request: Request, message: str, category: str = "success") -> None:
    request.session.setdefault("_flashes", []).append([category, message])

def pop_flashes(request: Request) -> list:
    return request.session.pop("_flashes", [])


#  login throttle
class LoginThrottle:
    """Blocks repeated failed logins for the same IP + username.
    In-memory: resets on restart and is per-process. Good enough to stop casual
    brute-forcing; use Redis or a reverse-proxy rate limit if you scale out.
    """
    def __init__(self, max_attempts=LOGIN_MAX_ATTEMPTS, window=LOGIN_WINDOW_SECONDS):
        self.max_attempts = max_attempts
        self.window = window
        self._failures = defaultdict(list)

    @staticmethod
    def key(request: Request, username: str) -> str:
        ip = request.client.host if request.client else "unknown"
        return f"{ip}|{username.strip().lower()}"

    def _prune(self, key: str) -> list:
        cutoff = time.monotonic() - self.window
        self._failures[key] = [t for t in self._failures[key] if t > cutoff]
        return self._failures[key]
    def blocked(self, key: str) -> bool:
        return len(self._prune(key)) >= self.max_attempts
    def record_failure(self, key: str) -> None:
        self._prune(key).append(time.monotonic())
    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
    def clear(self) -> None:
        self._failures.clear()

login_throttle = LoginThrottle()
