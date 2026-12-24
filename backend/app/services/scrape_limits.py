from __future__ import annotations

import math

from app.models.search_profile import SearchProfile

MAX_SCRAPE_LEADS = 1000
MIN_SCRAPE_LEADS = 1
DEFAULT_SCRAPE_LEADS = 50

RESULTS_PER_DEPTH_PER_KEYWORD = 16
MAX_GOSOM_DEPTH = 10
MAX_GOSOM_TIME_SECONDS = 7200
MAX_WORKER_POLL_SECONDS = 10800

PLACES_PER_MINUTE = 40


def clamp_max_leads(value: int | None) -> int:
    if value is None:
        return DEFAULT_SCRAPE_LEADS
    return max(MIN_SCRAPE_LEADS, min(MAX_SCRAPE_LEADS, int(value)))


def max_leads_from_filters(filters: dict | None, *, keyword_count: int) -> int:
    data = filters or {}
    if "max_leads" in data:
        max_leads = clamp_max_leads(data.get("max_leads"))
    elif "depth" in data:
        depth = max(1, int(data.get("depth") or 1))
        max_leads = clamp_max_leads(depth * RESULTS_PER_DEPTH_PER_KEYWORD * max(1, keyword_count))
    else:
        max_leads = DEFAULT_SCRAPE_LEADS
    return max_leads


def depth_for_max_leads(max_leads: int, keyword_count: int, *, per_category: bool = False) -> int:
    keywords = 1 if per_category else max(1, keyword_count)
    per_keyword = max(1, math.ceil(max_leads / keywords))
    depth = math.ceil(per_keyword / RESULTS_PER_DEPTH_PER_KEYWORD)
    return max(1, min(MAX_GOSOM_DEPTH, depth))


def max_time_seconds_for_scrape(max_leads: int, *, extract_email: bool) -> int:
    leads = clamp_max_leads(max_leads)
    per_lead_seconds = 12 if extract_email else 6
    seconds = leads * per_lead_seconds
    floor = 600 if extract_email else 360
    return max(floor, min(MAX_GOSOM_TIME_SECONDS, seconds))


def worker_poll_timeout_seconds(gosom_max_time: int) -> int:
    return min(MAX_WORKER_POLL_SECONDS, max(gosom_max_time + 600, 900))


def estimate_scrape_minutes(max_leads: int, *, extract_email: bool) -> int:
    return max(3, math.ceil(max_time_seconds_for_scrape(max_leads, extract_email=extract_email) / 60))


def _keyword_count(profile: SearchProfile) -> int:
    count = len([item for item in (profile.categories or []) if str(item).strip()])
    return max(1, count)


def _per_category_mode(filters: dict | None) -> bool:
    return str((filters or {}).get("category_scrape_mode") or "combined").lower() == "per_category"


def search_radius_meters(profile: SearchProfile) -> int:
    filters = profile.filters or {}
    if filters.get("radius"):
        return max(1000, int(filters["radius"]))
    city = (profile.city or "").strip()
    state = (profile.state or "").strip()
    if city:
        return 10000
    if state:
        return 50000
    return 80000


def resolve_scrape_job_limits(profile: SearchProfile) -> tuple[int, int, int]:
    keywords = _keyword_count(profile)
    filters = profile.filters or {}
    per_category = _per_category_mode(filters) or keywords == 1
    max_leads = max_leads_from_filters(filters, keyword_count=keywords)
    depth = depth_for_max_leads(max_leads, keywords, per_category=per_category)
    max_time = max_time_seconds_for_scrape(
        max_leads,
        extract_email=bool(filters.get("extract_email", False)),
    )
    return max_leads, depth, max_time
