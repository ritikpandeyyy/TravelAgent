from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "voyagerai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.export_tasks",
        "app.tasks.notification_tasks",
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
    # In DEBUG mode run tasks synchronously (no worker needed)
    task_always_eager=settings.DEBUG,
    task_eager_propagates=settings.DEBUG,
)
