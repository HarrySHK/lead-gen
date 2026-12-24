$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

& "$Root\scripts\forbid-typescript.ps1"

function Invoke-RuffDocker {
    param([string]$Command)
    docker compose -f "$Root\docker-compose.yml" run --rm --no-deps `
        -v "${Root}/backend/app:/app/app" `
        -v "${Root}/backend/alembic:/app/alembic" `
        api sh -c "pip install ruff==0.9.10 -q && ruff $Command"
}

Write-Host "==> Ruff lint (backend)"
if (Get-Command ruff -ErrorAction SilentlyContinue) {
    ruff check "$Root/backend/app" "$Root/backend/alembic"
} else {
    Invoke-RuffDocker "check app alembic"
}

Write-Host "==> Ruff format check (backend)"
if (Get-Command ruff -ErrorAction SilentlyContinue) {
    ruff format --check "$Root/backend/app" "$Root/backend/alembic"
} else {
    Invoke-RuffDocker "format --check app alembic"
}

Write-Host "==> ESLint (frontend, zero warnings)"
Push-Location "$Root\frontend"
npm run lint
npm run build
Pop-Location

Write-Host "All strict checks passed."
