import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.lead_import_batch import LeadImportBatch
from app.scheduling.schedule_service import process_due_schedules
from app.enrichment import statuses as enrich_statuses
from app.models.business_lead import BusinessLead
from app.services.enrichment_service import enrich_lead, enqueue_leads_for_run, reconcile_stuck_leads
from app.services.sales_nav_import import dispatch_import_batch, process_import_row
from app.services.scrape_runner import execute_scrape_run
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="scrape.execute_run", bind=True, max_retries=0)
def execute_scrape_run_task(self, run_id: str) -> None:
    db = SessionLocal()
    try:
        execute_scrape_run(db, run_id)
    except Exception:
        logger.exception("scrape task failed for run %s", run_id)
        raise
    finally:
        db.close()


@celery_app.task(name="enrich.run_leads", bind=True, max_retries=0)
def enrich_run_leads_task(self, run_id: str) -> int:
    db = SessionLocal()
    try:
        lead_ids = enqueue_leads_for_run(db, uuid.UUID(run_id))
        for lead_id in lead_ids:
            lead_row = db.get(BusinessLead, uuid.UUID(lead_id))
            if lead_row:
                lead_row.enrichment_status = enrich_statuses.PENDING
        db.commit()
        for lead_id in lead_ids:
            enrich_lead_task.delay(lead_id, force=False)
        return len(lead_ids)
    finally:
        db.close()


@celery_app.task(name="enrich.lead", bind=True, max_retries=2, default_retry_delay=30)
def enrich_lead_task(self, lead_id: str, force: bool = False) -> str:
    db = SessionLocal()
    try:
        return enrich_lead(db, uuid.UUID(lead_id), force=force)
    except Exception as exc:
        logger.exception("enrichment failed for lead %s", lead_id)
        raise self.retry(exc=exc) from exc
    finally:
        db.close()


@celery_app.task(name="imports.process_sales_nav_row", bind=True, max_retries=0)
def process_import_row_task(self, lead_id: str, batch_id: str) -> None:
    db = SessionLocal()
    try:
        process_import_row(db, uuid.UUID(lead_id), uuid.UUID(batch_id))
    finally:
        db.close()


@celery_app.task(name="imports.process_sales_nav", bind=True, max_retries=0)
def process_sales_nav_import_task(self, batch_id: str) -> None:
    db = SessionLocal()
    try:
        bid = uuid.UUID(batch_id)
        queued = dispatch_import_batch(db, bid)
        if queued == 0:
            return
        lead_ids = db.scalars(
            select(BusinessLead.id)
            .where(BusinessLead.import_batch_id == bid)
            .order_by(BusinessLead.created_at.asc())
        ).all()
        for lead_id in lead_ids:
            process_import_row_task.delay(str(lead_id), batch_id)
    except Exception as exc:
        logger.exception("sales nav import failed for batch %s", batch_id)
        batch = db.get(LeadImportBatch, uuid.UUID(batch_id))
        if batch is not None:
            batch.status = "failed"
            batch.error_message = str(exc)[:500]
            batch.finished_at = datetime.now(tz=UTC)
            db.commit()
        raise
    finally:
        db.close()


@celery_app.task(name="schedules.process_due", bind=True, max_retries=0)
def schedules_process_due_task(self) -> int:
    db = SessionLocal()
    try:
        run_ids = process_due_schedules(db)
        return len(run_ids)
    finally:
        db.close()


@celery_app.task(name="enrich.reconcile_stuck", bind=True, max_retries=0)
def enrich_reconcile_stuck_task(self) -> int:
    db = SessionLocal()
    try:
        lead_ids = reconcile_stuck_leads(db)
        for lead_id in lead_ids:
            enrich_lead_task.delay(lead_id, force=False)
        return len(lead_ids)
    finally:
        db.close()
