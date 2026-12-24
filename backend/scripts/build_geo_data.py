"""Download dr5hn geo JSON and build a local SQLite city index.

Run from repo root:
  python backend/scripts/build_geo_data.py

Or inside the api container:
  python scripts/build_geo_data.py
  python scripts/build_geo_data.py --states-only
  python scripts/build_geo_data.py --cities-only
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx

from app.services.geo_data_build import build_cities_sqlite, download_states_catalog


def main() -> int:
    parser = argparse.ArgumentParser(description="Build local geo catalogs for the API")
    parser.add_argument(
        "--states-only",
        action="store_true",
        help="Download states.json only (fast)",
    )
    parser.add_argument(
        "--cities-only",
        action="store_true",
        help="Download cities.zip and build places.sqlite only",
    )
    args = parser.parse_args()

    run_states = not args.cities_only
    run_cities = not args.states_only

    with httpx.Client() as client:
        if run_states:
            if download_states_catalog(client):
                print("Downloaded states.json")
            else:
                print("states.json already present")
        if run_cities:
            if build_cities_sqlite(client):
                print("Built places.sqlite")
            else:
                print("places.sqlite already present")

    print("Geo data ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
