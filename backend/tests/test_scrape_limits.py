import uuid

from app.models.search_profile import SearchProfile
from app.services.scrape_limits import (
    DEFAULT_SCRAPE_LEADS,
    clamp_max_leads,
    depth_for_max_leads,
    max_leads_from_filters,
    max_time_seconds_for_scrape,
    resolve_scrape_job_limits,
    worker_poll_timeout_seconds,
)


def test_clamp_max_leads() -> None:
    assert clamp_max_leads(200) == 200
    assert clamp_max_leads(0) == 1
    assert clamp_max_leads(50) == 50


def test_depth_scales_with_lead_target() -> None:
    assert depth_for_max_leads(50, 1) >= depth_for_max_leads(16, 1)


def test_legacy_depth_maps_to_max_leads() -> None:
    assert max_leads_from_filters({"depth": 2}, keyword_count=1) == 32


def test_max_time_allows_email_scrape() -> None:
    assert max_time_seconds_for_scrape(50, extract_email=True) >= 600
    assert max_time_seconds_for_scrape(1000, extract_email=True) == 7200
    assert worker_poll_timeout_seconds(7200) >= 7800


def test_clamp_1000() -> None:
    assert clamp_max_leads(2000) == 1000


def test_resolve_scrape_job_limits_default() -> None:
    profile = SearchProfile(
        id=uuid.uuid4(),
        name="Test",
        categories=["spa"],
        city="Austin",
        state="Texas",
        country="United States",
        filters={},
    )
    max_leads, depth, max_time = resolve_scrape_job_limits(profile)
    assert max_leads == DEFAULT_SCRAPE_LEADS
    assert depth >= 1
    assert max_time >= 180
