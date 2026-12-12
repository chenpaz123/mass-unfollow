import time

import pytest
from httpx import AsyncClient
from pydantic import ValidationError

from app.core import security
from app.core.config import Settings, settings

KEY = "correct horse battery staple"


@pytest.fixture
def gate_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "APP_ACCESS_KEY", KEY)
    monkeypatch.setattr(settings, "SESSION_SECRET", "x" * 64)


async def test_open_gate_auto_enters(client: AsyncClient) -> None:
    r = await client.get("/api/v1/auth/status")
    assert r.json() == {"auth_required": False, "authenticated": True}
    assert (await client.get("/api/v1/worlds")).status_code == 200


@pytest.mark.usefixtures("gate_on")
async def test_gate_blocks_until_login(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/auth/status")).json() == {"auth_required": True, "authenticated": False}
    assert (await client.get("/api/v1/worlds")).status_code == 401
    assert (await client.get("/api/v1/stats")).status_code == 401
    assert (await client.get("/api/v1/health")).status_code == 200  # healthcheck stays public

    assert (await client.post("/api/v1/auth/login", json={"access_key": "wrong"})).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"access_key": ""})).status_code == 422

    r = await client.post("/api/v1/auth/login", json={"access_key": KEY})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert (await client.get("/api/v1/worlds")).status_code == 200

    await client.post("/api/v1/auth/logout")
    assert (await client.get("/api/v1/worlds")).status_code == 401


@pytest.mark.usefixtures("gate_on")
def test_session_token_rejects_tampering_expiry_and_key_rotation(monkeypatch: pytest.MonkeyPatch) -> None:
    token = security.make_session_token()
    assert security.verify_session_token(token)
    expires, sig = token.split(".")
    assert not security.verify_session_token(f"{int(expires) + 1}.{sig}")
    assert not security.verify_session_token(f"{expires}.{'0' * len(sig)}")
    assert not security.verify_session_token("garbage")
    assert not security.verify_session_token(None)
    assert not security.verify_session_token(token, now=time.time() + settings.SESSION_MAX_AGE_SEC + 1)

    monkeypatch.setattr(settings, "APP_ACCESS_KEY", "rotated-key")
    assert not security.verify_session_token(token)


def test_weak_session_secret_is_refused_when_gate_enabled() -> None:
    with pytest.raises(ValidationError, match="SESSION_SECRET"):
        Settings(APP_ACCESS_KEY="k", SESSION_SECRET="change-me-to-a-random-32-byte-hex-string")
    Settings(APP_ACCESS_KEY="", SESSION_SECRET="")  # open gate needs no secret
