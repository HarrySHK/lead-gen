# Lead Generation Tool

Professional local-business lead platform: FastAPI backend, React (JavaScript) frontend, PostgreSQL, Redis, and Docker Compose. Google Maps scraping and enrichment are added in later phases.

## Quality gates (strict)

- **No deprecated APIs** — see [docs/ENGINEERING_STANDARDS.md](docs/ENGINEERING_STANDARDS.md) and [docs/DEPENDENCY_POLICY.md](docs/DEPENDENCY_POLICY.md)
- **JavaScript only** on the frontend (no TypeScript)
- Run all checks: `.\scripts\check.ps1`
- Cursor rules: `.cursor/rules/` (always-on project standards)

## Phase 5 (current)

- **Profile schedules** — daily, weekly, or every N days at a UTC time
- Celery Beat task `schedules.process_due` (every minute) queues runs with trigger `scheduled`
- API: `PUT /api/v1/profiles/{id}/schedule`, schedule block on profile responses
- UI: optional schedule on new scrape, saved profiles panel with next-run times

## Phase 4 (done)

- **External fallbacks** after website crawl when owner-phone confidence is below target
- **Apollo.io** people search (organization domain or name + geo)
- **Hunter.io** domain search for executive emails and phone when available
- Provider status API: `GET /api/v1/meta/enrichment-providers` (keys never exposed)
- UI panel for Apollo/Hunter configuration state; owner phone **source** labels in the table

## Phase 3 (done)

- Mandatory website enrichment, Celery Beat reconciler, enrichment filters and Excel columns

## Phase 2 (done)

- Geo catalog, lead filters, virtualized table, Excel export

## Phase 1 (done)

- gosom sidecar, Celery worker, profiles/runs/leads API, dedupe ingest

## Phase 0 (done)

- Monorepo, FastAPI, PostgreSQL, Alembic, Docker Compose foundation

## Sales Navigator CSV import

Upload a Sales Navigator export in the UI (**Sales Navigator import** panel). Required columns: **Full Name**, **Company**; optional **Title / Role**, **Location**, **LinkedIn Profile**, **Website/Domain**, **Segment**.

For each row the worker:

1. Resolves **company website** (CSV domain → Google Maps lookup → Apollo org domain → verified domain guess)
2. Runs the standard **enrichment pipeline** (website crawl, email patterns + Hunter verify, Apollo/Hunter people data)

Filter results with **Current import only**. API: `POST /api/v1/imports/sales-nav` (multipart CSV).

## Scraping & geo data

See **[docs/SCRAPING_GUIDE.md](docs/SCRAPING_GUIDE.md)** (scroll depth, spa/US example, full country/state/city catalog).

Build worldwide state/city data once:

```powershell
pip install httpx pycountry
python backend/scripts/build_geo_data.py
docker compose up --build api
```

## Quick start

1. Copy environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start services:

   ```powershell
   docker compose up --build
   ```

   On **Windows**, use the default compose file above (code is baked into the API/worker images). If you see a bind-mount error like `mkdir /run/desktop/mnt/host/c: file exists`, do **not** use host `./backend/app` mounts—rebuild after code changes: `docker compose up --build -d`. Optional live reload on Linux/macOS or WSL-only project paths: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`.

3. Open:

   - UI: http://localhost:3001
   - API docs: http://localhost:8000/api/docs
   - Health: http://localhost:8000/api/v1/health

   Host ports: Postgres `5433`, Redis `6380` (avoids clashes with local services).

## Local development (without Docker)

**Backend**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL="postgresql+psycopg://leadgen:leadgen_dev_change_me@localhost:5432/leadgen"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Frontend**

```powershell
cd frontend
npm install
npm run dev
```

Vite dev server: http://localhost:5173 (proxies `/api` to port 8000).

## Project layout

```text
backend/app/          FastAPI application
backend/alembic/      Database migrations
frontend/src/         React UI (JSX only)
docs/ARCHITECTURE.md  System overview
```

## License

Private / internal use — add your license as needed.
