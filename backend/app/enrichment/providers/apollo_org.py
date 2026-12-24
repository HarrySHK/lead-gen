from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

APOLLO_ORG_SEARCH_URL = "https://api.apollo.io/api/v1/mixed_companies/search"


def apollo_resolve_organization_domain(
    *,
    api_key: str,
    organization_name: str,
    timeout_seconds: float,
) -> str | None:
    payload = {
        "q_organization_name": organization_name,
        "page": 1,
        "per_page": 1,
    }
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": api_key,
    }
    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.post(APOLLO_ORG_SEARCH_URL, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        logger.info("apollo org search failed for %s: %s", organization_name, exc)
        return None

    if response.status_code >= 400:
        return None

    body = response.json()
    organizations = body.get("organizations") or body.get("accounts") or []
    if not organizations:
        return None

    org = organizations[0]
    domain = (org.get("primary_domain") or org.get("domain") or "").strip().lower()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain or None
