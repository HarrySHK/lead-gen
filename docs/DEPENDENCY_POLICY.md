# Dependency policy

## Goals

- No **deprecated** or **unsupported** runtime/tooling versions in CI and Docker builds.
- **Exact pins** in `backend/requirements.txt` and `frontend/package.json` (`save-exact=true`).

## JavaScript

| Package | Policy |
|---------|--------|
| **eslint** | Pin **9.39.5** (npm `maintenance` dist-tag). ESLint 10 is `latest`, but `eslint-plugin-react` does not support ESLint 10 yet; npm may still print a “deprecated” notice on 9.x — that is expected until we migrate. Track [eslint-plugin-react](https://www.npmjs.com/package/eslint-plugin-react) for `eslint: ^10` peers, then upgrade ESLint + config in one PR. |
| **react / react-dom** | Pin minors; upgrade via Dependabot + CI. |
| **vite** | Pin; upgrade when `@vitejs/plugin-react` peers allow. |

Run `npm outdated` before releases; do not ignore `npm deprecated` warnings in install logs.

## Python

| Package | Policy |
|---------|--------|
| **FastAPI / Starlette** | Current stable pins; no `@app.on_event`. |
| **SQLAlchemy** | 2.0.x only. |
| **psycopg** | 3.x only (not psycopg2). |
| **ruff** | Pin in `requirements-dev.txt`; match pre-commit rev. |

## Docker base images

- `python:3.12-slim`, `node:22-alpine`, `postgres:16-alpine`, `redis:7-alpine`, `nginx:1.27-alpine`
- Dependabot `docker` ecosystem weekly scan.

## Verification

CI (`.github/workflows/ci.yml`) and `scripts/check.ps1` must pass before merge.
