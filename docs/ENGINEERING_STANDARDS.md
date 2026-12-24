# Engineering standards (strict)

These rules apply to all phases of the Lead Generation Tool.

## Non-negotiables

1. **No deprecated APIs or libraries** — do not use packages flagged deprecated on PyPI/npm; do not use removed framework hooks (e.g. FastAPI `on_event`, SQLAlchemy 1.x patterns, `react-dom` legacy `render`).
2. **Frontend is JavaScript only** — `.js` / `.jsx` under `frontend/src`. No TypeScript (`.ts`, `.tsx`), no `as` casts, no `@ts-*` directives.
3. **Zero-warning lint** — `ruff check`, `ruff format --check`, and `npm run lint` must pass before merge.
4. **No duplicated logic** — shared HTTP in `frontend/src/api/client.js`; shared DB access in `backend/app/db/`; reuse services, do not copy-paste scrape/enrich flows.
5. **Pinned runtime versions** — Python 3.12+, Node 22+ (see `engines` / Docker base images).

## Backend (FastAPI)

- Use **`lifespan`** for startup/shutdown (not `@app.on_event`).
- SQLAlchemy **2.0 style**: `Mapped`, `mapped_column`, `DeclarativeBase`.
- PostgreSQL driver: **`psycopg` v3** (not `psycopg2`).
- Settings via **`pydantic-settings`**, not bare `os.environ` scattered in code.
- Catch **specific exceptions** in health checks and services; avoid bare `except Exception` unless re-raised or logged with context.

## Frontend (React)

- Functional components + hooks only.
- Single API client module; components call named functions (`fetchHealth`), not raw `fetch` duplicated everywhere.
- ESLint **9.39.x maintenance** (npm dist-tag `maintenance`) until `eslint-plugin-react` supports ESLint 10; then migrate to ESLint 10 in one PR. Never use arbitrary old 9.x builds. Flat config; `--max-warnings 0`.

## Dependencies

- Prefer **exact pins** in `requirements.txt` and `package-lock.json` (`save-exact=true` in `.npmrc`).
- Review Dependabot PRs weekly; replace deprecated majors before they block builds.

## Verification

```powershell
.\scripts\check.ps1
```

Or manually:

```powershell
pip install -r backend/requirements-dev.txt
ruff check backend/app backend/alembic
ruff format --check backend/app backend/alembic
cd frontend; npm ci; npm run lint; npm run build
```
