from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.enrichment import statuses
from app.enrichment.domain_utils import lead_organization_domain
from app.enrichment.email_patterns import build_email_candidates, parse_person_name
from app.enrichment.email_verify import resolve_owner_email
from app.enrichment.executive_titles import pick_best_executive
from app.enrichment.parsers import normalize_phone
from app.enrichment.providers.pipeline import (
    external_fallback_configured,
    merge_external_hits,
    run_external_fallback,
)
from app.enrichment.providers.types import ExternalEnrichmentHit
from app.enrichment.website_crawler import crawl_website
from app.models.business_lead import BusinessLead
from app.models.enrichment_attempt import EnrichmentAttempt

logger = logging.getLogger(__name__)

OWNER_PHONE_CONFIDENCE_TARGET = 70.0


def _log_attempt(
    db: Session,
    lead_id: uuid.UUID,
    step: str,
    success: bool,
    detail: str | None,
    evidence: dict | None = None,
) -> None:
    db.add(
        EnrichmentAttempt(
            lead_id=lead_id,
            step=step,
            success=success,
            detail=detail,
            evidence=evidence or {},
        )
    )


def _pick_best_phone(signals_list: list, business_phone: str | None) -> tuple[str | None, str | None, float]:
    business_norm = normalize_phone(business_phone or "")
    for _url, _status, signals in signals_list:
        for phone in signals.phones:
            if business_norm and phone == business_norm:
                continue
            return phone, "website_direct", 82.0
    if signals_list:
        for _url, _status, signals in signals_list:
            if signals.phones:
                return signals.phones[0], "website_tel", 58.0
    if business_norm:
        return business_norm, "maps_business_fallback", 35.0
    return None, None, 0.0


def _pick_owner_name(signals_list: list) -> tuple[str | None, str | None]:
    candidates: list[tuple[str | None, str | None]] = []
    for _url, _status, signals in signals_list:
        if signals.owner_name or signals.owner_title:
            candidates.append((signals.owner_name, signals.owner_title))
    if candidates:
        return pick_best_executive(candidates)
    return None, None


def _apply_website_signals(
    db: Session,
    lead: BusinessLead,
    crawl_results: list,
) -> None:
    for url, status, signals in crawl_results:
        _log_attempt(
            db,
            lead.id,
            f"website_fetch:{urlparse_path(url)}",
            status > 0 and status < 400 and bool(signals.phones or signals.owner_name),
            f"HTTP {status}" if status else "fetch failed",
            {
                "url": url,
                "phones": signals.phones[:5],
                "owner_name": signals.owner_name,
            },
        )

    owner_name, owner_title = _pick_owner_name(crawl_results)
    owner_phone, source, confidence = _pick_best_phone(crawl_results, lead.phone)

    if owner_name:
        lead.owner_name = owner_name
    if owner_title:
        lead.owner_title = owner_title

    if owner_phone:
        lead.owner_phone = owner_phone
        lead.owner_phone_source = source
        lead.owner_phone_confidence = confidence

    business_emails = list(lead.emails or [])
    for _url, _status, signals in crawl_results:
        for email in signals.emails:
            if email and email not in business_emails and email != lead.owner_email:
                business_emails.append(email)
    if business_emails != list(lead.emails or []):
        lead.emails = business_emails


def _apply_maps_phone_fallback(db: Session, lead: BusinessLead) -> None:
    _log_attempt(db, lead.id, "precheck", False, "No website on lead")
    lead.owner_phone = normalize_phone(lead.phone or "") or lead.owner_phone
    lead.owner_phone_source = "maps_business_fallback"
    lead.owner_phone_confidence = 35.0 if lead.owner_phone else 0.0


def _should_run_external(lead: BusinessLead) -> bool:
    if not external_fallback_configured():
        return False
    if not lead.owner_name:
        return True
    if not lead.owner_email:
        return True
    confidence = lead.owner_phone_confidence or 0.0
    source = lead.owner_phone_source or ""
    strong_sources = {"website_direct", "external_apollo", "external_hunter"}
    return not (confidence >= OWNER_PHONE_CONFIDENCE_TARGET and source in strong_sources)


def _apply_pattern_owner_email(db: Session, lead: BusinessLead) -> None:
    settings = get_settings()
    if not settings.enrichment_pattern_email_enabled or lead.owner_email:
        return

    parsed = parse_person_name(lead.owner_name or "")
    if not parsed:
        return

    domain = lead_organization_domain(lead)
    if not domain:
        return

    first_name, last_name = parsed
    candidates = build_email_candidates(
        first_name=first_name,
        last_name=last_name,
        domain=domain,
    )
    if not candidates:
        return

    known = list(lead.emails or [])
    hit = resolve_owner_email(
        first_name=first_name,
        last_name=last_name,
        domain=domain,
        known_emails=known,
        candidates=candidates,
        hunter_api_key=settings.hunter_api_key,
        timeout_seconds=settings.enrichment_pattern_timeout_seconds,
        max_verifications=settings.enrichment_pattern_max_verifications,
    )
    if not hit:
        _log_attempt(
            db,
            lead.id,
            "pattern_email",
            False,
            "No verified owner email from patterns",
            {"domain": domain, "patterns_tried": len(candidates)},
        )
        return

    lead.owner_email = hit.email
    _log_attempt(
        db,
        lead.id,
        "pattern_email",
        True,
        hit.detail,
        {
            "email": hit.email,
            "pattern": hit.pattern,
            "source": hit.source,
            "score": hit.score,
        },
    )


def _apply_external_hit(db: Session, lead: BusinessLead, hit: ExternalEnrichmentHit) -> None:
    step = f"external:{hit.provider}"
    success = bool(hit.owner_phone or hit.owner_name or hit.owner_email)
    _log_attempt(
        db,
        lead.id,
        step,
        success,
        hit.detail,
        hit.evidence or {},
    )

    if hit.owner_name and not lead.owner_name:
        lead.owner_name = hit.owner_name
    if hit.owner_title and not lead.owner_title:
        lead.owner_title = hit.owner_title

    if hit.owner_phone:
        current_conf = lead.owner_phone_confidence or 0.0
        if not lead.owner_phone or hit.phone_confidence >= current_conf:
            lead.owner_phone = hit.owner_phone
            lead.owner_phone_source = hit.phone_source
            lead.owner_phone_confidence = hit.phone_confidence

    if hit.owner_email:
        lead.owner_email = hit.owner_email


def _finalize_status(db: Session, lead: BusinessLead) -> str:
    owner_phone = lead.owner_phone
    source = lead.owner_phone_source or ""
    owner_name = lead.owner_name

    if owner_phone and (
        source.startswith("external_") or source not in {"", "maps_business_fallback"}
    ):
        lead.enrichment_status = statuses.FOUND_OWNER_PHONE
    elif owner_phone and source == "maps_business_fallback":
        lead.enrichment_status = statuses.FOUND_BUSINESS_PHONE_ONLY
    elif owner_name:
        lead.enrichment_status = statuses.FOUND_OWNER_NAME_ONLY
    else:
        lead.enrichment_status = statuses.EXHAUSTED

    _log_attempt(
        db,
        lead.id,
        "finalize",
        lead.enrichment_status != statuses.EXHAUSTED,
        lead.enrichment_status,
        {
            "owner_phone": lead.owner_phone,
            "owner_phone_source": lead.owner_phone_source,
            "confidence": lead.owner_phone_confidence,
        },
    )
    return lead.enrichment_status


def enrich_lead(db: Session, lead_id: uuid.UUID, *, force: bool = False) -> str:
    lead = db.get(BusinessLead, lead_id)
    if lead is None:
        return statuses.EXHAUSTED

    if (
        not force
        and lead.enrichment_status in statuses.TERMINAL_STATUSES
        and lead.owner_phone
        and (lead.owner_phone_confidence or 0) >= OWNER_PHONE_CONFIDENCE_TARGET
    ):
        return lead.enrichment_status

    lead.enrichment_status = statuses.IN_PROGRESS
    db.commit()

    if lead.website:
        crawl_results = crawl_website(lead.website)
        _apply_website_signals(db, lead, crawl_results)
    else:
        _apply_maps_phone_fallback(db, lead)

    _apply_pattern_owner_email(db, lead)

    if _should_run_external(lead):
        hits = run_external_fallback(lead)
        merged = merge_external_hits(hits)
        if merged:
            _apply_external_hit(db, lead, merged)
        elif hits:
            for hit in hits:
                _apply_external_hit(db, lead, hit)

    lead.last_enriched_at = datetime.now(tz=UTC)
    status = _finalize_status(db, lead)
    db.commit()
    logger.info("enrichment %s for lead %s", status, lead.id)
    return status


def urlparse_path(url: str) -> str:
    path = urlparse(url).path or "/"
    return path.strip("/") or "home"


def enqueue_leads_for_run(db: Session, run_id: uuid.UUID) -> list[str]:
    from app.models.scrape_run_lead import ScrapeRunLead

    lead_ids = db.scalars(
        select(ScrapeRunLead.lead_id).where(ScrapeRunLead.run_id == run_id)
    ).all()
    return [str(lead_id) for lead_id in lead_ids]


def reconcile_stuck_leads(db: Session) -> list[str]:
    settings = get_settings()
    cutoff = datetime.now(tz=UTC) - timedelta(minutes=settings.enrichment_stuck_minutes)
    stuck = db.scalars(
        select(BusinessLead.id).where(
            BusinessLead.enrichment_status.in_([statuses.PENDING, statuses.IN_PROGRESS]),
            BusinessLead.updated_at < cutoff,
        )
    ).all()
    lead_ids: list[str] = []
    for lead_id in stuck:
        lead = db.get(BusinessLead, lead_id)
        if lead:
            lead.enrichment_status = statuses.PENDING
            lead_ids.append(str(lead_id))
    if lead_ids:
        db.commit()
    return lead_ids


def enrichment_provider_status() -> dict:
    settings = get_settings()
    apollo_key = bool(settings.apollo_api_key.strip())
    hunter_key = bool(settings.hunter_api_key.strip())
    fallback_on = settings.enrichment_external_fallback_enabled
    active = fallback_on and (apollo_key or hunter_key)
    return {
        "external_fallback_enabled": fallback_on,
        "external_fallback_active": active,
        "providers": {
            "apollo": {
                "configured": apollo_key,
                "description": "People search by organization (founder/owner/CEO names and phones)",
            },
            "hunter": {
                "configured": hunter_key,
                "description": "Domain email discovery (executive contacts; phone when returned)",
            },
        },
    }
