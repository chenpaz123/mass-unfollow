"""Idempotent curriculum loader: upserts worlds/nodes by slug, never touches learner progress."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Node, UserStats, World
from app.services.gamification import nodes_to_unlock

log = logging.getLogger(__name__)

SINGLE_USER_ID = 1


@dataclass(frozen=True)
class SeedResult:
    worlds: int
    learning_nodes: int
    boss_fights: int
    unlocked: int


def load_seed(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    slugs = [n["slug"] for w in data["worlds"] for n in w["nodes"]]
    if len(slugs) != len(set(slugs)):
        raise ValueError("curriculum seed has duplicate node slugs")
    known = set(slugs)
    for w in data["worlds"]:
        for n in w["nodes"]:
            missing = set(n["prerequisites"]) - known
            if missing:
                raise ValueError(f"node {n['slug']} has unknown prerequisites: {sorted(missing)}")
    return data


async def refresh_lock_states(session: AsyncSession) -> int:
    rows = (await session.execute(select(Node.slug, Node.status, Node.prerequisites_json))).all()
    unlock = nodes_to_unlock({r.slug: r.status for r in rows}, {r.slug: r.prerequisites_json for r in rows})
    if unlock:
        await session.execute(update(Node).where(Node.slug.in_(unlock)).values(status="AVAILABLE"))
    return len(unlock)


async def seed_curriculum(session: AsyncSession, path: Path | None = None) -> SeedResult:
    data = load_seed(path or settings.SEED_PATH)

    for w in data["worlds"]:
        world_values = {k: w[k] for k in ("slug", "title", "order_index", "description")}
        stmt = insert(World).values(**world_values)
        stmt = stmt.on_conflict_do_update(
            index_elements=[World.slug], set_={k: stmt.excluded[k] for k in world_values if k != "slug"}
        )
        world_id = await session.scalar(stmt.returning(World.id))

        for n in w["nodes"]:
            # Curriculum content only; status / mastery / review timestamps are learner progress.
            content = {
                "world_id": world_id,
                "slug": n["slug"],
                "title": n["title"],
                "order_index": n["order_index"],
                "is_boss_fight": n["is_boss_fight"],
                "domain_tag": n["domain_tag"],
                "prerequisites_json": n["prerequisites"],
                "verification_tracks_json": n["verification_tracks"],
                "root_cause_tags_json": n["root_cause_tags"],
                "youtube_query": n["youtube_query"],
                "preferred_channels_json": n["preferred_channels"],
                "official_docs_json": n["official_docs"],
                "starter_lexicon_terms_json": n["starter_lexicon_terms"],
            }
            stmt = insert(Node).values(**content, status="LOCKED")
            stmt = stmt.on_conflict_do_update(
                index_elements=[Node.slug], set_={k: stmt.excluded[k] for k in content if k != "slug"}
            )
            await session.execute(stmt)

    unlocked = await refresh_lock_states(session)
    await session.execute(
        insert(UserStats).values(id=SINGLE_USER_ID, total_xp=0, level=1).on_conflict_do_nothing()
    )
    await session.commit()

    counts = (
        await session.execute(
            select(
                select(func.count()).select_from(World).scalar_subquery(),
                select(func.count()).where(Node.is_boss_fight.is_(False)).scalar_subquery(),
                select(func.count()).where(Node.is_boss_fight.is_(True)).scalar_subquery(),
            )
        )
    ).one()
    result = SeedResult(*counts, unlocked=unlocked)
    log.info("Curriculum seeded: %s", result)
    return result
