"""The document pipeline: PDF -> text -> chunks -> vectors -> structured knowledge.

Everything is computed first and stored in one transaction at the end, so a paper that is
re-processed keeps its previous index until the new one is complete, and a retried job
never leaves duplicates.
"""

import os
import tempfile
import uuid
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.chunking import Chunk, chunk_blocks
from app.ai.embeddings import get_embedder
from app.ai.extraction import Knowledge, extract_knowledge
from app.ai.llm import get_llm
from app.ai.pdf import Metadata, ParsedDocument, UnreadablePDFError, parse_pdf
from app.core.cache import invalidate_user
from app.core.config import settings
from app.core.logging import get_logger
from app.core.storage import get_storage
from app.core.vector_db import VectorPoint, get_vector_store
from app.db.session import session_scope
from app.models.knowledge import (
    PaperClaim,
    PaperContribution,
    PaperDataset,
    PaperEntity,
    PaperFutureWork,
    PaperLimitation,
    PaperMethod,
    PaperMetric,
    PaperProfile,
)
from app.models.paper import (
    EMBEDDING,
    EXTRACTING,
    FAILED,
    PROCESSING,
    QUEUED,
    READY,
    DocumentChunk,
    Paper,
    PaperReference,
    ProcessingJob,
)
from app.repositories import paper_repo
from app.services import citation_links

logger = get_logger(__name__)


_FINISHED = ("completed", "failed", "cancelled")


class PermanentError(Exception):
    """Processing can never succeed; the message is shown to the user."""


def process_paper(paper_id: UUID, job_id: UUID) -> None:
    """Run the pipeline for one job. Raises on failures that are worth retrying."""
    with session_scope() as db:
        paper = db.get(Paper, paper_id)
        job = db.get(ProcessingJob, job_id)
        if paper is None or job is None or job.status in _FINISHED:
            logger.info("Skipping stale job", extra={"job_id": str(job_id)})
            return

        job.status = "running"
        job.attempts += 1
        job.started_at = job.started_at or datetime.now(UTC)
        paper.processing_error = None
        _advance(db, paper, job, PROCESSING, 5)
        try:
            document = _parse(paper)
            chunks = chunk_blocks(document.blocks)
            if not chunks:
                raise PermanentError("No readable text was found in this PDF.")

            _advance(db, paper, job, EMBEDDING, 30)
            vectors = _embed(db, job, chunks)

            _advance(db, paper, job, EXTRACTING, 75)
            knowledge = extract_knowledge(document, get_llm(), paper.user_id)

            _store(db, paper, document, chunks, vectors, knowledge)
        except (UnreadablePDFError, PermanentError) as exc:
            db.rollback()
            mark_failed(db, paper_id, job_id, str(exc))
            return

        paper.processing_status = READY
        job.status, job.stage, job.progress = "completed", READY, 100
        job.chunk_count = len(chunks)
        job.embedding_model = get_embedder().name
        job.error = None
        job.finished_at = datetime.now(UTC)
        db.commit()
        invalidate_user(paper.user_id)
        logger.info(
            "Paper processed",
            extra={
                "paper_id": str(paper_id),
                "pages": document.page_count,
                "chunks": len(chunks),
                "ocr": document.used_ocr,
                "extraction": knowledge.mode,
            },
        )


def mark_failed(
    db: Session, paper_id: UUID, job_id: UUID, message: str, detail: str | None = None
) -> None:
    """Record a final failure. ``detail`` is only shown to administrators."""
    paper, job = db.get(Paper, paper_id), db.get(ProcessingJob, job_id)
    if paper is not None:
        paper.processing_status = FAILED
        paper.processing_error = message
    if job is not None:
        job.status = "failed"
        job.error = detail or message
        job.finished_at = datetime.now(UTC)
    db.commit()
    logger.warning(
        "Paper processing failed", extra={"paper_id": str(paper_id), "reason": message}
    )


def mark_waiting_for_retry(db: Session, paper_id: UUID, job_id: UUID, detail: str) -> None:
    paper, job = db.get(Paper, paper_id), db.get(ProcessingJob, job_id)
    if paper is not None:
        paper.processing_status = QUEUED
    if job is not None:
        job.status, job.stage, job.progress, job.error = "queued", "Retrying", 0, detail
    db.commit()


def _advance(
    db: Session, paper: Paper, job: ProcessingJob, stage: str, progress: int
) -> None:
    paper.processing_status = stage
    job.stage, job.progress = stage, progress
    db.commit()


def _parse(paper: Paper) -> ParsedDocument:
    storage = get_storage()
    if not paper.file_path or not storage.exists(paper.file_path):
        raise PermanentError("The PDF for this paper is missing. Please upload it again.")
    handle, path = tempfile.mkstemp(suffix=".pdf")
    try:
        with os.fdopen(handle, "wb") as target:
            for block in storage.stream(paper.file_path):
                target.write(block)
        return parse_pdf(path)
    finally:
        os.unlink(path)


def _embed(db: Session, job: ProcessingJob, chunks: list[Chunk]) -> list[list[float]]:
    embedder = get_embedder()
    step = settings.EMBEDDING_BATCH_SIZE * 4
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), step):
        batch = [c.text for c in chunks[start : start + step]]
        vectors.extend(v.tolist() for v in embedder.embed_documents(batch))
        job.progress = 30 + round(45 * len(vectors) / len(chunks))
        db.commit()
    return vectors


def _store(
    db: Session,
    paper: Paper,
    document: ParsedDocument,
    chunks: list[Chunk],
    vectors: list[list[float]],
    knowledge: Knowledge,
) -> None:
    _fill_metadata(db, paper, document.metadata)
    paper.page_count = document.page_count
    paper.used_ocr = document.used_ocr

    db.execute(delete(DocumentChunk).where(DocumentChunk.paper_id == paper.id))
    db.execute(delete(PaperReference).where(PaperReference.paper_id == paper.id))
    rows, points = [], []
    for chunk, vector in zip(chunks, vectors, strict=True):
        chunk_id = uuid.uuid4()
        rows.append(
            DocumentChunk(
                id=chunk_id,
                paper_id=paper.id,
                page=chunk.page,
                section=chunk.section,
                chunk_index=chunk.index,
                chunk_text=chunk.text,
                embedding_id=str(chunk_id),
            )
        )
        points.append(VectorPoint(str(chunk_id), vector, chunk.page, chunk.index))
    db.add_all(rows)
    _store_knowledge(db, paper.id, knowledge)
    citation_links.store_references(db, paper, document.references)
    citation_links.link_incoming(db, paper)
    db.flush()

    # Vectors go last: if this fails, the transaction above rolls back and the whole
    # step is repeated. Points whose chunk does not exist are ignored by search.
    get_vector_store().replace_paper(str(paper.id), points)


def _fill_metadata(db: Session, paper: Paper, found: Metadata) -> None:
    """Add detected metadata without overwriting anything the user entered."""
    if found.title and paper.title_is_placeholder:
        paper.title = found.title
        paper.title_is_placeholder = False
    for name in ("abstract", "authors", "journal", "conference", "year", "keywords"):
        if getattr(paper, name) in (None, ""):
            setattr(paper, name, getattr(found, name))
    if (
        found.doi
        and not paper.doi
        and paper_repo.find_by_doi(db, paper.user_id, found.doi) is None
    ):
        paper.doi = found.doi


_NAMED_TABLES = (
    PaperEntity,
    PaperMethod,
    PaperDataset,
    PaperMetric,
    PaperContribution,
    PaperLimitation,
    PaperFutureWork,
    PaperClaim,
    PaperProfile,
)


def _store_knowledge(db: Session, paper_id: UUID, knowledge: Knowledge) -> None:
    for table in _NAMED_TABLES:
        db.execute(delete(table).where(table.paper_id == paper_id))

    def source(item) -> dict:
        return {"paper_id": paper_id, "page": item.page, "evidence": item.evidence}

    db.add_all(
        PaperEntity(**source(i), name=i.name[:255], label=i.label or "CONCEPT")
        for i in knowledge.entities
    )
    db.add_all(
        PaperMethod(**source(i), name=i.name[:255], description=i.description)
        for i in knowledge.methods
    )
    db.add_all(
        PaperDataset(**source(i), name=i.name[:255], description=i.description)
        for i in knowledge.datasets
    )
    db.add_all(
        PaperMetric(**source(i), name=i.name[:255], value=i.value)
        for i in knowledge.metrics
    )
    for table, items in (
        (PaperContribution, knowledge.contributions),
        (PaperLimitation, knowledge.limitations),
        (PaperFutureWork, knowledge.future_work),
    ):
        db.add_all(table(**source(i), description=i.description) for i in items)
    db.add_all(
        PaperClaim(**source(c), winner=c.winner, loser=c.loser) for c in knowledge.claims
    )
    profile = knowledge.profile
    db.add(
        PaperProfile(
            paper_id=paper_id,
            summary=profile.summary,
            problem=profile.problem,
            objective=profile.objective,
            methodology=profile.methodology,
            architecture=profile.architecture,
            results=profile.results,
            extraction_mode=knowledge.mode,
        )
    )


def latest_job(db: Session, paper_id: UUID) -> ProcessingJob | None:
    return db.scalar(
        select(ProcessingJob)
        .where(ProcessingJob.paper_id == paper_id)
        .order_by(ProcessingJob.created_at.desc())
        .limit(1)
    )
