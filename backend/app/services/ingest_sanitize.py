from __future__ import annotations

import re

from app.enrichment.parsers import normalize_phone
from app.enrichment.website_crawler import normalize_website_url


def _clean_text(value: str | None, *, max_len: int = 2000) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", value.strip())
    if not text:
        return None
    if len(text) > max_len:
        return text[: max_len - 1].rstrip() + "…"
    return text


def sanitize_ingest_row(row: dict[str, str]) -> dict[str, str]:
    """Normalize scraped CSV fields before persisting (lowercase keys from ingest)."""
    cleaned = dict(row)
    for key in ("title", "name", "category", "address", "complete_address", "city", "state", "country"):
        if key in cleaned and cleaned[key]:
            cleaned[key] = _clean_text(cleaned[key], max_len=500) or ""

    title = cleaned.get("title") or cleaned.get("name") or ""
    if title:
        cleaned["title"] = _clean_text(title, max_len=255) or title
        if not cleaned.get("name"):
            cleaned["name"] = cleaned["title"]

    website = cleaned.get("website") or ""
    if website:
        normalized = normalize_website_url(website) or _clean_text(website, max_len=500)
        if normalized:
            cleaned["website"] = normalized

    phone = cleaned.get("phone") or ""
    if phone:
        normalized_phone = normalize_phone(phone)
        if normalized_phone:
            cleaned["phone"] = normalized_phone

    return cleaned
