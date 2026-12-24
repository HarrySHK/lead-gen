from __future__ import annotations

import json
import sqlite3
from functools import lru_cache
from pathlib import Path

import pycountry

_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "geo"
_STATES_PATH = _DATA_DIR / "states.json"
_SQLITE_PATH = _DATA_DIR / "places.sqlite"
_LEGACY_GEO_PATH = Path(__file__).resolve().parents[1] / "data" / "geo.json"


@lru_cache
def _states_from_pycountry(country_code: str) -> list[dict[str, str]]:
    code = country_code.strip().upper()
    states: list[dict[str, str]] = []
    try:
        subdivisions = pycountry.subdivisions.get(countries=code)
    except (KeyError, AttributeError):
        subdivisions = None
    if not subdivisions:
        return states
    for entry in subdivisions:
        if not entry.code or "-" not in entry.code:
            continue
        state_code = entry.code.split("-", 1)[1].strip().upper()
        name = (entry.name or "").strip()
        if state_code and name:
            states.append({"code": state_code, "name": name})
    states.sort(key=lambda item: item["name"].casefold())
    return states


def _load_states_by_country() -> dict[str, list[dict[str, str]]]:
    if not _STATES_PATH.exists():
        return {}
    raw = json.loads(_STATES_PATH.read_text(encoding="utf-8"))
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in raw:
        country_code = (row.get("country_code") or "").strip().upper()
        state_code = (row.get("state_code") or row.get("iso2") or "").strip().upper()
        name = (row.get("name") or "").strip()
        if not country_code or not state_code or not name:
            continue
        grouped.setdefault(country_code, []).append({"code": state_code, "name": name})
    for states in grouped.values():
        states.sort(key=lambda item: item["name"].casefold())
    return grouped


def _legacy_states_by_country() -> dict[str, list[dict[str, str]]]:
    if not _LEGACY_GEO_PATH.exists():
        return {}
    catalog = json.loads(_LEGACY_GEO_PATH.read_text(encoding="utf-8"))
    grouped: dict[str, list[dict[str, str]]] = {}
    for country in catalog.get("countries", []):
        code = country.get("code", "").upper()
        grouped[code] = [
            {"code": state["code"], "name": state["name"]}
            for state in country.get("states", [])
        ]
    return grouped


def list_countries() -> list[dict[str, str]]:
    countries: list[dict[str, str]] = []
    for entry in pycountry.countries:
        countries.append({"code": entry.alpha_2, "name": entry.name})
    countries.sort(key=lambda item: item["name"].casefold())
    return countries


def list_states(country_code: str) -> list[dict[str, str]]:
    code = country_code.strip().upper()
    states = list(_load_states_by_country().get(code, []))
    if states:
        return states
    states = _states_from_pycountry(code)
    if states:
        return states
    return list(_legacy_states_by_country().get(code, []))


def search_cities(
    country_code: str,
    state_code: str,
    *,
    query: str | None = None,
    limit: int = 50,
) -> list[str]:
    country = country_code.strip().upper()
    state = state_code.strip().upper()
    safe_limit = max(1, min(limit, 200))

    if _SQLITE_PATH.exists():
        conn = sqlite3.connect(_SQLITE_PATH)
        try:
            if query and query.strip():
                pattern = f"%{query.strip()}%"
                rows = conn.execute(
                    """
                    SELECT DISTINCT name FROM cities
                    WHERE country_code = ? AND state_code = ?
                      AND name LIKE ? COLLATE NOCASE
                    ORDER BY name COLLATE NOCASE
                    LIMIT ?
                    """,
                    (country, state, pattern, safe_limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT DISTINCT name FROM cities
                    WHERE country_code = ? AND state_code = ?
                    ORDER BY name COLLATE NOCASE
                    LIMIT ?
                    """,
                    (country, state, safe_limit),
                ).fetchall()
            return [row[0] for row in rows]
        finally:
            conn.close()

    return _legacy_list_cities(country, state)


def list_cities(country_code: str, state_code: str) -> list[str]:
    return search_cities(country_code, state_code, limit=100)


def resolve_country_name(country_code: str) -> str | None:
    code = country_code.strip().upper()
    match = pycountry.countries.get(alpha_2=code)
    return match.name if match else None


def resolve_state_name(country_code: str, state_code: str) -> str | None:
    code = state_code.strip().upper()
    for state in list_states(country_code):
        if state["code"].upper() == code:
            return state["name"]
    return None


def geo_data_ready() -> dict[str, bool | str]:
    states_ready = _STATES_PATH.exists()
    cities_ready = _SQLITE_PATH.exists()
    message = ""
    if not cities_ready:
        message = (
            "City search uses a local index. Run: "
            "docker compose run --rm --no-deps api python scripts/build_geo_data.py --cities-only"
        )
    return {
        "states_catalog": states_ready,
        "cities_index": cities_ready,
        "countries_source": "pycountry",
        "states_source": "dr5hn" if states_ready else "pycountry_or_legacy",
        "cities_source": "dr5hn_sqlite" if cities_ready else "legacy_demo",
        "message": message,
    }


def _legacy_list_cities(country_code: str, state_code: str) -> list[str]:
    if not _LEGACY_GEO_PATH.exists():
        return []
    catalog = json.loads(_LEGACY_GEO_PATH.read_text(encoding="utf-8"))
    for country in catalog.get("countries", []):
        if country.get("code", "").upper() != country_code:
            continue
        for state in country.get("states", []):
            if state.get("code", "").upper() == state_code:
                return list(state.get("cities", []))
    return []
