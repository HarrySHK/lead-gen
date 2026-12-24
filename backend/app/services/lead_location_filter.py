from __future__ import annotations

import pycountry
from sqlalchemy import ColumnElement, or_

from app.models.business_lead import BusinessLead
from app.services.geo_catalog import list_states


def country_code_from_filter(value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    needle = value.strip()
    upper = needle.upper()
    if upper in {"US", "USA", "U.S.", "U.S.A."} or needle.casefold() == "united states":
        return "US"

    for entry in pycountry.countries:
        if upper == entry.alpha_2 or upper == getattr(entry, "alpha_3", ""):
            return entry.alpha_2
        if needle.casefold() == entry.name.casefold():
            return entry.alpha_2
    return None


def country_filter_terms(value: str) -> list[str]:
    raw = value.strip()
    if not raw:
        return []

    terms: set[str] = {raw}
    lower = raw.casefold()
    if lower in {"united states", "us", "usa", "u.s.", "u.s.a."}:
        terms.update({"United States", "US", "USA"})

    for entry in pycountry.countries:
        if lower == entry.name.casefold() or raw.upper() == entry.alpha_2:
            terms.add(entry.name)
            terms.add(entry.alpha_2)
            if getattr(entry, "alpha_3", None):
                terms.add(entry.alpha_3)
            break

    return sorted(terms, key=str.casefold)


def state_filter_terms(value: str, country: str | None = None) -> list[str]:
    raw = value.strip()
    if not raw:
        return []

    terms: set[str] = {raw}
    country_codes: list[str] = []
    resolved = country_code_from_filter(country)
    if resolved:
        country_codes.append(resolved)
    if "US" not in country_codes:
        country_codes.append("US")

    needle = raw.casefold()
    for code in country_codes:
        for state in list_states(code):
            name = state["name"]
            abbr = state["code"]
            if needle in (name.casefold(), abbr.casefold()):
                terms.add(name)
                terms.add(abbr)
                break

    return sorted(terms, key=str.casefold)


def city_filter_terms(value: str) -> list[str]:
    raw = value.strip()
    return [raw] if raw else []


def _column_or_address_ilike(column, pattern: str) -> ColumnElement[bool]:
    return or_(
        column.ilike(pattern),
        BusinessLead.address.ilike(pattern),
    )


def location_predicate(column, terms: list[str]) -> ColumnElement[bool] | None:
    clauses: list[ColumnElement[bool]] = []
    for term in terms:
        if not term:
            continue
        pattern = f"%{term.strip()}%"
        clauses.append(_column_or_address_ilike(column, pattern))
    if not clauses:
        return None
    return or_(*clauses)
