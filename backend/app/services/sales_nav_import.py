from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.enrichment import statuses as enrich_statuses
from app.models.business_lead import BusinessLead
from app.models.lead_import_batch import LeadImportBatch
from app.services.dedupe import sales_nav_fingerprint
from app.services.domain_resolver import resolve_company_presence
from app.services.enrichment_service import enrich_lead
from app.services.location_parse import parse_location_text
from app.services.sales_nav_csv import SalesNavRow, parse_sales_nav_csv

logger = logging.getLogger(__name__)


def create_import_batch(
    db: Session,
    *,
    filename: str,
    content: bytes,
) -> tuple[LeadImportBatch, int]:
    rows = parse_sales_nav_csv(content)
    batch = LeadImportBatch(
        filename=filename,
        status="queued",
        stats={"total": len(rows), "created": 0, "skipped": 0},
    )
    db.add(batch)
    db.flush()

    created = 0
    skipped = 0
    now = datetime.now(tz=UTC)

    for row in rows:
        if _upsert_sales_nav_lead(db, batch.id, row, now):
            created += 1
        else:
            skipped += 1

    batch.stats = {"total": len(rows), "created": created, "skipped": skipped}
    db.commit()
    db.refresh(batch)
    return batch, created


def _upsert_sales_nav_lead(
    db: Session,
    batch_id: uuid.UUID,
    row: SalesNavRow,
    now: datetime,
) -> bool:
    fingerprint = sales_nav_fingerprint(row.company, row.full_name, row.linkedin_url)
    existing = db.scalar(select(BusinessLead).where(BusinessLead.fingerprint == fingerprint))
    if existing:
        existing.last_seen_at = now
        existing.import_batch_id = batch_id
        return False

    location = parse_location_text(row.location)
    lead = BusinessLead(
        title=row.company,
        category=row.segment,
        owner_name=row.full_name,
        owner_title=row.title,
        city=location.city,
        state=location.state,
        country=location.country,
        website=row.website,
        lead_source="sales_nav",
        import_batch_id=batch_id,
        fingerprint=fingerprint,
        enrichment_status=enrich_statuses.PENDING,
        first_seen_at=now,
        last_seen_at=now,
        raw_gmaps={
            "sales_nav": {
                "linkedin_url": row.linkedin_url,
                "segment": row.segment,
                "location_raw": row.location,
            }
        },
    )
    db.add(lead)
    return True


def _resolve_and_enrich_lead(db: Session, lead: BusinessLead) -> dict[str, str | bool]:
    meta = dict((lead.raw_gmaps or {}).get("sales_nav") or {})
    csv_website = lead.website

    resolution = resolve_company_presence(
        company=lead.title,
        city=lead.city,
        state=lead.state,
        country=lead.country,
        csv_website=csv_website,
    )

    if resolution.website:
        lead.website = resolution.website
    if resolution.phone and not lead.phone:
        lead.phone = resolution.phone
    if resolution.address and not lead.address:
        lead.address = resolution.address
    if resolution.source_url and not lead.source_url:
        lead.source_url = resolution.source_url

    meta["domain_source"] = resolution.source
    meta["domain"] = resolution.domain
    lead.raw_gmaps = {**(lead.raw_gmaps or {}), "sales_nav": meta}
    db.commit()

    enrich_lead(db, lead.id, force=True)
    db.refresh(lead)

    return {
        "domain_resolved": bool(resolution.website or resolution.domain),
        "domain_source": resolution.source,
        "enrichment_status": lead.enrichment_status,
    }


def _initial_batch_processing_stats(batch: LeadImportBatch, lead_count: int) -> dict:
    return {
        **(batch.stats or {}),
        "total": lead_count,
        "processed": 0,
        "domain_resolved": 0,
        "failed": 0,
    }


def _record_import_row_outcome(
    db: Session,
    batch_id: uuid.UUID,
    *,
    domain_resolved: bool,
    failed: bool,
    error: str | None = None,
) -> None:
    batch = db.scalar(
        select(LeadImportBatch).where(LeadImportBatch.id == batch_id).with_for_update()
    )
    if batch is None:
        return

    stats = dict(batch.stats or {})
    stats["processed"] = int(stats.get("processed", 0)) + 1
    if domain_resolved:
        stats["domain_resolved"] = int(stats.get("domain_resolved", 0)) + 1
    if failed:
        stats["failed"] = int(stats.get("failed", 0)) + 1
        if error:
            errors = list(stats.get("errors") or [])
            if len(errors) < 20:
                errors.append(error)
            stats["errors"] = errors

    batch.stats = stats
    total = int(stats.get("total", 0))
    if total > 0 and int(stats["processed"]) >= total:
        batch.status = "completed"
        batch.finished_at = datetime.now(tz=UTC)
    db.commit()


def dispatch_import_batch(db: Session, batch_id: uuid.UUID) -> int:
    """Mark batch processing and return how many row tasks were queued."""
    batch = db.get(LeadImportBatch, batch_id)
    if batch is None:
        logger.error("import batch not found: %s", batch_id)
        return 0

    if batch.status not in {"queued", "processing"}:
        return 0

    lead_ids = list(
        db.scalars(
            select(BusinessLead.id)
            .where(BusinessLead.import_batch_id == batch_id)
            .order_by(BusinessLead.created_at.asc())
        ).all()
    )

    batch.status = "processing"
    batch.error_message = None
    batch.stats = _initial_batch_processing_stats(batch, len(lead_ids))
    db.commit()

    if not lead_ids:
        batch.status = "completed"
        batch.finished_at = datetime.now(tz=UTC)
        db.commit()

    return len(lead_ids)


def process_import_row(db: Session, lead_id: uuid.UUID, batch_id: uuid.UUID) -> None:
    lead = db.get(BusinessLead, lead_id)
    if lead is None or lead.import_batch_id != batch_id:
        _record_import_row_outcome(
            db,
            batch_id,
            domain_resolved=False,
            failed=True,
            error=f"lead {lead_id} missing",
        )
        return

    try:
        outcome = _resolve_and_enrich_lead(db, lead)
        _record_import_row_outcome(
            db,
            batch_id,
            domain_resolved=bool(outcome.get("domain_resolved")),
            failed=False,
        )
    except Exception as exc:
        logger.exception("import row failed for lead %s", lead_id)
        _record_import_row_outcome(
            db,
            batch_id,
            domain_resolved=False,
            failed=True,
            error=str(exc)[:200],
        )


def process_import_batch(db: Session, batch_id: uuid.UUID) -> None:
    """Process every row in one worker (used in tests; production uses Celery row tasks)."""
    queued = dispatch_import_batch(db, batch_id)
    if queued == 0:
        return

    lead_ids = list(
        db.scalars(
            select(BusinessLead.id)
            .where(BusinessLead.import_batch_id == batch_id)
            .order_by(BusinessLead.created_at.asc())
        ).all()
    )
    for lead_id in lead_ids:
        process_import_row(db, lead_id, batch_id)


def get_import_batch(db: Session, batch_id: uuid.UUID) -> LeadImportBatch | None:
    return db.get(LeadImportBatch, batch_id)


def list_import_batches(db: Session, limit: int = 20) -> list[LeadImportBatch]:
    return list(
        db.scalars(
            select(LeadImportBatch).order_by(LeadImportBatch.created_at.desc()).limit(limit)
        ).all()
    )


def count_batch_leads(db: Session, batch_id: uuid.UUID) -> int:
    return int(
        db.scalar(
            select(func.count()).select_from(BusinessLead).where(
                BusinessLead.import_batch_id == batch_id
            )
        )
        or 0
    )
