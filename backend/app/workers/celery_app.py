"""Celery application configuration."""

import logging
from celery import Celery
from celery.schedules import crontab
import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration

from app.config import settings

logger = logging.getLogger(__name__)

# Initialize Sentry for Celery
if getattr(settings, "SENTRY_DSN", None):
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENVIRONMENT,
        integrations=[CeleryIntegration()],
    )

celery_app = Celery(
    "klar",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.workers.tasks.ingestion",
        "app.workers.tasks.analysis",
        "app.workers.tasks.interviews",
        "app.workers.tasks.compliance",
        "app.workers.tasks.notifications",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery_app.conf.beat_schedule = {
    "sync-all-integrations": {
        "task": "app.workers.tasks.ingestion.sync_all_integrations",
        "schedule": crontab(minute="*/30"),
    },
    "cleanup_pseudonyms_daily": {
        "task": "compliance.cleanup_orphaned_pseudonyms",
        "schedule": crontab(hour=3, minute=0),
    },
    "send_daily_digests": {
        "task": "notifications.send_daily_digests",
        "schedule": crontab(hour=8, minute=0),  # 8 AM daily
    },
}
