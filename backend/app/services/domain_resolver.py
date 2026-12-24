from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.enrichment.providers.apollo_org import apollo_resolve_organization_domain
from app.enrichment.website_crawler import normalize_website_url
from app.services.maps_company_lookup import MapsCompanyHit, lookup_company_on_maps

logger = logging.getLogger(__name__)

_COMPANY_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|corp|corporation|co|company|plc|gmbh|lp)\.?\s*$",
    re.IGNORECASE,
)
_DOMAIN_IN_NAME = re.compile(r"([a-z0-9-]+\.(?:ai|io|co|com|net|org|app))\b", re.IGNORECASE)


@dataclass(frozen=True)
class DomainResolution:
    website: str | None
    domain: str | None
    source: str
    phone: str | None = None
    address: str | None = None
    maps_title: str | None = None
    source_url: str | None = None


def _domain_from_website(website: str | None) -> str | None:
    base = normalize_website_url(website)
    if not base:
        return None
    host = urlparse(base).netloc.lower().removeprefix("www.")
    return host or None


def _slugify_company(company: str) -> str:
    cleaned = _COMPANY_SUFFIXES.sub("", company.strip())
    return re.sub(r"[^a-z0-9]", "", cleaned.lower())


def _guess_domain_candidates(company: str) -> list[str]:
    candidates: list[str] = []
    match = _DOMAIN_IN_NAME.search(company)
    if match:
        candidates.append(match.group(1).lower())

    slug = _slugify_company(company)
    if len(slug) >= 3:
        for tld in ("com", "io", "co", "ai", "net"):
            candidates.append(f"{slug}.{tld}")

    seen: set[str] = set()
    unique: list[str] = []
    for item in candidates:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


def _verify_domain(domain: str, timeout: float) -> str | None:
    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}"
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                response = client.head(url)
                if response.status_code < 500:
                    return normalize_website_url(url)
        except httpx.HTTPError:
            continue
    return None


def resolve_company_presence(
    *,
    company: str,
    city: str | None,
    state: str | None,
    country: str | None,
    csv_website: str | None,
) -> DomainResolution:
    settings = get_settings()
    timeout = settings.enrichment_pattern_timeout_seconds

    if csv_website:
        website = normalize_website_url(csv_website) or csv_website.strip()
        domain = _domain_from_website(website)
        if domain:
            return DomainResolution(website=website, domain=domain, source="csv")

    apollo_key = settings.apollo_api_key.strip()
    if apollo_key:
        domain = apollo_resolve_organization_domain(
            api_key=apollo_key,
            organization_name=company,
            timeout_seconds=settings.enrichment_external_timeout_seconds,
        )
        if domain:
            website = _verify_domain(domain, timeout) or f"https://{domain}"
            return DomainResolution(website=website, domain=domain, source="apollo_org")

    for domain in _guess_domain_candidates(company):
        website = _verify_domain(domain, timeout)
        if website:
            return DomainResolution(
                website=website,
                domain=_domain_from_website(website),
                source="domain_guess",
            )

    maps_hit: MapsCompanyHit | None = None
    if settings.sales_nav_maps_lookup_enabled:
        try:
            maps_hit = lookup_company_on_maps(
                company=company,
                city=city,
                state=state,
                country=country,
            )
        except Exception:
            logger.exception("maps lookup error for %s", company)

    if maps_hit and maps_hit.website:
        website = normalize_website_url(maps_hit.website)
        domain = _domain_from_website(website)
        if domain:
            return DomainResolution(
                website=website,
                domain=domain,
                source="maps",
                phone=maps_hit.phone,
                address=maps_hit.address,
                maps_title=maps_hit.title,
                source_url=maps_hit.source_url,
            )

    if maps_hit:
        return DomainResolution(
            website=None,
            domain=None,
            source="maps_no_website",
            phone=maps_hit.phone,
            address=maps_hit.address,
            maps_title=maps_hit.title,
            source_url=maps_hit.source_url,
        )

    return DomainResolution(website=None, domain=None, source="unresolved")
