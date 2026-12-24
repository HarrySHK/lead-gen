import uuid

from sqlalchemy.orm import Session

from app.models.scrape_run import ScrapeRun
from app.models.search_profile import SearchProfile
def queue_profile_scrape(db: Session, profile_id: uuid.UUID, *, trigger: str) -> ScrapeRun:
    profile = db.get(SearchProfile, profile_id)
    if profile is None:
        raise ValueError("Profile not found")

    run = ScrapeRun(
        profile_id=profile.id,
        trigger=trigger,
        status="queued",
        stats={"phase": "queued", "trigger": trigger},
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    from app.worker.tasks import execute_scrape_run_task

    execute_scrape_run_task.delay(str(run.id))
    return run
