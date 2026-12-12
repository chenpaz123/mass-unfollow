"""sandbox_user (from infra/postgres/init_db.sql) must use SANDBOX_DB_PASSWORD and stay out of app_db."""

import asyncpg
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.db import sync_sandbox_password


def _connect(database: str) -> asyncpg.Connection:
    return asyncpg.connect(
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        user=settings.SANDBOX_DB_USER,
        password=settings.SANDBOX_DB_PASSWORD,
        database=database,
    )


async def test_sandbox_password_synced_and_app_db_denied(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as s:
        await sync_sandbox_password(s)

    conn = await _connect(settings.SANDBOX_DB_NAME)
    try:
        assert await conn.fetchval("SELECT current_user") == settings.SANDBOX_DB_USER
        assert await conn.fetchval("SHOW statement_timeout") == "2s"
    finally:
        await conn.close()

    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await _connect(settings.POSTGRES_DB)


async def test_sandbox_password_with_special_characters(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    original = settings.SANDBOX_DB_PASSWORD
    monkeypatch.setattr(settings, "SANDBOX_DB_PASSWORD", "it's :secret %s $1 \\ pw")
    try:
        async with session_maker() as s:
            await sync_sandbox_password(s)
        conn = await _connect(settings.SANDBOX_DB_NAME)
        await conn.close()
    finally:
        monkeypatch.setattr(settings, "SANDBOX_DB_PASSWORD", original)
        async with session_maker() as s:
            await sync_sandbox_password(s)
