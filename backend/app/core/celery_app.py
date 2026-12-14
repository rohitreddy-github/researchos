from celery import Celery
from celery.signals import setup_logging

from app.core.config import settings
from app.core.logging import configure_logging

celery_app = Celery("worker", broker=settings.REDIS_URL, include=["app.worker.tasks"])

celery_app.conf.update(
    task_ignore_result=True,
    # Re-deliver a task if the worker dies half way through it.
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=30 * 60,
    task_time_limit=32 * 60,
    broker_connection_retry_on_startup=True,
    # Fail fast in the API when the broker is down instead of hanging the request.
    broker_transport_options={"socket_connect_timeout": 5, "visibility_timeout": 7200},
    timezone="UTC",
)


@setup_logging.connect
def _configure_worker_logging(**_: object) -> None:
    configure_logging(settings.LOG_LEVEL)
