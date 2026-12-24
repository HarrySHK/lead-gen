import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db
from app.models.scrape_run import ScrapeRun
from app.schemas.run import ScrapeRunResponse

router = APIRouter()

_ACTIVE_RUN_STATUSES = ("queued", "running")


@router.get("/runs/active", response_model=ScrapeRunResponse)
def get_active_run(db: Session = Depends(get_db)) -> ScrapeRun:
    """Most recent scrape still queued or running (for UI restore after refresh)."""
    run = db.scalar(
        select(ScrapeRun)
        .where(ScrapeRun.status.in_(_ACTIVE_RUN_STATUSES))
        .order_by(ScrapeRun.started_at.desc().nulls_last(), ScrapeRun.created_at.desc())
        .limit(1)
    )
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active run")
    return run


@router.get("/runs/{run_id}", response_model=ScrapeRunResponse)
def get_run(run_id: uuid.UUID, db: Session = Depends(get_db)) -> ScrapeRun:
    run = db.get(ScrapeRun, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run


async def _run_event_stream(run_id: uuid.UUID):
    terminal = {"completed", "failed", "cancelled"}
    while True:
        db = SessionLocal()
        try:
            run = db.get(ScrapeRun, run_id)
            if run is None:
                payload = {"error": "Run not found"}
                yield f"data: {json.dumps(payload)}\n\n"
                break

            payload = ScrapeRunResponse.model_validate(run).model_dump(mode="json")
            yield f"data: {json.dumps(payload)}\n\n"

            if run.status in terminal:
                break
        finally:
            db.close()

        await asyncio.sleep(1.5)


@router.get("/runs/{run_id}/events")
async def stream_run_events(run_id: uuid.UUID) -> StreamingResponse:
    return StreamingResponse(
        _run_event_stream(run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
