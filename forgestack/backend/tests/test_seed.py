import json
from pathlib import Path

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models import Node, UserStats, World
from app.services.seed import load_seed, seed_curriculum


async def _counts(session: AsyncSession) -> tuple[int, int, int, int]:
    worlds = await session.scalar(select(func.count()).select_from(World))
    learning = await session.scalar(select(func.count()).where(Node.is_boss_fight.is_(False)))
    bosses = await session.scalar(select(func.count()).where(Node.is_boss_fight.is_(True)))
    users = await session.scalar(select(func.count()).select_from(UserStats))
    return worlds, learning, bosses, users


async def test_seed_counts_and_initial_lock_states(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as s:
        result = await seed_curriculum(s)
        assert (result.worlds, result.learning_nodes, result.boss_fights, result.unlocked) == (6, 30, 6, 1)
        assert await _counts(s) == (6, 30, 6, 1)

        statuses = dict((await s.execute(select(Node.slug, Node.status))).tuples().all())
        assert {slug for slug, st in statuses.items() if st == "AVAILABLE"} == {
            "w1-postgres-modeling-indexes"
        }
        assert sum(st == "LOCKED" for st in statuses.values()) == 35

        stats = await s.get(UserStats, 1)
        assert stats is not None and (stats.total_xp, stats.level, stats.streak_freezes) == (0, 1, 0)


async def test_seed_twice_creates_no_duplicates(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as s:
        await seed_curriculum(s)
        ids_before = dict((await s.execute(select(Node.slug, Node.id))).tuples().all())
        second = await seed_curriculum(s)
        assert second.unlocked == 0
        assert await _counts(s) == (6, 30, 6, 1)
        assert dict((await s.execute(select(Node.slug, Node.id))).tuples().all()) == ids_before


async def test_reseed_preserves_progress_and_unlocks_dependents(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as s:
        await seed_curriculum(s)
        await s.execute(
            update(Node)
            .where(Node.slug == "w1-postgres-modeling-indexes")
            .values(status="MASTERED", mastery_score=100)
        )
        await s.execute(update(UserStats).values(total_xp=450))
        await s.commit()

        result = await seed_curriculum(s)
        assert result.unlocked == 1
        rows = dict((await s.execute(select(Node.slug, Node.status))).tuples().all())
        assert rows["w1-postgres-modeling-indexes"] == "MASTERED"
        assert rows["w1-explain-analyze"] == "AVAILABLE"
        assert rows["w1-acid-transactions-locks"] == "LOCKED"
        stats = await s.get(UserStats, 1, populate_existing=True)
        assert stats is not None and stats.total_xp == 450


def test_seed_file_is_consistent() -> None:
    data = load_seed(settings.SEED_PATH)
    nodes = [n for w in data["worlds"] for n in w["nodes"]]
    assert len(data["worlds"]) == 6 and len(nodes) == 36
    assert all(sum(n["is_boss_fight"] for n in w["nodes"]) == 1 for w in data["worlds"])


def test_seed_rejects_unknown_prerequisite(tmp_path: Path) -> None:
    data = json.loads(settings.SEED_PATH.read_text())
    data["worlds"][0]["nodes"][1]["prerequisites"] = ["does-not-exist"]
    bad = tmp_path / "seed.json"
    bad.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="unknown prerequisites"):
        load_seed(bad)
