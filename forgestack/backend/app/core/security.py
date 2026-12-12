"""Optional single-user access gate: APP_ACCESS_KEY -> signed HTTP-only session cookie."""

import hashlib
import hmac
import time

from fastapi import HTTPException, Request, status

from app.core.config import settings

COOKIE_NAME = "fs_session"


def auth_required() -> bool:
    return bool(settings.APP_ACCESS_KEY)


def _sign(expires_at: int) -> str:
    # The access key is part of the message, so rotating APP_ACCESS_KEY invalidates every cookie.
    msg = f"{expires_at}:{settings.APP_ACCESS_KEY}".encode()
    return hmac.new(settings.SESSION_SECRET.encode(), msg, hashlib.sha256).hexdigest()


def check_access_key(candidate: str) -> bool:
    return hmac.compare_digest(candidate.encode(), settings.APP_ACCESS_KEY.encode())


def make_session_token(now: float | None = None) -> str:
    expires_at = int(now if now is not None else time.time()) + settings.SESSION_MAX_AGE_SEC
    return f"{expires_at}.{_sign(expires_at)}"


def verify_session_token(token: str | None, now: float | None = None) -> bool:
    if not token or "." not in token:
        return False
    expires_raw, sig = token.split(".", 1)
    if not expires_raw.isdigit():
        return False
    expires_at = int(expires_raw)
    if expires_at < (now if now is not None else time.time()):
        return False
    return hmac.compare_digest(sig, _sign(expires_at))


def is_authenticated(request: Request) -> bool:
    return not auth_required() or verify_session_token(request.cookies.get(COOKIE_NAME))


def require_access(request: Request) -> None:
    if not is_authenticated(request):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Access key required")
