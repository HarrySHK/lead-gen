from fastapi import APIRouter

from app.api.v1 import categories, geo, health, imports, leads, meta, profiles, runs

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router, tags=["health"])
api_router.include_router(meta.router, tags=["meta"])
api_router.include_router(categories.router, tags=["catalog"])
api_router.include_router(geo.router, tags=["geo"])
api_router.include_router(profiles.router, tags=["profiles"])
api_router.include_router(runs.router, tags=["runs"])
api_router.include_router(leads.router, tags=["leads"])
api_router.include_router(imports.router, tags=["imports"])
