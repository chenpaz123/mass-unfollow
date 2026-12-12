from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.db import get_session
from app.core.timezone import local_day_bounds, local_today
from app.main import app
from app.models import LlmTrace
from app.services.seed import seed_curriculum


async def test_health_reports_db_and_pgvector(client: AsyncClient) -> None:
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert body["pgvector"]  # extension version string, e.g. "0.8.0"


async def test_health_returns_503_when_db_unreachable(client: AsyncClient, test_db_url: URL) -> None:
    broken = create_async_engine(test_db_url.set(database="db_that_does_not_exist"), poolclass=NullPool)

    async def override() -> AsyncIterator[AsyncSession]:
        async with async_sessionmaker(broken)() as s:
            yield s

    app.dependency_overrides[get_session] = override
    r = await client.get("/api/v1/health")
    await broken.dispose()
    assert r.status_code == 503
    assert r.json() == {"status": "degraded", "database": "error", "pgvector": None}


async def test_worlds_returns_ordered_tree(
    client: AsyncClient, session_maker: async_sessionmaker[AsyncSession]
) -> None:
    async with session_maker() as s:
        await seed_curriculum(s)

    r = await client.get("/api/v1/worlds")
    assert r.status_code == 200
    worlds = r.json()
    assert [w["order_index"] for w in worlds] == [1, 2, 3, 4, 5, 6]
    nodes = [n for w in worlds for n in w["nodes"]]
    assert sum(not n["is_boss_fight"] for n in nodes) == 30
    assert sum(n["is_boss_fight"] for n in nodes) == 6
    for w in worlds:
        assert [n["order_index"] for n in w["nodes"]] == [1, 2, 3, 4, 5, 6]
        assert w["nodes"][-1]["is_boss_fight"] is True

    first = worlds[0]["nodes"][0]
    assert first["slug"] == "w1-postgres-modeling-indexes"
    assert first["status"] == "AVAILABLE"
    assert first["domain_tag"] == "SQL"
    assert first["verification_tracks"] == ["postgres_sql"]
    assert first["starter_lexicon_terms"][0] == "B-Tree Index"
    assert first["official_docs"][0]["url"].startswith("https://www.postgresql.org/")
    embeddings = next(n for w in worlds for n in w["nodes"] if n["slug"] == "w4-embeddings-pgvector-hnsw")
    assert embeddings["prerequisites"] == ["w4-structured-outputs", "w1-explain-analyze"]


async def test_stats_defaults(client: AsyncClient, session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as s:
        await seed_curriculum(s)
    r = await client.get("/api/v1/stats")
    assert r.status_code == 200
    body = r.json()
    assert body["total_xp"] == 0 and body["level"] == 1
    assert (body["level_floor_xp"], body["next_level_xp"], body["progress"]) == (0, 100, 0)
    assert body["current_streak"] == 0 and body["streak_freezes"] == 0 and body["max_streak_freezes"] == 2
    assert body["today_spend_usd"] == 0
    assert body["daily_budget_usd"] == settings.DAILY_BUDGET_USD
    assert body["timezone"] == settings.APP_TIMEZONE
    assert body["local_date"] == local_today().isoformat()


async def test_stats_spend_counts_only_the_local_calendar_day(
    client: AsyncClient, session_maker: async_sessionmaker[AsyncSession]
) -> None:
    start, end = local_day_bounds(local_today())
    async with session_maker() as s:
        await seed_curriculum(s)

        def trace(at: datetime, cost: str) -> LlmTrace:
            return LlmTrace(task_type="t", model_name="m", status="ok", cost_usd=Decimal(cost), created_at=at)

        s.add_all(
            [
                trace(start + timedelta(minutes=1), "0.040000"),  # just after local midnight (UTC: yesterday)
                trace(end - timedelta(minutes=1), "0.010000"),
                trace(start - timedelta(minutes=1), "5.000000"),  # local yesterday: excluded
            ]
        )
        await s.commit()

    r = await client.get("/api/v1/stats")
    assert r.json()["today_spend_usd"] == 0.05


async def test_stats_503_before_seed(client: AsyncClient) -> None:
    r = await client.get("/api/v1/stats")
    assert r.status_code == 503
