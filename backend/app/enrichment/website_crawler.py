from __future__ import annotations

import logging
import time
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings
from app.enrichment.parsers import ParsedContactSignals, extract_signals_from_html

logger = logging.getLogger(__name__)

COMMON_PATHS = (
    "",
    "/about",
    "/about-us",
    "/team",
    "/our-team",
    "/leadership",
    "/contact",
    "/contact-us",
)


def normalize_website_url(website: str | None) -> str | None:
    if not website or not website.strip():
        return None
    value = website.strip()
    if not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    parsed = urlparse(value)
    if not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def candidate_page_urls(base_url: str) -> list[str]:
    settings = get_settings()
    urls: list[str] = []
    for path in COMMON_PATHS:
        urls.append(urljoin(base_url + "/", path.lstrip("/")))
        if len(urls) >= settings.enrichment_max_pages_per_lead:
            break
    return urls


def fetch_page(client: httpx.Client, url: str) -> tuple[int, str | None]:
    try:
        response = client.get(url, follow_redirects=True)
        if response.status_code >= 400:
            return response.status_code, None
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            return response.status_code, None
        return response.status_code, response.text
    except httpx.HTTPError as exc:
        logger.info("fetch failed for %s: %s", url, exc)
        return 0, None


def crawl_website(website: str | None) -> list[tuple[str, int, ParsedContactSignals]]:
    settings = get_settings()
    base = normalize_website_url(website)
    if base is None:
        return []

    headers = {"User-Agent": settings.enrichment_user_agent, "Accept": "text/html"}
    timeout = settings.enrichment_request_timeout_seconds
    results: list[tuple[str, int, ParsedContactSignals]] = []

    with httpx.Client(headers=headers, timeout=timeout) as client:
        for url in candidate_page_urls(base):
            status, html = fetch_page(client, url)
            if html:
                signals = extract_signals_from_html(html, url)
                results.append((url, status, signals))
            else:
                results.append((url, status, ParsedContactSignals()))
            time.sleep(settings.enrichment_per_domain_delay_seconds)

    return results
