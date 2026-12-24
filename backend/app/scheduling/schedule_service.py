from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scrape_run import ScrapeRun
from app.models.search_profile import SearchProfile
from app.scheduling.kinds import (
    SCHEDULE_DAILY,
    SCHEDULE_INTERVAL_DAYS,
    SCHEDULE_NONE,
    SCHEDULE_WEEKLY,
)
from app.schemas.schedule import ProfileSchedulePayload

TIME_UTC_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

ACTIVE_RUN_STATUSES = frozenset({"queued", "running"})


def parse_time_utc(value: str) -> tuple[int, int]:
    match = TIME_UTC_PATTERN.match(value.strip())
    if not match:
        raise ValueError("time_utc must be HH:MM in 24-hour UTC")
    return int(match.group(1)), int(match.group(2))


def _at_time_utc(day: datetime, hour: int, minute: int) -> datetime:
    return day.replace(hour=hour, minute=minute, second=0, microsecond=0, tzinfo=UTC)


def compute_next_run_at(profile: SearchProfile, *, after: datetime | None = None) -> datetime | None:
    if not profile.schedule_enabled or profile.schedule_kind == SCHEDULE_NONE:
        return None

    hour, minute = parse_time_utc(profile.schedule_time_utc)
    now = after or datetime.now(tz=UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)

    kind = profile.schedule_kind

    if kind == SCHEDULE_DAILY:
        candidate = _at_time_utc(now, hour, minute)
        if candidate <= now:
            candidate += timedelta(days=1)
        return candidate

    if kind == SCHEDULE_WEEKLY:
        weekday = profile.schedule_weekday
        if weekday is None:
            return None
        candidate = _at_time_utc(now, hour, minute)
        days_ahead = (weekday - candidate.weekday()) % 7
        candidate += timedelta(days=days_ahead)
        if candidate <= now:
            candidate += timedelta(days=7)
        return candidate

    if kind == SCHEDULE_INTERVAL_DAYS:
        interval = profile.schedule_interval_days or 1
        anchor = profile.last_scheduled_at or now
        if anchor.tzinfo is None:
            anchor = anchor.replace(tzinfo=UTC)
        base_day = _at_time_utc(anchor, hour, minute)
        if base_day <= anchor:
            base_day += timedelta(days=interval)
        while base_day <= now:
            base_day += timedelta(days=interval)
        return base_day

    return None


def schedule_from_profile(profile: SearchProfile) -> ProfileSchedulePayload:
    return ProfileSchedulePayload(
        enabled=profile.schedule_enabled,
        kind=profile.schedule_kind,
        time_utc=profile.schedule_time_utc,
        weekday=profile.schedule_weekday,
        interval_days=profile.schedule_interval_days,
        next_run_at=profile.next_run_at,
        last_scheduled_at=profile.last_scheduled_at,
    )


def apply_schedule(profile: SearchProfile, payload: ProfileSchedulePayload) -> None:
    if not payload.enabled:
        profile.schedule_enabled = False
        profile.schedule_kind = SCHEDULE_NONE
        profile.schedule_interval_days = None
        profile.schedule_weekday = None
        profile.next_run_at = None
        return

    profile.schedule_enabled = True
    profile.schedule_kind = payload.kind
    profile.schedule_time_utc = payload.time_utc
    profile.schedule_weekday = payload.weekday
    profile.schedule_interval_days = payload.interval_days
    profile.next_run_at = compute_next_run_at(profile, after=datetime.now(tz=UTC))


def profile_has_active_run(db: Session, profile_id: uuid.UUID) -> bool:
    active = db.scalar(
        select(ScrapeRun.id)
        .where(
            ScrapeRun.profile_id == profile_id,
            ScrapeRun.status.in_(ACTIVE_RUN_STATUSES),
        )
        .limit(1)
    )
    return active is not None


def list_due_profiles(db: Session, *, now: datetime | None = None) -> list[SearchProfile]:
    moment = now or datetime.now(tz=UTC)
    return list(
        db.scalars(
            select(SearchProfile).where(
                SearchProfile.is_active.is_(True),
                SearchProfile.schedule_enabled.is_(True),
                SearchProfile.next_run_at.is_not(None),
                SearchProfile.next_run_at <= moment,
            )
        ).all()
    )


def process_due_schedules(db: Session) -> list[str]:
    from app.services.profile_run import queue_profile_scrape

    started: list[str] = []
    now = datetime.now(tz=UTC)

    for profile in list_due_profiles(db, now=now):
        if profile_has_active_run(db, profile.id):
            profile.next_run_at = compute_next_run_at(profile, after=now)
            db.commit()
            continue

        run = queue_profile_scrape(db, profile.id, trigger="scheduled")
        profile.last_scheduled_at = now
        profile.next_run_at = compute_next_run_at(profile, after=now)
        db.commit()
        started.append(str(run.id))

    return started
