# Architecture

## Stack

| Layer | Technology |
|-------|------------|
| API | Python 3.12, FastAPI, SQLAlchemy 2, Alembic |
| UI | React 18, Vite, plain JavaScript (JSX) |
| Data | PostgreSQL 16 |
| Queue cache | Redis 7 (workers in Phase 1+) |
| Maps scrape | gosom/google-maps-scraper sidecar (Phase 1+) |
| Runtime | Docker Compose |

## Services (Phase 5)

- **postgres** — primary datastore
- **redis** — Celery broker/backend
- **gmaps-scraper** — gosom/google-maps-scraper (`-data-folder`, port 8080 internal)
- **api** — FastAPI REST + SSE run events
- **worker** — Celery worker (scrape runs + per-lead enrichment tasks)
- **beat** — Celery Beat (stuck enrichment reconciler every 15 minutes)
- **frontend** — one-page React app (search, filters, enrichment columns, Excel export)

## Data model (initial)

- **search_profiles** — saved category + geo + filter definitions
- **scrape_runs** — one execution (manual or scheduled later)
- **business_leads** — canonical deduplicated businesses with enrichment fields

## API conventions

- Base path: `/api/v1`
- OpenAPI: `/api/docs`
- Health includes database connectivity check

## Enrichment pipeline (Phases 3–4)

After a scrape run ingests leads, each lead is set to `pending` and `enrich.lead` is queued. The worker crawls the business website (bounded page budget, polite delay), parses tel/mailto and owner-title heuristics, writes `enrichment_attempts`, and sets a terminal `enrichment_status` on `business_leads`. Beat re-queues leads stuck in `pending` / `in_progress` past a configurable threshold.

When `ENRICHMENT_EXTERNAL_FALLBACK_ENABLED` is on and at least one of `APOLLO_API_KEY` / `HUNTER_API_KEY` is set, leads that still lack a strong owner phone (confidence below 70 or Maps listing fallback only) trigger a second pass: Apollo mixed people search, then Hunter domain search when a corporate domain is known. Attempts are logged as `external:apollo` / `external:hunter`; successful phones use sources `external_apollo` / `external_hunter`.

## Scheduling (Phase 5)

`search_profiles` stores `schedule_*` fields and `next_run_at`. Beat runs `schedules.process_due` each minute, selects active profiles with `next_run_at <= now`, skips profiles that already have a `queued`/`running` scrape, enqueues `scrape.execute_run` with `trigger=scheduled`, then advances `last_scheduled_at` and recomputes `next_run_at` via `compute_next_run_at` (daily / weekly / interval-days).
