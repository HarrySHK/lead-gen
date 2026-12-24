from __future__ import annotations

import uuid

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session

from app.models.business_lead import BusinessLead
from app.models.scrape_run_lead import ScrapeRunLead
from app.schemas.lead_filters import LeadFilterParams
from app.services.lead_location_filter import (
    city_filter_terms,
    country_filter_terms,
    location_predicate,
    state_filter_terms,
)

MAX_EXPORT_ROWS = 10_000


def build_lead_predicates(params: LeadFilterParams) -> list[ColumnElement[bool]]:
    predicates: list[ColumnElement[bool]] = []

    if params.search:
        term = f"%{params.search.strip()}%"
        predicates.append(
            BusinessLead.title.ilike(term)
            | BusinessLead.city.ilike(term)
            | BusinessLead.category.ilike(term)
            | BusinessLead.address.ilike(term)
            | BusinessLead.owner_name.ilike(term)
        )

    if params.category:
        predicates.append(BusinessLead.category.ilike(f"%{params.category.strip()}%"))

    if params.country:
        country_clause = location_predicate(
            BusinessLead.country,
            country_filter_terms(params.country),
        )
        if country_clause is not None:
            predicates.append(country_clause)

    if params.state:
        state_clause = location_predicate(
            BusinessLead.state,
            state_filter_terms(params.state, params.country),
        )
        if state_clause is not None:
            predicates.append(state_clause)

    if params.city:
        city_clause = location_predicate(
            BusinessLead.city,
            city_filter_terms(params.city),
        )
        if city_clause is not None:
            predicates.append(city_clause)

    if params.has_email is True:
        predicates.append(func.coalesce(func.array_length(BusinessLead.emails, 1), 0) > 0)

    if params.has_email is False:
        predicates.append(func.coalesce(func.array_length(BusinessLead.emails, 1), 0) == 0)

    if params.has_website is True:
        predicates.append(BusinessLead.website.is_not(None))
        predicates.append(BusinessLead.website != "")

    if params.has_website is False:
        predicates.append(or_(BusinessLead.website.is_(None), BusinessLead.website == ""))

    if params.min_rating is not None:
        predicates.append(BusinessLead.rating.is_not(None))
        predicates.append(BusinessLead.rating >= params.min_rating)

    if params.enrichment_status:
        predicates.append(BusinessLead.enrichment_status == params.enrichment_status.strip())

    if params.has_owner_phone is True:
        predicates.append(BusinessLead.owner_phone.is_not(None))
        predicates.append(BusinessLead.owner_phone != "")

    if params.has_owner_phone is False:
        predicates.append(or_(BusinessLead.owner_phone.is_(None), BusinessLead.owner_phone == ""))

    if params.has_owner_name is True:
        predicates.append(BusinessLead.owner_name.is_not(None))
        predicates.append(BusinessLead.owner_name != "")

    if params.has_owner_name is False:
        predicates.append(or_(BusinessLead.owner_name.is_(None), BusinessLead.owner_name == ""))

    if params.import_batch_id is not None:
        predicates.append(BusinessLead.import_batch_id == params.import_batch_id)

    if params.lead_source:
        predicates.append(BusinessLead.lead_source == params.lead_source.strip())

    return predicates


def lead_select(params: LeadFilterParams):
    query = select(BusinessLead)
    if params.run_id is not None:
        query = query.join(ScrapeRunLead, ScrapeRunLead.lead_id == BusinessLead.id).where(
            ScrapeRunLead.run_id == params.run_id
        )
    for predicate in build_lead_predicates(params):
        query = query.where(predicate)
    return query.order_by(BusinessLead.last_seen_at.desc())


def count_leads(db: Session, params: LeadFilterParams) -> int:
    count_query = select(func.count(BusinessLead.id)).select_from(BusinessLead)
    if params.run_id is not None:
        count_query = count_query.join(
            ScrapeRunLead, ScrapeRunLead.lead_id == BusinessLead.id
        ).where(ScrapeRunLead.run_id == params.run_id)
    for predicate in build_lead_predicates(params):
        count_query = count_query.where(predicate)
    return db.scalar(count_query) or 0


def fetch_leads_page(
    db: Session,
    params: LeadFilterParams,
    page: int,
    page_size: int,
) -> list[BusinessLead]:
    query = lead_select(params).offset((page - 1) * page_size).limit(page_size)
    return list(db.scalars(query).all())


def fetch_leads_for_export(db: Session, params: LeadFilterParams) -> list[BusinessLead]:
    total = count_leads(db, params)
    limit = min(total, MAX_EXPORT_ROWS)
    if limit == 0:
        return []
    query = lead_select(params).limit(limit)
    return list(db.scalars(query).all())


def params_from_query(
    *,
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
    return LeadFilterParams(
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
