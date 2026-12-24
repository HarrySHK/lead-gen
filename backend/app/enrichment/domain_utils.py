from __future__ import annotations

from urllib.parse import urlparse

from app.enrichment.website_crawler import normalize_website_url
from app.models.business_lead import BusinessLead

FREE_EMAIL_DOMAINS = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "yahoo.com",
        "hotmail.com",
        "outlook.com",
        "live.com",
        "icloud.com",
        "aol.com",
        "proton.me",
        "protonmail.com",
    }
)


def domain_from_email(email: str) -> str | None:
    if "@" not in email:
        return None
    domain = email.rsplit("@", maxsplit=1)[-1].strip().lower()
    if not domain or domain in FREE_EMAIL_DOMAINS:
        return None
    return domain


def lead_organization_domain(lead: BusinessLead) -> str | None:
    base = normalize_website_url(lead.website)
    if base:
        host = urlparse(base).netloc.lower().removeprefix("www.")
        return host or None

    for email in lead.emails or []:
        domain = domain_from_email(email)
        if domain:
            return domain
    return None
