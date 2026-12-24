from __future__ import annotations

import csv
import io
import logging
import time
from dataclasses import dataclass

from app.core.config import get_settings
from app.services.gosom_client import GmapsScraperClient, GmapsScraperError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MapsCompanyHit:
    title: str
    website: str | None
    phone: str | None
    address: str | None
    city: str | None
    state: str | None
    source_url: str | None


def _build_keyword(company: str, city: str | None, state: str | None, country: str | None) -> str:
    location_parts = [part for part in (city, state, country) if part]
    if location_parts:
        return f"{company} {', '.join(location_parts)}"
    return company


def _pick_best_row(rows: list[dict[str, str]], company: str) -> MapsCompanyHit | None:
    if not rows:
        return None
    company_norm = company.strip().lower()

    def score(row: dict[str, str]) -> int:
        title = (row.get("title") or row.get("name") or "").lower()
        if title == company_norm:
            return 100
        if company_norm in title or title in company_norm:
            return 70
        return 10

    best = max(rows, key=score)
    title = (best.get("title") or best.get("name") or company).strip()
    return MapsCompanyHit(
        title=title,
        website=(best.get("website") or "").strip() or None,
        phone=(best.get("phone") or "").strip() or None,
        address=(best.get("address") or best.get("complete_address") or "").strip() or None,
        city=(best.get("city") or "").strip() or None,
        state=(best.get("state") or "").strip() or None,
        source_url=(best.get("link") or best.get("source_url") or "").strip() or None,
    )


def lookup_company_on_maps(
    *,
    company: str,
    city: str | None,
    state: str | None,
    country: str | None,
) -> MapsCompanyHit | None:
    settings = get_settings()
    if not settings.sales_nav_maps_lookup_enabled:
        return None

    keyword = _build_keyword(company, city, state, country)
    body = {
        "name": f"import-{company[:40]}",
        "keywords": [keyword],
        "lang": "en",
        "zoom": 15,
        "lat": "",
        "lon": "",
        "fast_mode": True,
        "radius": 10000,
        "depth": 1,
        "email": False,
        "extra_reviews": False,
        "max_time": int(settings.sales_nav_maps_max_time_seconds),
        "proxies": [],
    }

    client = GmapsScraperClient()
    try:
        job_id = client.create_job(body)
    except GmapsScraperError as exc:
        logger.info("maps lookup create failed for %s: %s", company, exc)
        return None

    deadline = time.monotonic() + min(settings.sales_nav_maps_max_time_seconds, 240)
    poll = settings.gmaps_poll_interval_seconds
    status = ""

    while time.monotonic() < deadline:
        time.sleep(poll)
        try:
            job = client.get_job(job_id)
        except GmapsScraperError:
            return None
        status = str(job.get("Status") or job.get("status") or "").lower()
        if status == "ok":
            break
        if status == "failed":
            return None

    if status != "ok":
        return None

    try:
        csv_text = client.download_csv(job_id)
    except GmapsScraperError:
        return None

    reader = csv.DictReader(io.StringIO(csv_text))
    rows = [dict(row) for row in reader]
    return _pick_best_row(rows, company)
