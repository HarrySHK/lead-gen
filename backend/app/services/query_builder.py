from app.models.search_profile import SearchProfile
from app.services.scrape_limits import resolve_scrape_job_limits, search_radius_meters


def build_location_segment(profile: SearchProfile) -> str:
    parts = [profile.city, profile.state, profile.country]
    return ", ".join(part.strip() for part in parts if part and part.strip())


def build_keywords(profile: SearchProfile) -> list[str]:
    location = build_location_segment(profile)
    if not profile.categories:
        msg = "At least one category is required"
        raise ValueError(msg)

    keywords: list[str] = []
    for category in profile.categories:
        label = str(category).strip()
        if not label:
            continue
        if location:
            keywords.append(f"{label} in {location}")
        else:
            keywords.append(label)

    if not keywords:
        msg = "At least one valid category is required"
        raise ValueError(msg)

    return keywords


def build_gosom_job_body(profile: SearchProfile, job_name: str) -> dict:
    filters = profile.filters or {}
    keywords = build_keywords(profile)

    _max_leads, depth, max_time = resolve_scrape_job_limits(profile)

    return {
        "name": job_name,
        "keywords": keywords,
        "lang": str(filters.get("lang", "en"))[:2],
        "zoom": int(filters.get("zoom", 15)),
        "lat": str(filters.get("lat", "")),
        "lon": str(filters.get("lon", "")),
        "fast_mode": bool(filters.get("fast_mode", False)),
        "radius": search_radius_meters(profile),
        "depth": depth,
        "email": bool(filters.get("extract_email", False)),
        "extra_reviews": bool(filters.get("extra_reviews", False)),
        "max_time": max_time,
        "proxies": list(filters.get("proxies", [])),
    }
