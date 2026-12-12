import asyncio

import pytest
from alembic import command
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.models import Base
from tests.conftest import alembic_config


async def _revision_and_tables(url: URL) -> tuple[str, set[str]]:
    eng = create_async_engine(url, poolclass=NullPool)
    async with eng.connect() as conn:
        rev = await conn.scalar(text("SELECT version_num FROM alembic_version"))
        rows = await conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))
        tables = {r[0] for r in rows}
    await eng.dispose()
    return rev, tables


def test_upgrade_head_is_idempotent_and_reversible(test_db_url: URL) -> None:
    cfg = alembic_config(test_db_url)
    command.upgrade(cfg, "head")  # already at head: must be a clean no-op
    rev, tables = asyncio.run(_revision_and_tables(test_db_url))
    assert rev == "0001"
    assert set(Base.metadata.tables) <= tables
    assert len(Base.metadata.tables) == 15

    command.downgrade(cfg, "base")
    _, tables_after_down = asyncio.run(_revision_and_tables(test_db_url))
    assert not set(Base.metadata.tables) & tables_after_down

    command.upgrade(cfg, "head")
    assert asyncio.run(_revision_and_tables(test_db_url))[0] == "0001"


async def test_generated_tsvector_and_vector_768(engine: AsyncEngine) -> None:
    vec = "[" + ",".join(["0.1"] * 768) + "]"
    async with engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO worlds (slug, title, order_index, description) VALUES ('w','W',1,'')")
        )
        await conn.execute(
            text(
                "INSERT INTO nodes (world_id, slug, title, order_index, is_boss_fight, domain_tag, "
                "prerequisites_json, verification_tracks_json, root_cause_tags_json, youtube_query, "
                "preferred_channels_json, official_docs_json, starter_lexicon_terms_json) "
                "VALUES (1, 'n', 'N', 1, false, 'SQL', '[]', '[]', '[]', '', '[]', '[]', '[]')"
            )
        )
        await conn.execute(
            text(
                "INSERT INTO lessons (node_id, brief_markdown, mermaid_code, failure_modes_json, "
                "prompt_version, content_hash, embedding) "
                "VALUES (1, 'Composite indexes speed up range queries', '', '[]', 'v1', 'h', "
                "CAST(:v AS vector))"
            ),
            {"v": vec},
        )
        hit = await conn.scalar(
            text("SELECT count(*) FROM lessons WHERE search_tsv @@ plainto_tsquery('english', 'index query')")
        )
        assert hit == 1

    with pytest.raises(DBAPIError, match="expected 768 dimensions"):
        async with engine.begin() as conn:
            await conn.execute(text("UPDATE lessons SET embedding = '[1,2,3]'"))


async def test_xp_events_idempotency_key_is_unique(engine: AsyncEngine) -> None:
    insert = text(
        "INSERT INTO xp_events (idempotency_key, event_type, xp_delta) "
        "VALUES ('brief_read:node_1', 'brief', 20)"
    )
    async with engine.begin() as conn:
        await conn.execute(insert)
    with pytest.raises(IntegrityError):
        async with engine.begin() as conn:
            await conn.execute(insert)


async def test_llm_traces_has_cache_hit_column(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        cols = {
            r[0]
            for r in await conn.execute(
                text("SELECT column_name FROM information_schema.columns WHERE table_name = 'llm_traces'")
            )
        }
    assert {"cache_hit", "cost_usd", "cached_tokens", "retry_count"} <= cols
