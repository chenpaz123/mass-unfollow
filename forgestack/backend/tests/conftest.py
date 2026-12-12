"""Offline test harness: a throwaway `<POSTGRES_DB>_test` database built by the real Alembic migration."""

import os

os.environ["LLM_MOCK_MODE"] = "true"  # zero-cost guard; set before app settings load

import asyncio
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.db import get_session
from app.main import app
from app.models import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]


def alembic_config(url: URL) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.attributes["url"] = url
    cfg.attributes["skip_logging"] = True
    return cfg


@pytest.fixture(scope="session")
def test_db_url() -> Iterator[URL]:
    name = f"{settings.POSTGRES_DB}_test"
    admin_url = settings.database_url.set(database="postgres")

    async def recreate() -> None:
        eng = create_async_engine(admin_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
        async with eng.connect() as conn:
            await conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            await conn.execute(text(f'CREATE DATABASE "{name}"'))
        await eng.dispose()

    asyncio.run(recreate())
    url = settings.database_url.set(database=name)
    command.upgrade(alembic_config(url), "head")
    yield url


@pytest_asyncio.fixture
async def engine(test_db_url: URL) -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(test_db_url, poolclass=NullPool)
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    async with eng.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield eng
    await eng.dispose()


@pytest.fixture
def session_maker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
def _no_access_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default: open gate. Auth tests opt in by setting APP_ACCESS_KEY themselves."""
    monkeypatch.setattr(settings, "APP_ACCESS_KEY", "")


@pytest_asyncio.fixture
async def client(session_maker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncClient]:
    async def override() -> AsyncIterator[AsyncSession]:
        async with session_maker() as s:
            yield s

    app.dependency_overrides[get_session] = override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
