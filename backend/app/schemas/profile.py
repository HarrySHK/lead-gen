from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.schedule import ProfileSchedulePayload, ProfileScheduleUpdate

if TYPE_CHECKING:
    from app.models.search_profile import SearchProfile


class ProfileFilters(BaseModel):
    lang: str = "en"
    max_leads: int = Field(default=50, ge=1, le=1000)
    category_scrape_mode: Literal["combined", "per_category"] = "combined"
    depth: int = Field(default=1, ge=1, le=100)
    extract_email: bool = False
    max_time_seconds: int = Field(default=600, ge=180, le=7200)
    zoom: int = Field(default=15, ge=1, le=21)
    radius: int = Field(default=10000, ge=100)
    fast_mode: bool = False
    lat: str = ""
    lon: str = ""
    extra_reviews: bool = False


class SearchProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    categories: list[str] = Field(min_length=1)
    country: str | None = None
    state: str | None = None
    city: str | None = None
    filters: ProfileFilters = Field(default_factory=ProfileFilters)
    notes: str | None = None
    schedule: ProfileScheduleUpdate | None = None

    @model_validator(mode="after")
    def validate_location(self) -> SearchProfileCreate:
        country = (self.country or "").strip()
        state = (self.state or "").strip()
        city = (self.city or "").strip()
        if not country:
            msg = "Country is required for scraping"
            raise ValueError(msg)
        if city and not state:
            msg = "State or region is required when a city is selected"
            raise ValueError(msg)
        return self


class SearchProfileResponse(BaseModel):
    id: uuid.UUID
    name: str
    categories: list[str]
    country: str | None
    state: str | None
    city: str | None
    filters: dict
    is_active: bool
    notes: str | None
    schedule: ProfileSchedulePayload
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


def profile_to_response(profile: SearchProfile) -> SearchProfileResponse:
    from app.scheduling.schedule_service import schedule_from_profile

    return SearchProfileResponse(
        id=profile.id,
        name=profile.name,
        categories=profile.categories,
        country=profile.country,
        state=profile.state,
        city=profile.city,
        filters=profile.filters,
        is_active=profile.is_active,
        notes=profile.notes,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
        schedule=schedule_from_profile(profile),
    )
