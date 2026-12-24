from datetime import UTC, datetime

from app.models.search_profile import SearchProfile
from app.scheduling.kinds import SCHEDULE_DAILY, SCHEDULE_INTERVAL_DAYS, SCHEDULE_WEEKLY
from app.scheduling.schedule_service import compute_next_run_at


def test_daily_next_run_is_later_today_or_tomorrow() -> None:
    profile = SearchProfile(
        name="Daily",
        categories=["spa"],
        filters={},
        schedule_enabled=True,
        schedule_kind=SCHEDULE_DAILY,
        schedule_time_utc="23:59",
    )
    after = datetime(2026, 3, 28, 12, 0, tzinfo=UTC)
    nxt = compute_next_run_at(profile, after=after)
    assert nxt is not None
    assert nxt > after
    assert nxt.hour == 23 and nxt.minute == 59


def test_weekly_next_run_targets_weekday() -> None:
    profile = SearchProfile(
        name="Weekly",
        categories=["spa"],
        filters={},
        schedule_enabled=True,
        schedule_kind=SCHEDULE_WEEKLY,
        schedule_time_utc="09:00",
        schedule_weekday=0,
    )
    after = datetime(2026, 3, 28, 10, 0, tzinfo=UTC)
    nxt = compute_next_run_at(profile, after=after)
    assert nxt is not None
    assert nxt.weekday() == 0


def test_interval_days_advances_from_last_run() -> None:
    profile = SearchProfile(
        name="Every 3 days",
        categories=["spa"],
        filters={},
        schedule_enabled=True,
        schedule_kind=SCHEDULE_INTERVAL_DAYS,
        schedule_interval_days=3,
        schedule_time_utc="06:00",
        last_scheduled_at=datetime(2026, 3, 25, 6, 0, tzinfo=UTC),
    )
    after = datetime(2026, 3, 28, 7, 0, tzinfo=UTC)
    nxt = compute_next_run_at(profile, after=after)
    assert nxt is not None
    assert nxt.day == 31
