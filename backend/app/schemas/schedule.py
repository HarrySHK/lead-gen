from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.scheduling.kinds import SCHEDULE_INTERVAL_DAYS, SCHEDULE_KINDS, SCHEDULE_WEEKLY


class ProfileSchedulePayload(BaseModel):
    enabled: bool = False
    kind: Literal["none", "daily", "weekly", "interval_days"] = "none"
    time_utc: str = Field(default="06:00", pattern=r"^([01]\d|2[0-3]):([0-5]\d)$")
    weekday: int | None = Field(default=None, ge=0, le=6)
    interval_days: int | None = Field(default=None, ge=1, le=90)
    next_run_at: datetime | None = None
    last_scheduled_at: datetime | None = None

    @field_validator("kind")
    @classmethod
    def kind_must_be_known(cls, value: str) -> str:
        if value not in SCHEDULE_KINDS:
            raise ValueError(f"kind must be one of {sorted(SCHEDULE_KINDS)}")
        return value

    @model_validator(mode="after")
    def validate_schedule_fields(self) -> ProfileSchedulePayload:
        if not self.enabled:
            return self
        if self.kind == "none":
            raise ValueError("kind cannot be 'none' when schedule is enabled")
        if self.kind == SCHEDULE_WEEKLY and self.weekday is None:
            raise ValueError("weekday is required for weekly schedules")
        if self.kind == SCHEDULE_INTERVAL_DAYS and self.interval_days is None:
            raise ValueError("interval_days is required for interval schedules")
        return self


class ProfileScheduleUpdate(BaseModel):
    enabled: bool = False
    kind: Literal["none", "daily", "weekly", "interval_days"] = "none"
    time_utc: str = Field(default="06:00", pattern=r"^([01]\d|2[0-3]):([0-5]\d)$")
    weekday: int | None = Field(default=None, ge=0, le=6)
    interval_days: int | None = Field(default=None, ge=1, le=90)

    @model_validator(mode="after")
    def validate_schedule_fields(self) -> ProfileScheduleUpdate:
        ProfileSchedulePayload(
            enabled=self.enabled,
            kind=self.kind,
            time_utc=self.time_utc,
            weekday=self.weekday,
            interval_days=self.interval_days,
        )
        return self

    def to_payload(self) -> ProfileSchedulePayload:
        return ProfileSchedulePayload(
            enabled=self.enabled,
            kind=self.kind,
            time_utc=self.time_utc,
            weekday=self.weekday,
            interval_days=self.interval_days,
        )
