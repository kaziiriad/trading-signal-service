"""Celery application configuration."""
import logging
from os import getenv

from celery import Celery

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery(
    "trading_signal_service",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["worker.tasks"],
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=settings.celery_task_track_started,
    task_time_limit=settings.celery_task_time_limit,
    task_soft_time_limit=settings.celery_task_time_limit - 10,  # Soft limit 10s before hard limit
    worker_prefetch_multiplier=4,  # Each worker prefetches 4 tasks
    worker_max_tasks_per_child=1000,  # Recycle worker after 1000 tasks
    task_acks_late=True,  # Ack after task completes (not after starts)
    task_reject_on_worker_lost=True,  # Requeue task if worker crashes
)

logger.info(f"[CELERY] App configured: broker={settings.celery_broker_url}")