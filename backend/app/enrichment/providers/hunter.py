from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from app.enrichment.executive_titles import executive_title_rank
from app.enrichment.parsers import normalize_phone
from app.enrichment.providers.types import ExternalEnrichmentHit

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HunterFinderResult:
    email: str
    pattern: str
    score: float
    detail: str


@dataclass(frozen=True)
class HunterVerifyResult:
    email: str
    status: str
    score: float


def hunter_email_finder(
    *,
    domain: str,
    first_name: str,
    last_name: str,
    api_key: str,
    timeout_seconds: float,
) -> HunterFinderResult | None:
    params = {
        "domain": domain,
        "first_name": first_name,
        "last_name": last_name,
        "api_key": api_key,
    }
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.get(HUNTER_EMAIL_FINDER_URL, params=params)
    except httpx.HTTPError as exc:
        logger.info("hunter email-finder failed for %s: %s", domain, exc)
        return None

    if response.status_code >= 400:
        return None

    payload = response.json()
    data = payload.get("data") or {}
    email = (data.get("email") or "").strip()
    if not email:
        return None

    return HunterFinderResult(
        email=email,
        pattern=(data.get("pattern") or "hunter_finder").strip() or "hunter_finder",
        score=float(data.get("score") or 70.0),
        detail="hunter email-finder",
    )


def hunter_verify_email(
    email: str,
    *,
    api_key: str,
    timeout_seconds: float,
) -> HunterVerifyResult | None:
    params = {"email": email, "api_key": api_key}
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.get(HUNTER_EMAIL_VERIFIER_URL, params=params)
    except httpx.HTTPError as exc:
        logger.info("hunter verify failed for %s: %s", email, exc)
        return None

    if response.status_code >= 400:
        return None

    payload = response.json()
    data = payload.get("data") or {}
    status = str(data.get("status") or "").lower()
    if not status:
        return None

    return HunterVerifyResult(
        email=email,
        status=status,
        score=float(data.get("score") or 0.0),
    )

HUNTER_DOMAIN_SEARCH_URL = "https://api.hunter.io/v2/domain-search"
HUNTER_EMAIL_FINDER_URL = "https://api.hunter.io/v2/email-finder"
HUNTER_EMAIL_VERIFIER_URL = "https://api.hunter.io/v2/email-verifier"


def _executive_score(position: str | None, seniority: str | None) -> int:
    score = executive_title_rank(position)
    if seniority and seniority.lower() in {"executive", "senior"}:
        score += 2
    return score


def hunter_enrich_domain(
    domain: str,
    *,
    api_key: str,
    timeout_seconds: float,
) -> ExternalEnrichmentHit | None:
    params = {"domain": domain, "api_key": api_key, "limit": 15}
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.get(HUNTER_DOMAIN_SEARCH_URL, params=params)
    except httpx.HTTPError as exc:
        logger.info("hunter request failed for %s: %s", domain, exc)
        return ExternalEnrichmentHit(
            provider="hunter",
            detail=f"request failed: {exc}",
            evidence={"domain": domain},
        )

    if response.status_code == 401:
        return ExternalEnrichmentHit(
            provider="hunter",
            detail="invalid API key",
            evidence={"domain": domain, "status": response.status_code},
        )

    if response.status_code >= 400:
        return ExternalEnrichmentHit(
            provider="hunter",
            detail=f"HTTP {response.status_code}",
            evidence={"domain": domain, "status": response.status_code},
        )

    payload = response.json()
    emails = payload.get("data", {}).get("emails") or []
    if not emails:
        return ExternalEnrichmentHit(
            provider="hunter",
            detail="no emails returned",
            evidence={"domain": domain},
        )

    ranked = sorted(
        emails,
        key=lambda row: _executive_score(row.get("position"), row.get("seniority")),
        reverse=True,
    )
    best = ranked[0]
    first = (best.get("first_name") or "").strip()
    last = (best.get("last_name") or "").strip()
    owner_name = f"{first} {last}".strip() or None
    position = (best.get("position") or "").strip() or None
    raw_phone = best.get("phone_number") or ""
    phone = normalize_phone(str(raw_phone)) if raw_phone else None

    return ExternalEnrichmentHit(
        provider="hunter",
        owner_name=owner_name,
        owner_title=position,
        owner_phone=phone,
        owner_email=(best.get("value") or "").strip() or None,
        phone_source="external_hunter" if phone else None,
        phone_confidence=72.0 if phone else 0.0,
        detail="domain search hit",
        evidence={
            "domain": domain,
            "email": best.get("value"),
            "position": position,
            "confidence": best.get("confidence"),
        },
    )
