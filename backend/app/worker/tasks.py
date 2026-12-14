from uuid import UUID

from celery import Task
from celery.exceptions import SoftTimeLimitExceeded

from app.core.celery_app import celery_app
from app.core.logging import get_logger, request_id_var
from app.db.session import session_scope

logger = get_logger(__name__)


@celery_app.task(bind=True, max_retries=3)
def process_paper_task(self: Task, paper_id: str, job_id: str) -> None:
    from app.services import document_processor as processor

    request_id_var.set(self.request.id)
    paper_uuid, job_uuid = UUID(paper_id), UUID(job_id)
    try:
        processor.process_paper(paper_uuid, job_uuid)
    except SoftTimeLimitExceeded:
        with session_scope() as db:
            processor.mark_failed(
                db,
                paper_uuid,
                job_uuid,
                "Processing took too long. The document may be too large.",
            )
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"[:2000]
        logger.exception("Paper processing raised", extra={"paper_id": paper_id})
        with session_scope() as db:
            if self.request.retries >= self.max_retries:
                processor.mark_failed(
                    db,
                    paper_uuid,
                    job_uuid,
                    "Processing failed after several attempts. Please try again later.",
                    detail,
                )
                return
            processor.mark_waiting_for_retry(db, paper_uuid, job_uuid, detail)
        raise self.retry(exc=exc, countdown=15 * 2**self.request.retries) from exc


@celery_app.task(bind=True)
def generate_review_task(self: Task, review_id: str) -> None:
    from app.services import review_service

    request_id_var.set(self.request.id)
    review_service.generate(UUID(review_id))


@celery_app.task(bind=True)
def analyze_gaps_task(self: Task, report_id: str) -> None:
    from app.services import gap_service

    request_id_var.set(self.request.id)
    gap_service.run(UUID(report_id))
