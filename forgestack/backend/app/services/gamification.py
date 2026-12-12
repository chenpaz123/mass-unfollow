"""Level curve and node lock-state rules. The backend is the single source of truth for both."""

import math
from collections.abc import Iterable, Mapping

COMPLETED_STATUSES = frozenset({"MASTERED", "RUSTY"})
MAX_STREAK_FREEZES = 2


def level_for_xp(total_xp: int) -> int:
    return math.floor((max(total_xp, 0) / 100) ** 0.65) + 1


def xp_threshold(level: int) -> int:
    """Smallest total_xp that reaches `level` (exact inverse of level_for_xp, robust to float rounding)."""
    if level <= 1:
        return 0
    xp = math.ceil(100 * (level - 1) ** (1 / 0.65))
    while level_for_xp(xp - 1) >= level:
        xp -= 1
    while level_for_xp(xp) < level:
        xp += 1
    return xp


def level_progress(total_xp: int) -> dict[str, int | float]:
    level = level_for_xp(total_xp)
    floor_xp, next_xp = xp_threshold(level), xp_threshold(level + 1)
    return {
        "level": level,
        "level_floor_xp": floor_xp,
        "next_level_xp": next_xp,
        "progress": (total_xp - floor_xp) / (next_xp - floor_xp),
    }


def nodes_to_unlock(statuses: Mapping[str, str], prerequisites: Mapping[str, Iterable[str]]) -> set[str]:
    """Slugs of LOCKED nodes whose every prerequisite is completed (MASTERED or RUSTY)."""
    completed = {slug for slug, status in statuses.items() if status in COMPLETED_STATUSES}
    return {
        slug
        for slug, status in statuses.items()
        if status == "LOCKED" and set(prerequisites.get(slug, ())) <= completed
    }
