from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SalesNavRow:
    full_name: str
    title: str | None
    company: str
    location: str | None
    segment: str | None
    linkedin_url: str | None
    website: str | None


_HEADER_ALIASES: dict[str, tuple[str, ...]] = {
    "full_name": ("full name", "name", "full_name", "contact name"),
    "title": ("title / role", "title", "role", "job title"),
    "company": ("company", "organization", "company name"),
    "location": ("location (usa)", "location", "geo", "city"),
    "segment": ("segment / fit", "segment", "fit", "tags"),
    "linkedin_url": ("linkedin profile", "linkedin", "linkedin url", "profile url"),
    "website": ("website", "domain", "company website", "url"),
}


def _normalize_header(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def _map_headers(fieldnames: list[str] | None) -> dict[str, str]:
    if not fieldnames:
        msg = "CSV has no header row"
        raise ValueError(msg)

    normalized = {_normalize_header(name): name for name in fieldnames if name}
    mapping: dict[str, str] = {}
    for canonical, aliases in _HEADER_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[canonical] = normalized[alias]
                break

    missing = [key for key in ("full_name", "company") if key not in mapping]
    if missing:
        msg = f"CSV missing required columns: {', '.join(missing)}"
        raise ValueError(msg)
    return mapping


def _cell(row: dict[str, str], mapping: dict[str, str], key: str) -> str:
    column = mapping.get(key)
    if not column:
        return ""
    return (row.get(column) or "").strip()


def parse_sales_nav_csv(content: bytes | str) -> list[SalesNavRow]:
    text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
    reader = csv.DictReader(io.StringIO(text))
    mapping = _map_headers(reader.fieldnames)

    rows: list[SalesNavRow] = []
    for raw in reader:
        company = _cell(raw, mapping, "company")
        full_name = _cell(raw, mapping, "full_name")
        if not company or not full_name:
            continue
        rows.append(
            SalesNavRow(
                full_name=full_name,
                title=_cell(raw, mapping, "title") or None,
                company=company,
                location=_cell(raw, mapping, "location") or None,
                segment=_cell(raw, mapping, "segment") or None,
                linkedin_url=_cell(raw, mapping, "linkedin_url") or None,
                website=_cell(raw, mapping, "website") or None,
            )
        )

    if not rows:
        msg = "No valid data rows found in CSV"
        raise ValueError(msg)
    return rows
