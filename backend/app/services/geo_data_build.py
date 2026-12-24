"""Download dr5hn countries-states-cities data into app/data/geo."""

from __future__ import annotations

import gzip
import json
import sqlite3
from io import BytesIO
from pathlib import Path

import httpx

_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "geo"
STATES_PATH = _DATA_DIR / "states.json"
SQLITE_PATH = _DATA_DIR / "places.sqlite"

STATES_URL = (
    "https://raw.githubusercontent.com/dr5hn/countries-states-cities-database/"
    "master/json/states.json"
)
CITIES_JSON_GZ_URL = (
    "https://github.com/dr5hn/countries-states-cities-database/releases/latest/download/json-cities.json.gz"
)


def geo_paths() -> tuple[Path, Path]:
    return STATES_PATH, SQLITE_PATH


def download_states_catalog(client: httpx.Client | None = None) -> bool:
    if STATES_PATH.exists():
        return False
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    owns_client = client is None
    http = client or httpx.Client()
    try:
        response = http.get(STATES_URL, timeout=120.0)
        response.raise_for_status()
        STATES_PATH.write_bytes(response.content)
    finally:
        if owns_client:
            http.close()
    return True


def _import_cities_rows(conn: sqlite3.Connection, cities: list[dict]) -> None:
    batch: list[tuple[str, str, str]] = []
    for row in cities:
        country_code = (row.get("country_code") or "").strip().upper()
        state_code = (row.get("state_code") or row.get("iso2") or "").strip().upper()
        name = (row.get("name") or "").strip()
        if not country_code or not state_code or not name:
            continue
        batch.append((country_code, state_code, name))
        if len(batch) >= 5000:
            conn.executemany("INSERT INTO cities VALUES (?, ?, ?)", batch)
            batch.clear()
    if batch:
        conn.executemany("INSERT INTO cities VALUES (?, ?, ?)", batch)


def build_cities_sqlite(client: httpx.Client | None = None) -> bool:
    if SQLITE_PATH.exists():
        return False
    owns_client = client is None
    http = client or httpx.Client()
    try:
        response = http.get(CITIES_JSON_GZ_URL, timeout=600.0, follow_redirects=True)
        response.raise_for_status()
        payload = response.content
    finally:
        if owns_client:
            http.close()

    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(SQLITE_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE cities (
                country_code TEXT NOT NULL,
                state_code TEXT NOT NULL,
                name TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX idx_cities_lookup ON cities (country_code, state_code, name COLLATE NOCASE)"
        )

        with gzip.open(BytesIO(payload), "rt", encoding="utf-8") as handle:
            cities = json.load(handle)

        _import_cities_rows(conn, cities)
        conn.commit()
    finally:
        conn.close()
    return True
