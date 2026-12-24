# Scraping guide

## How many leads to scrape

On **New search**, choose a **target lead count** (presets up to **1000**, default **50**). Pick **country only**, **country + state**, or **city** search area. Use **Select all** for every category, or **one job per category** for isolated runs. Ingest stops at your cap and **dedupes** by Google `place_id` and business fingerprint. Enrichment runs afterward on the worker.

The backend maps your target to gosom scroll depth and a time budget, and **caps ingest** so a run does not attach more than the chosen number of businesses. Actual results still depend on what Google Maps returns for your city and categories.

## Example: spas in the United States

1. Open **http://localhost:3001** (or Vite dev on :5173).
2. Under **Categories**, select **Spa** (or any spa-related category your catalog exposes).
3. **Country:** United States (`US`).
4. **State / region:** e.g. Texas (`TX`).
5. **City:** type `Austin` (or pick from suggestions once geo data is built).
6. Optional: enable **Extract emails** (slower).
7. Set **How many leads to scrape** (start with **50** for a test).
8. Click **Start scrape**.

The backend builds a Google Maps query like:

```text
spa in Austin, Texas, United States
```

(Exact category label comes from your category chip → `query_suffix` / label.)

9. Watch **Run status** until `completed`.
10. Leads appear in the table; enrichment runs automatically on the worker.
11. Filter or **Export Excel** as needed.

## Founder / owner names (after Maps scrape)

Google Maps gives **business** listings only. When a scrape finishes, the **Celery worker** enriches each lead:

1. **Website crawl** — About, Team, Leadership, and Contact pages; parses founder/owner/CEO patterns and JSON-LD.
2. **Apollo** (optional `APOLLO_API_KEY`) — people search at the company domain; **founders are prioritized** over generic executives.
3. **Hunter** (optional `HUNTER_API_KEY`) — domain contacts; executive titles ranked the same way.
4. **Pattern email** — if a name is known, tries verified `first@`, `first.last@`, etc.

Names appear under the business in the **Business / Owner** column (with title when known). Use the **Founder / owner name** filter to see leads where enrichment found a person. Sales Navigator CSV imports already include the contact **Full Name** from your export.

## Scheduled reruns

On **New scrape**, enable **Schedule automatic reruns**, or use **Saved profiles & schedules** → **Schedule** on an existing profile (daily / weekly / every N days, **UTC**).

## Geo dropdowns (countries, states, cities)

The UI uses:

- **[pycountry](https://pypi.org/project/pycountry/)** — all ISO countries in the country dropdown.
- **[dr5hn/countries-states-cities-database](https://github.com/dr5hn/countries-states-cities-database)** — states worldwide and cities in a local SQLite index (too many cities for a plain `<select>`).

### One-time geo data setup

From the repo root (requires network):

```powershell
pip install httpx
python backend/scripts/build_geo_data.py
```

Then rebuild or restart the API:

```powershell
docker compose up --build api
```

Check:

```text
GET http://localhost:8000/api/v1/geo/status
```

You want `"states_catalog": true` and `"cities_index": true`.

Until the script runs, the API falls back to the small demo `geo.json` (only a handful of countries/cities). You can still **type any city name** manually — Maps search uses the text you enter.

### City field behavior

Cities use a **searchable text field** with suggestions (datalist), not a giant dropdown — a full worldwide city list is impractical in HTML selects. Typing at least two characters filters suggestions from the SQLite index.
