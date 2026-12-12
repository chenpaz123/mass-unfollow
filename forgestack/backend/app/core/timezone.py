"""Single source of calendar-day logic: streaks, Vault day rules and budgets use APP_TIMEZONE, never UTC."""

from datetime import date, datetime, time, timedelta

from app.core.config import settings


def local_now() -> datetime:
    return datetime.now(settings.tz)


def local_today() -> date:
    return local_now().date()


def local_day_bounds(day: date) -> tuple[datetime, datetime]:
    """Aware [start, end) datetimes of a local calendar day (DST-safe: each bound localized separately)."""
    return (
        datetime.combine(day, time.min, tzinfo=settings.tz),
        datetime.combine(day + timedelta(days=1), time.min, tzinfo=settings.tz),
    )
