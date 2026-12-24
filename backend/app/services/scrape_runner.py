from __future__ import annotations

import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Callable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.scrape_run_lead import ScrapeRunLead
from app.models.scrape_run import ScrapeRun
from app.models.search_profile import SearchProfile
from app.services.gosom_client import GmapsScraperClient, GmapsScraperError
from app.services.ingest import ingest_csv_for_run
from app.services.query_builder import build_gosom_job_body
from app.services.scrape_limits import resolve_scrape_job_limits, worker_poll_timeout_seconds

logger = logging.getLogger(__name__)

GOSOM_STATUS_OK = "ok"
GOSOM_STATUS_FAILED = "failed"
GOSOM_STATUS_WORKING = "working"
GOSOM_STATUS_PENDING = "pending"


def _set_run_status(
    db: Session,
    run: ScrapeRun,
    status: str,
    *,
    error: str | None = None,
    stats_patch: dict | None = None,
) -> None:
    run.status = status
    if error:
        run.error_message = error
    if stats_patch:
        merged = dict(run.stats or {})
        merged.update(stats_patch)
        run.stats = merged
    db.commit()


def _patch_run_stats(db: Session, run: ScrapeRun, patch: dict) -> None:
    run.stats = {**(run.stats or {}), **patch}
    db.commit()


def _ingest_and_update(
    db: Session,
    run: ScrapeRun,
    csv_text: str,
    *,
    phase: str,
    max_leads: int | None = None,
    on_progress: Callable[[dict], None] | None = None,
) -> dict[str, int]:
    def progress(stats: dict[str, int]) -> None:
        if on_progress:
            on_progress({**stats, "phase": phase})

    return ingest_csv_for_run(
        db,
        run,
        csv_text,
        max_leads=max_leads,
        on_progress=progress,
    )


def _try_stream_partial_csv(
    db: Session,
    run: ScrapeRun,
    client: GmapsScraperClient,
    job_id: str,
    *,
    max_leads: int | None = None,
) -> None:
    csv_text = client.try_download_csv(job_id)
    if not csv_text:
        return

    previous_rows = int((run.stats or {}).get("rows") or 0)
    if len(csv_text) <= int((run.stats or {}).get("csv_bytes") or 0):
        return

    stats = _ingest_and_update(
        db,
        run,
        csv_text,
        phase="streaming",
        max_leads=max_leads,
        on_progress=lambda patch: _patch_run_stats(db, run, patch),
    )
    if stats["rows"] >= previous_rows:
        _patch_run_stats(
            db,
            run,
            {
                **stats,
                "phase": "streaming",
                "csv_bytes": len(csv_text),
            },
        )


def _count_run_leads(db: Session, run_id: uuid.UUID) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(ScrapeRunLead)
            .where(ScrapeRunLead.run_id == run_id)
        )
        or 0
    )


def _finalize_completed_run(
    db: Session,
    run: ScrapeRun,
    *,
    partial: bool = False,
    notice: str | None = None,
) -> None:
    run.finished_at = datetime.now(tz=UTC)
    run.status = "completed"
    run.error_message = notice
    run.stats = {
        **(run.stats or {}),
        "phase": "completed",
        "partial": partial,
    }
    db.commit()

    from app.worker.tasks import enrich_run_leads_task

    enrich_run_leads_task.delay(str(run.id))


def _maybe_complete_when_target_reached(
    db: Session,
    run: ScrapeRun,
    max_leads: int | None,
) -> bool:
    if max_leads is None or max_leads < 1:
        return False
    if _count_run_leads(db, run.id) >= max_leads:
        _finalize_completed_run(
            db,
            run,
            partial=False,
            notice=None,
        )
        return True
    return False


def execute_scrape_run(db: Session, run_id: str) -> None:
    settings = get_settings()
    run = db.get(ScrapeRun, uuid.UUID(run_id))
    if run is None:
        logger.error("scrape run not found: %s", run_id)
        return

    if run.status not in {"queued"}:
        logger.warning("scrape run %s skipped; status=%s", run_id, run.status)
        return

    profile = db.get(SearchProfile, run.profile_id) if run.profile_id else None
    if profile is None:
        _set_run_status(db, run, "failed", error="Search profile not found")
        return

    run.started_at = datetime.now(tz=UTC)
    run.status = "running"
    run.stats = {**(run.stats or {}), "phase": "starting", "rows": 0, "created": 0}
    db.commit()

    client = GmapsScraperClient()
    max_leads, _depth, gosom_max_time = resolve_scrape_job_limits(profile)

    try:
        body = build_gosom_job_body(profile, job_name=f"run-{run.id}")
        job_id = client.create_job(body)
        run.gosom_job_id = job_id
        _patch_run_stats(
            db,
            run,
            {
                "gosom_job_id": job_id,
                "keywords": body.get("keywords", []),
                "max_leads": max_leads,
                "phase": "polling",
            },
        )
    except (GmapsScraperError, ValueError) as exc:
        run.finished_at = datetime.now(tz=UTC)
        _set_run_status(db, run, "failed", error=str(exc))
        return

    gosom_job_max = int(body.get("max_time", gosom_max_time))
    poll_deadline = time.monotonic() + worker_poll_timeout_seconds(gosom_job_max)
    poll = settings.gmaps_poll_interval_seconds

    while time.monotonic() < poll_deadline:
        time.sleep(poll)
        try:
            job = client.get_job(job_id)
        except GmapsScraperError as exc:
            run.finished_at = datetime.now(tz=UTC)
            _set_run_status(db, run, "failed", error=str(exc))
            return

        status = str(job.get("Status") or job.get("status") or "").lower()
        _patch_run_stats(
            db,
            run,
            {
                "gosom_status": status,
                "phase": "polling" if status != GOSOM_STATUS_OK else "maps_done",
            },
        )

        if status in {GOSOM_STATUS_WORKING, GOSOM_STATUS_PENDING}:
            try:
                _try_stream_partial_csv(db, run, client, job_id, max_leads=max_leads)
                if _maybe_complete_when_target_reached(db, run, max_leads):
                    return
            except Exception:
                logger.exception("partial ingest failed for run %s", run.id)

        if status == GOSOM_STATUS_OK:
            try:
                _patch_run_stats(db, run, {"phase": "ingesting", "gosom_status": status})
                csv_text = client.download_csv(job_id)
                ingest_stats = _ingest_and_update(
                    db,
                    run,
                    csv_text,
                    phase="ingesting",
                    max_leads=max_leads,
                    on_progress=lambda patch: _patch_run_stats(db, run, patch),
                )

                run.stats = {
                    **(run.stats or {}),
                    **ingest_stats,
                }
                _finalize_completed_run(db, run, partial=False, notice=None)
            except GmapsScraperError as exc:
                run.finished_at = datetime.now(tz=UTC)
                _set_run_status(db, run, "failed", error=str(exc))
            except Exception as exc:
                logger.exception("run %s failed during ingest", run.id)
                run.finished_at = datetime.now(tz=UTC)
                _set_run_status(db, run, "failed", error=str(exc))
            return

        if status == GOSOM_STATUS_FAILED:
            run.finished_at = datetime.now(tz=UTC)
            _set_run_status(
                db,
                run,
                "failed",
                error=str(job.get("error") or "Gosom job failed"),
                stats_patch={"gosom_status": status},
            )
            return

        if status not in {GOSOM_STATUS_PENDING, GOSOM_STATUS_WORKING, ""}:
            logger.info("run %s gosom status: %s", run.id, status)

    try:
        _try_stream_partial_csv(db, run, client, job_id, max_leads=max_leads)
    except Exception:
        logger.exception("final partial ingest failed for run %s", run.id)

    if _count_run_leads(db, run.id) > 0:
        _finalize_completed_run(
            db,
            run,
            partial=True,
            notice=(
                "Maps scrape timed out while the job was still running; "
                "partial results were saved and enrichment will continue."
            ),
        )
        return

    run.finished_at = datetime.now(tz=UTC)
    _set_run_status(db, run, "failed", error="Timed out waiting for gosom job")
