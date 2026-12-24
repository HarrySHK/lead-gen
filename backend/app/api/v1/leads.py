import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.business_lead import BusinessLead
from app.models.enrichment_attempt import EnrichmentAttempt
from app.schemas.enrichment import EnrichmentAttemptResponse, ReEnrichResponse
from app.schemas.lead import LeadListResponse, LeadResponse
from app.schemas.lead_filters import LeadFilterParams
from app.worker.tasks import enrich_lead_task
from app.services.excel_export import leads_to_workbook
from app.services.lead_query import (
    MAX_EXPORT_ROWS,
    count_leads,
    fetch_leads_for_export,
    fetch_leads_page,
    params_from_query,
)

router = APIRouter()


def _filters_from_query(
    search: str | None = None,
    category: str | None = None,
    country: str | None = None,
    state: str | None = None,
    city: str | None = None,
    has_email: bool | None = None,
    has_website: bool | None = None,
    min_rating: float | None = None,
    run_id: uuid.UUID | None = None,
    enrichment_status: str | None = None,
    has_owner_phone: bool | None = None,
    has_owner_name: bool | None = None,
    import_batch_id: uuid.UUID | None = None,
    lead_source: str | None = None,
) -> LeadFilterParams:
    return params_from_query(
        search=search,
        category=category,
        country=country,
        state=state,
        city=city,
        has_email=has_email,
        has_website=has_website,
        min_rating=min_rating,
        run_id=run_id,
        enrichment_status=enrichment_status,
        has_owner_phone=has_owner_phone,
        has_owner_name=has_owner_name,
        import_batch_id=import_batch_id,
        lead_source=lead_source,
    )


@router.get("/leads", response_model=LeadListResponse)
def list_leads(
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: str | None = None,
    category: str | None = None,
    country: str | None = None,
    state: str | None = None,
    city: str | None = None,
    has_email: bool | None = None,
    has_website: bool | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    run_id: uuid.UUID | None = None,
    enrichment_status: str | None = None,
    has_owner_phone: bool | None = None,
    has_owner_name: bool | None = None,
    import_batch_id: uuid.UUID | None = None,
    lead_source: str | None = None,
) -> LeadListResponse:
    filters = _filters_from_query(
        search=search,
        category=category,
        country=country,
        state=state,
        city=city,
        has_email=has_email,
        has_website=has_website,
        min_rating=min_rating,
        run_id=run_id,
        enrichment_status=enrichment_status,
        has_owner_phone=has_owner_phone,
        has_owner_name=has_owner_name,
        import_batch_id=import_batch_id,
        lead_source=lead_source,
    )
    total = count_leads(db, filters)
    rows = fetch_leads_page(db, filters, page, page_size)

    return LeadListResponse(
        items=[LeadResponse.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/leads/export.xlsx")
def export_leads_get(
    db: Session = Depends(get_db),
    search: str | None = None,
    category: str | None = None,
    country: str | None = None,
    state: str | None = None,
    city: str | None = None,
    has_email: bool | None = None,
    has_website: bool | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    run_id: uuid.UUID | None = None,
    enrichment_status: str | None = None,
    has_owner_phone: bool | None = None,
    has_owner_name: bool | None = None,
    import_batch_id: uuid.UUID | None = None,
    lead_source: str | None = None,
) -> Response:
    filters = _filters_from_query(
        search=search,
        category=category,
        country=country,
        state=state,
        city=city,
        has_email=has_email,
        has_website=has_website,
        min_rating=min_rating,
        run_id=run_id,
        enrichment_status=enrichment_status,
        has_owner_phone=has_owner_phone,
        has_owner_name=has_owner_name,
        import_batch_id=import_batch_id,
        lead_source=lead_source,
    )
    return _export_response(db, filters)


@router.delete("/leads/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    lead = db.get(BusinessLead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    db.delete(lead)
    db.commit()


@router.get("/leads/{lead_id}/enrichment", response_model=list[EnrichmentAttemptResponse])
def list_enrichment_attempts(
    lead_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> list[EnrichmentAttempt]:
    lead = db.get(BusinessLead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    return list(
        db.scalars(
            select(EnrichmentAttempt)
            .where(EnrichmentAttempt.lead_id == lead_id)
            .order_by(EnrichmentAttempt.created_at.desc())
        ).all()
    )


@router.post(
    "/leads/{lead_id}/re-enrich",
    response_model=ReEnrichResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def re_enrich_lead(lead_id: uuid.UUID, db: Session = Depends(get_db)) -> ReEnrichResponse:
    lead = db.get(BusinessLead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    from app.enrichment import statuses as enrich_statuses

    lead.enrichment_status = enrich_statuses.PENDING
    db.commit()
    enrich_lead_task.delay(str(lead_id), force=True)

    return ReEnrichResponse(
        lead_id=lead_id,
        message="Enrichment queued",
        task="enrich.lead",
    )


@router.post("/leads/export")
def export_leads_post(
    filters: LeadFilterParams,
    db: Session = Depends(get_db),
) -> Response:
    return _export_response(db, filters)


def _export_response(db: Session, filters: LeadFilterParams) -> Response:
    total = count_leads(db, filters)
    rows = fetch_leads_for_export(db, filters)
    truncated = total > MAX_EXPORT_ROWS
    note = None
    if truncated:
        note = f"Export capped at {MAX_EXPORT_ROWS} rows (total matching: {total})"

    content = leads_to_workbook(rows, export_note=note)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%d_%H%M%S")
    filename = f"leads_export_{stamp}.xlsx"

    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
