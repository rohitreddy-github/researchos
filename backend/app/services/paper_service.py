import hashlib
import re
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import PurePath
from typing import BinaryIO
from uuid import UUID

from kombu.exceptions import OperationalError
from sqlalchemy import func, select
from sqlalchemy import update as sql_update
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.pdf import normalize_doi
from app.ai.text import collapse
from app.core.cache import invalidate_user
from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.core.metrics import UPLOAD_BYTES, UPLOADS
from app.core.storage import get_storage
from app.core.vector_db import get_vector_store
from app.models.paper import FAILED, IN_PROGRESS, QUEUED, Paper, PaperTag, ProcessingJob
from app.repositories import paper_repo
from app.services import citation_links
from app.services.document_processor import latest_job, mark_failed

logger = get_logger(__name__)

MAX_TAGS = 20
# A job that has not finished after this long was lost (its worker or broker died).
_STALE_AFTER = timedelta(minutes=35)


def create_from_upload(
    db: Session, user_id: UUID, filename: str, file: BinaryIO, title: str | None
) -> Paper:
    """Validate and store an uploaded PDF, then queue it for processing."""
    size, digest = _inspect(file)
    if duplicate := paper_repo.find_by_hash(db, user_id, digest):
        raise AppError(f"This file is already in your library: “{duplicate.title}”.", 409)

    paper_id = uuid.uuid4()
    object_name = f"{user_id}/{paper_id}.pdf"
    storage = get_storage()
    try:
        storage.put(object_name, file, size, "application/pdf")
    except Exception as exc:
        logger.error("Upload to object storage failed", exc_info=exc)
        raise AppError("The file could not be stored. Please try again.", 503) from exc

    title = collapse(title or "")
    paper = Paper(
        id=paper_id,
        user_id=user_id,
        title=(title or _title_from_filename(filename))[:500],
        title_is_placeholder=not title,
        file_path=object_name,
        file_size=size,
        content_hash=digest,
    )
    db.add(paper)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(object_name)
        raise
    UPLOADS.inc()
    UPLOAD_BYTES.inc(size)
    enqueue(db, paper)
    invalidate_user(user_id)
    return paper


def _inspect(file: BinaryIO) -> tuple[int, str]:
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    head = file.read(1024)
    if not head:
        raise AppError("The file is empty.", 400)
    if b"%PDF-" not in head:
        raise AppError("Only PDF files are supported.", 415)
    digest, size = hashlib.sha256(head), len(head)
    while block := file.read(1024 * 1024):
        size += len(block)
        if size > limit:
            raise AppError(f"The file is larger than {settings.MAX_UPLOAD_MB} MB.", 413)
        digest.update(block)
    file.seek(0)
    return size, digest.hexdigest()


def _title_from_filename(filename: str) -> str:
    stem = PurePath(filename.replace("\\", "/")).stem
    return collapse(re.sub(r"[_]+", " ", stem)) or "Untitled paper"


def enqueue(db: Session, paper: Paper) -> ProcessingJob:
    from app.worker.tasks import process_paper_task

    # If the task of an earlier job was lost and turns up again, it is ignored.
    db.execute(
        sql_update(ProcessingJob)
        .where(
            ProcessingJob.paper_id == paper.id,
            ProcessingJob.status.in_(("queued", "running")),
        )
        .values(status="cancelled", finished_at=func.now())
    )
    job = ProcessingJob(paper_id=paper.id, user_id=paper.user_id, stage=QUEUED)
    paper.processing_status = QUEUED
    paper.processing_error = None
    db.add(job)
    db.commit()
    try:
        process_paper_task.delay(str(paper.id), str(job.id))
    except (OperationalError, ConnectionError, OSError) as exc:
        logger.error("Could not queue paper", exc_info=exc)
        mark_failed(
            db,
            paper.id,
            job.id,
            "The processing queue is unavailable. Please retry in a moment.",
        )
    db.refresh(paper)
    return job


def reprocess(db: Session, paper: Paper) -> Paper:
    if not paper.file_path:
        raise AppError("This entry has no PDF to process.", 409)
    if paper.processing_status in IN_PROGRESS:
        job = latest_job(db, paper.id)
        if job and datetime.now(UTC) - (job.started_at or job.created_at) < _STALE_AFTER:
            raise AppError("This paper is already being processed.", 409)
    enqueue(db, paper)
    return paper


def update(db: Session, paper: Paper, changes: dict) -> Paper:
    tags = changes.pop("tags", None)
    if "doi" in changes:
        changes["doi"] = normalize_doi(changes["doi"]) if changes["doi"] else None
    if "title" in changes:
        paper.title_is_placeholder = False
    for name, value in changes.items():
        setattr(paper, name, value)
    if tags is not None:
        _set_tags(paper, tags)
    try:
        db.flush()
        if changes.keys() & {"title", "doi"}:
            citation_links.link_incoming(db, paper)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("Another paper in your library already has this DOI.", 409) from exc
    invalidate_user(paper.user_id)
    return paper


def _set_tags(paper: Paper, names: Sequence[str]) -> None:
    wanted: dict[str, str] = {}
    for name in names:
        name = collapse(name)[:60]
        if name:
            wanted.setdefault(name.lower(), name)
    if len(wanted) > MAX_TAGS:
        raise AppError(f"A paper can have at most {MAX_TAGS} tags.", 422)
    paper.tag_rows = [r for r in paper.tag_rows if r.name in wanted.values()]
    existing = {r.name for r in paper.tag_rows}
    paper.tag_rows.extend(PaperTag(name=n) for n in wanted.values() if n not in existing)


def delete(db: Session, paper: Paper) -> None:
    """Delete a paper together with its vectors and its file."""
    paper_id, user_id, object_name = paper.id, paper.user_id, paper.file_path
    get_vector_store().delete_paper(str(paper_id))
    db.delete(paper)
    db.commit()
    invalidate_user(user_id)
    if object_name:
        try:
            get_storage().delete(object_name)
        except Exception as exc:  # the paper is gone for the user; only log the leftover
            logger.warning(
                "Could not delete stored file",
                extra={"object": object_name, "error": str(exc)},
            )


def jobs_overview(db: Session, user_id: UUID, limit: int = 100) -> list[dict]:
    """The latest job of each paper, newest first."""
    latest = (
        select(ProcessingJob)
        .ext(distinct_on(ProcessingJob.paper_id))
        .where(ProcessingJob.user_id == user_id)
        .order_by(ProcessingJob.paper_id, ProcessingJob.created_at.desc())
        .subquery()
    )
    rows = db.execute(
        select(
            Paper.id,
            Paper.title,
            Paper.processing_status,
            Paper.processing_error,
            latest.c.id.label("job_id"),
            latest.c.stage,
            latest.c.progress,
            latest.c.attempts,
            latest.c.chunk_count,
            latest.c.created_at,
            latest.c.started_at,
            latest.c.finished_at,
        )
        .join(latest, latest.c.paper_id == Paper.id)
        .order_by(latest.c.created_at.desc())
        .limit(limit)
    )
    return [
        {
            "paper_id": r.id,
            "title": r.title,
            "status": r.processing_status,
            "error": r.processing_error,
            "job_id": r.job_id,
            "stage": r.stage,
            "progress": 0 if r.processing_status == FAILED else r.progress,
            "attempts": r.attempts,
            "chunk_count": r.chunk_count,
            "created_at": r.created_at,
            "started_at": r.started_at,
            "finished_at": r.finished_at,
        }
        for r in rows
    ]
