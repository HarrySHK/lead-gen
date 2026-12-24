from fastapi import APIRouter, HTTPException, Query, status

from app.services import geo_catalog

router = APIRouter()


@router.get("/geo/countries")
def get_countries() -> list[dict[str, str]]:
    return geo_catalog.list_countries()


@router.get("/geo/states")
def get_states(country: str = Query(min_length=2, max_length=2)) -> list[dict[str, str]]:
    states = geo_catalog.list_states(country)
    if not states:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Country not found or has no states",
        )
    return states


@router.get("/geo/cities")
def get_cities(
    country: str = Query(min_length=2, max_length=2),
    state: str = Query(min_length=1, max_length=12),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[str]:
    states = geo_catalog.list_states(country)
    state_codes = {item["code"].upper() for item in states}
    if state.upper() not in state_codes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="State not found for this country",
        )

    cities = geo_catalog.search_cities(country, state, query=q, limit=limit)
    return cities


@router.get("/geo/status")
def geo_status() -> dict:
    return geo_catalog.geo_data_ready()
