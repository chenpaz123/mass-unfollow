import math
from datetime import UTC, date, datetime

import pytest

from app.core.config import settings
from app.core.timezone import local_day_bounds
from app.services.gamification import level_for_xp, level_progress, nodes_to_unlock, xp_threshold


@pytest.mark.parametrize(
    ("xp", "level"),
    [(0, 1), (99, 1), (100, 2), (290, 2), (291, 3), (1000, 5), (10_000, 20)],
)
def test_level_curve(xp: int, level: int) -> None:
    assert level_for_xp(xp) == level == math.floor((xp / 100) ** 0.65) + 1


def test_thresholds_are_exact_inverse() -> None:
    for lvl in range(1, 60):
        t = xp_threshold(lvl)
        assert level_for_xp(t) == lvl
        if t > 0:
            assert level_for_xp(t - 1) == lvl - 1


def test_level_progress() -> None:
    p = level_progress(150)
    assert (p["level"], p["level_floor_xp"], p["next_level_xp"]) == (2, 100, 291)
    assert p["progress"] == pytest.approx(50 / 191)
    assert level_progress(0)["progress"] == 0


def test_unlock_requires_every_prerequisite_completed() -> None:
    prereqs = {"a": [], "b": ["a"], "c": ["a", "x"], "x": [], "d": ["b"]}
    statuses = {"a": "MASTERED", "b": "LOCKED", "c": "LOCKED", "x": "BRIEF_READ", "d": "LOCKED"}
    assert nodes_to_unlock(statuses, prereqs) == {"b"}

    statuses["x"] = "RUSTY"  # rusty nodes were mastered once and still count as completed
    assert nodes_to_unlock(statuses, prereqs) == {"b", "c"}


def test_unlock_never_touches_non_locked_nodes() -> None:
    assert nodes_to_unlock({"a": "AVAILABLE", "b": "MASTERED"}, {"a": [], "b": []}) == set()


def test_local_day_bounds_use_app_timezone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "APP_TIMEZONE", "Asia/Jerusalem")
    start, end = local_day_bounds(date(2026, 12, 12))
    # Local midnight in Jerusalem (UTC+2 in winter) is 22:00 UTC on the previous day.
    assert start == datetime(2026, 12, 11, 22, 0, tzinfo=UTC)
    assert end == datetime(2026, 12, 12, 22, 0, tzinfo=UTC)
