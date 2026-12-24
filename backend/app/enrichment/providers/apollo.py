from __future__ import annotations

import logging

import httpx

from app.enrichment.executive_titles import executive_title_rank
from app.enrichment.parsers import normalize_phone
from app.enrichment.providers.types import ExternalEnrichmentHit

logger = logging.getLogger(__name__)

APOLLO_PEOPLE_SEARCH_URL = "https://api.apollo.io/api/v1/mixed_people/search"

EXECUTIVE_TITLES = [
    "owner",
    "ceo",
    "founder",
    "president",
    "managing director",
    "principal",
    "proprietor",
]


def _pick_phone(person: dict) -> str | None:
    numbers = person.get("phone_numbers") or []
    for entry in numbers:
        raw = entry.get("sanitized_number") or entry.get("raw_number") or ""
        phone = normalize_phone(str(raw))
        if phone:
            return phone
    return None


def apollo_enrich_lead(
    *,
    api_key: str,
    timeout_seconds: float,
    domain: str | None,
    organization_name: str,
    city: str | None,
    state: str | None,
) -> ExternalEnrichmentHit | None:
    payload: dict = {
        "person_titles": EXECUTIVE_TITLES,
        "page": 1,
        "per_page": 5,
    }
    if domain:
        payload["q_organization_domains"] = domain
    else:
        payload["q_organization_name"] = organization_name

    location_parts = [part for part in (city, state) if part]
    if location_parts:
        payload["person_locations"] = [", ".join(location_parts)]

    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": api_key,
    }

    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.post(APOLLO_PEOPLE_SEARCH_URL, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        logger.info("apollo request failed for %s: %s", organization_name, exc)
        return ExternalEnrichmentHit(
            provider="apollo",
            detail=f"request failed: {exc}",
            evidence={"organization": organization_name, "domain": domain},
        )

    if response.status_code == 401:
        return ExternalEnrichmentHit(
            provider="apollo",
            detail="invalid API key",
            evidence={"status": response.status_code},
        )

    if response.status_code >= 400:
        return ExternalEnrichmentHit(
            provider="apollo",
            detail=f"HTTP {response.status_code}",
            evidence={"status": response.status_code, "organization": organization_name},
        )

    body = response.json()
    people = body.get("people") or []
    if not people:
        return ExternalEnrichmentHit(
            provider="apollo",
            detail="no people returned",
            evidence={"organization": organization_name, "domain": domain},
        )

    def _person_rank(row: dict) -> int:
        title = (row.get("title") or "").strip()
        rank = executive_title_rank(title)
        return rank if rank else 1

    person = max(people, key=_person_rank)
    first = (person.get("first_name") or "").strip()
    last = (person.get("last_name") or "").strip()
    owner_name = f"{first} {last}".strip() or None
    title = (person.get("title") or "").strip() or None
    phone = _pick_phone(person)
    email = (person.get("email") or "").strip() or None

    return ExternalEnrichmentHit(
        provider="apollo",
        owner_name=owner_name,
        owner_title=title,
        owner_phone=phone,
        owner_email=email,
        phone_source="external_apollo" if phone else None,
        phone_confidence=76.0 if phone else 0.0,
        detail="people search hit (founder/owner prioritized)",
        evidence={
            "organization": organization_name,
            "domain": domain,
            "apollo_id": person.get("id"),
            "title": title,
            "candidates": len(people),
        },
    )
