# Agent instructions

Read before changing this repo:

1. [docs/ENGINEERING_STANDARDS.md](docs/ENGINEERING_STANDARDS.md) — strict coding rules
2. [docs/DEPENDENCY_POLICY.md](docs/DEPENDENCY_POLICY.md) — no deprecated deps
3. `.cursor/rules/` — Cursor always-on rules

After code changes, ensure CI-equivalent checks pass: `.\scripts\check.ps1` (requires Python with `ruff` or Docker).

**Frontend:** JavaScript/JSX only — no TypeScript.

**Backend:** FastAPI lifespan, SQLAlchemy 2.0, psycopg 3.
