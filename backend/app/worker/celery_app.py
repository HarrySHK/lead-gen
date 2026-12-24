from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "lead_generation_tool",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "schedules-process-due": {
            "task": "schedules.process_due",
            "schedule": crontab(minute="*"),
        },
        "enrichment-reconcile-stuck": {
            "task": "enrich.reconcile_stuck",
            "schedule": crontab(minute="*/15"),
        },
    },
)
