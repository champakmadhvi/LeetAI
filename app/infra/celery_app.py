"""Redis-backed Celery worker configuration."""
import os
from celery import Celery
celery_app=Celery("leetai",broker=os.getenv("CELERY_BROKER_URL","redis://localhost:6379/0"),backend=os.getenv("CELERY_RESULT_BACKEND","redis://localhost:6379/1"))
celery_app.conf.update(task_track_started=True,task_acks_late=True,worker_prefetch_multiplier=1,task_time_limit=1800,task_soft_time_limit=1650,broker_connection_retry_on_startup=True,task_serializer="json",result_serializer="json",accept_content=["json"])
