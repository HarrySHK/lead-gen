from fastapi import APIRouter

from app.core.config import get_settings
from app.enrichment.providers.pipeline import external_fallback_configured
from app.services.enrichment_service import enrichment_provider_status

router = APIRouter()


@router.get("/meta")
def app_meta() -> dict:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "version": "0.6.0",
        "phase": "5",
        "features": {
            "scraping": True,
            "scheduling": True,
            "enrichment": True,
            "external_enrichment": external_fallback_configured(),
            "excel_export": True,
        },
    }


@router.get("/meta/enrichment-providers")
def enrichment_providers_meta() -> dict:
    return enrichment_provider_status()
