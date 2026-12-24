from __future__ import annotations

import csv
import io
import logging
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.business_lead import BusinessLead
from app.models.scrape_run import ScrapeRun
from app.models.scrape_run_lead import ScrapeRunLead
from app.services.dedupe import lead_fingerprint
from app.services.ingest_sanitize import sanitize_ingest_row

logger = logging.getLogger(__name__)


def _normalize_row(row: dict[str, str]) -> dict[str, str]:
    return {str(key).strip().lower(): (value or "").strip() for key, value in row.items()}


def _parse_float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _parse_int(value: str) -> int | None:
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def _parse_emails(value: str) -> list[str]:
    if not value:
        return []
    parts = value.replace(";", ",").split(",")
    return [part.strip() for part in parts if part.strip()]


def _row_get(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        if key in row and row[key]:
            return row[key]
    return ""


def ingest_csv_for_run(
    db: Session,
    run: ScrapeRun,
    csv_text: str,
    *,
    max_leads: int | None = None,
    on_progress: Callable[[dict[str, int]], None] | None = None,
) -> dict[str, int]:
    reader = csv.DictReader(io.StringIO(csv_text))
    stats = {"rows": 0, "created": 0, "updated": 0, "linked": 0}
    linked_total = int(
        db.scalar(
            select(func.count())
            .select_from(ScrapeRunLead)
            .where(ScrapeRunLead.run_id == run.id)
        )
        or 0
    )

    for raw in reader:
        if max_leads is not None and linked_total >= max_leads:
            break
        row = sanitize_ingest_row(_normalize_row(raw))
        title = _row_get(row, "title", "name")
        if not title:
            continue

        stats["rows"] += 1
        place_id = _row_get(row, "place_id") or None
        phone = _row_get(row, "phone") or None
        city = _row_get(row, "city") or None
        fingerprint = lead_fingerprint(title, city, phone)

        lead = None
        if place_id:
            lead = db.scalar(select(BusinessLead).where(BusinessLead.place_id == place_id))
        if lead is None:
            lead = db.scalar(select(BusinessLead).where(BusinessLead.fingerprint == fingerprint))

        is_new = lead is None
        now = datetime.now(tz=UTC)

        if lead is None:
            lead = BusinessLead(
                title=title,
                place_id=place_id,
                fingerprint=fingerprint,
                first_seen_at=now,
                last_seen_at=now,
            )
            db.add(lead)
            stats["created"] += 1
        else:
            lead.last_seen_at = now
            stats["updated"] += 1

        lead.cid = _row_get(row, "cid") or lead.cid
        lead.category = _row_get(row, "category") or lead.category
        lead.phone = phone or lead.phone
        lead.website = _row_get(row, "website") or lead.website
        lead.description = _row_get(row, "descriptions", "description", "about") or lead.description
        lead.address = _row_get(row, "address", "complete_address") or lead.address
        lead.city = city or lead.city
        lead.state = _row_get(row, "state") or lead.state
        lead.country = _row_get(row, "country") or lead.country
        lead.postal_code = _row_get(row, "postal_code") or lead.postal_code
        lead.latitude = _parse_float(_row_get(row, "latitude", "lat")) or lead.latitude
        lead.longitude = _parse_float(_row_get(row, "longitude", "lon")) or lead.longitude
        lead.rating = _parse_float(_row_get(row, "review_rating", "rating")) or lead.rating
        lead.review_count = _parse_int(_row_get(row, "review_count")) or lead.review_count
        lead.source_url = _row_get(row, "link", "source_url") or lead.source_url

        emails = _parse_emails(_row_get(row, "emails", "email"))
        if emails:
            lead.emails = emails

        prior_raw = lead.raw_gmaps if isinstance(lead.raw_gmaps, dict) else {}
        row_raw = raw if isinstance(raw, dict) else {}
        lead.raw_gmaps = {**prior_raw, **row_raw}
        if not lead.fingerprint:
            lead.fingerprint = fingerprint
        if not lead.place_id and place_id:
            lead.place_id = place_id

        db.flush()

        existing_link = db.scalar(
            select(ScrapeRunLead).where(
                ScrapeRunLead.run_id == run.id,
                ScrapeRunLead.lead_id == lead.id,
            )
        )
        if existing_link is None:
            db.add(ScrapeRunLead(run_id=run.id, lead_id=lead.id, is_new=is_new))
            stats["linked"] += 1
            linked_total += 1

        if max_leads is not None and linked_total >= max_leads:
            db.commit()
            if on_progress:
                on_progress(dict(stats))
            logger.info("ingest capped at %s leads for run %s", max_leads, run.id)
            return stats

        if on_progress and stats["rows"] % 20 == 0:
            db.commit()
            on_progress(dict(stats))

    db.commit()
    logger.info("ingest complete for run %s: %s", run.id, stats)
    return stats
