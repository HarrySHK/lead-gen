from __future__ import annotations

import time

from app.core.config import Settings, get_settings
from app.enrichment.domain_utils import lead_organization_domain
from app.enrichment.executive_titles import executive_title_rank
from app.enrichment.providers.apollo import apollo_enrich_lead
from app.enrichment.providers.hunter import hunter_enrich_domain
from app.enrichment.providers.types import ExternalEnrichmentHit
from app.models.business_lead import BusinessLead


def external_fallback_configured(settings: Settings | None = None) -> bool:
    cfg = settings or get_settings()
    if not cfg.enrichment_external_fallback_enabled:
        return False
    return bool(cfg.apollo_api_key.strip() or cfg.hunter_api_key.strip())


def run_external_fallback(lead: BusinessLead) -> list[ExternalEnrichmentHit]:
    settings = get_settings()
    if not external_fallback_configured(settings):
        return []

    domain = lead_organization_domain(lead)
    timeout = settings.enrichment_external_timeout_seconds
    results: list[ExternalEnrichmentHit] = []

    if settings.apollo_api_key.strip():
        hit = apollo_enrich_lead(
            api_key=settings.apollo_api_key.strip(),
            timeout_seconds=timeout,
            domain=domain,
            organization_name=lead.title,
            city=lead.city,
            state=lead.state,
        )
        if hit:
            results.append(hit)
        time.sleep(settings.enrichment_external_delay_seconds)

    if settings.hunter_api_key.strip() and domain:
        hit = hunter_enrich_domain(
            domain,
            api_key=settings.hunter_api_key.strip(),
            timeout_seconds=timeout,
        )
        if hit:
            results.append(hit)

    return results


def merge_external_hits(hits: list[ExternalEnrichmentHit]) -> ExternalEnrichmentHit | None:
    if not hits:
        return None

    best_phone: ExternalEnrichmentHit | None = None
    best_name: ExternalEnrichmentHit | None = None

    for hit in hits:
        if hit.owner_phone and (
            best_phone is None or hit.phone_confidence > best_phone.phone_confidence
        ):
            best_phone = hit
        if hit.owner_name and (
            best_name is None
            or executive_title_rank(hit.owner_title) > executive_title_rank(best_name.owner_title)
        ):
            best_name = hit

    if best_phone:
        merged = ExternalEnrichmentHit(
            provider=best_phone.provider,
            owner_name=best_phone.owner_name or (best_name.owner_name if best_name else None),
            owner_title=best_phone.owner_title or (best_name.owner_title if best_name else None),
            owner_phone=best_phone.owner_phone,
            owner_email=best_phone.owner_email or (best_name.owner_email if best_name else None),
            phone_source=best_phone.phone_source,
            phone_confidence=best_phone.phone_confidence,
            detail=best_phone.detail,
            evidence={"providers": [h.provider for h in hits]},
        )
        return merged

    return best_name
