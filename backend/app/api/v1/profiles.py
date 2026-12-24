import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.search_profile import SearchProfile
from app.scheduling.schedule_service import apply_schedule, schedule_from_profile
from app.schemas.profile import SearchProfileCreate, SearchProfileResponse, profile_to_response
from app.schemas.run import ScrapeRunCreateResponse, ScrapeRunResponse
from app.schemas.schedule import ProfileSchedulePayload, ProfileScheduleUpdate
from app.services.profile_run import queue_profile_scrape

router = APIRouter()


@router.get("/profiles", response_model=list[SearchProfileResponse])
def list_profiles(db: Session = Depends(get_db)) -> list[SearchProfileResponse]:
    profiles = list(db.scalars(select(SearchProfile).order_by(SearchProfile.created_at.desc())))
    return [profile_to_response(profile) for profile in profiles]


@router.post(
    "/profiles",
    response_model=SearchProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_profile(
    payload: SearchProfileCreate,
    db: Session = Depends(get_db),
) -> SearchProfileResponse:
    profile = SearchProfile(
        name=payload.name,
        categories=payload.categories,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        filters=payload.filters.model_dump(),
        notes=payload.notes,
    )
    db.add(profile)
    db.flush()

    if payload.schedule:
        apply_schedule(profile, payload.schedule.to_payload())

    db.commit()
    db.refresh(profile)
    return profile_to_response(profile)


@router.get("/profiles/{profile_id}", response_model=SearchProfileResponse)
def get_profile(profile_id: uuid.UUID, db: Session = Depends(get_db)) -> SearchProfileResponse:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile_to_response(profile)


@router.get("/profiles/{profile_id}/schedule", response_model=ProfileSchedulePayload)
def get_profile_schedule(
    profile_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ProfileSchedulePayload:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return schedule_from_profile(profile)


@router.put("/profiles/{profile_id}/schedule", response_model=ProfileSchedulePayload)
def update_profile_schedule(
    profile_id: uuid.UUID,
    payload: ProfileScheduleUpdate,
    db: Session = Depends(get_db),
) -> ProfileSchedulePayload:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    apply_schedule(profile, payload.to_payload())
    db.commit()
    db.refresh(profile)
    return schedule_from_profile(profile)


@router.delete("/profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(profile_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    db.delete(profile)
    db.commit()


@router.post(
    "/profiles/{profile_id}/run",
    response_model=ScrapeRunCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def start_profile_run(
    profile_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ScrapeRunCreateResponse:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")

    run = queue_profile_scrape(db, profile.id, trigger="manual")

    return ScrapeRunCreateResponse(
        run=ScrapeRunResponse.model_validate(run),
        message="Scrape run queued",
    )
