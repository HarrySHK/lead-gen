"""Optional third-party enrichment providers (Phase 4)."""

from app.enrichment.providers.pipeline import (
    external_fallback_configured,
    merge_external_hits,
    run_external_fallback,
)

__all__ = [
    "external_fallback_configured",
    "merge_external_hits",
    "run_external_fallback",
]
