import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.ai.text import normalize_key
from app.api.deps import DB, CurrentUser
from app.core.errors import NotFoundError
from app.core.limiter import limiter
from app.core.storage import get_storage
from app.db.session import session_scope
from app.models.paper import FAILED, IN_PROGRESS, Paper, PaperTag, ReadingEvent
from app.repositories import paper_repo
from app.repositories.paper_repo import PaperFilter
from app.schemas.common import Page
from app.schemas.paper import (
    EntityItem,
    KnowledgeResponse,
    MetricItem,
    NamedItem,
    PaperDetail,
    PaperIdRequest,
    PaperResponse,
    PaperUpdate,
    ProcessingJobResponse,
    ReadingEventCreate,
    StatementItem,
)
from app.schemas.research import RelatedPaper
from app.services import graph_service, paper_service, search_service
from app.services.dossier import Dossier, load_dossiers

router = APIRouter()
SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
Sort = Literal["newest", "oldest", "title", "year", "recently_read"]


@router.post("", response_model=PaperResponse, status_code=201)
@router.post(
    "/upload", response_model=PaperResponse, status_code=201, include_in_schema=False
)
@limiter.limit("60/minute")
def upload_paper(
    request: Request,
    db: DB,
    user: CurrentUser,
    file: Annotated[UploadFile, File(description="A PDF file")],
    title: Annotated[str | None, Form(max_length=500)] = None,
):
    """Upload a PDF and queue it for processing.

    The title, authors, abstract, DOI and year are detected from the document.
    """
    return paper_service.create_from_upload(
        db, user.id, file.filename or "paper.pdf", file.file, title
    )


@router.get("", response_model=Page[PaperResponse])
def list_papers(
    db: DB,
    user: CurrentUser,
    q: Annotated[str | None, Query(max_length=300)] = None,
    status: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    author: str | None = None,
    topic: str | None = None,
    tag: str | None = None,
    collection_id: UUID | None = None,
    favorite: bool | None = None,
    sort: Sort = "newest",
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 24,
):
    filters = PaperFilter(
        query=(q or "").strip() or None,
        status=status,
        year_from=year_from,
        year_to=year_to,
        author=author,
        topic=topic,
        tag=tag,
        collection_id=collection_id,
        favorite=favorite,
    )
    items, total = paper_repo.list_page(db, user.id, filters, sort, skip, limit)
    return {"items": items, "total": total}


@router.get("/tags")
def list_tags(db: DB, user: CurrentUser) -> list[dict]:
    rows = db.execute(
        select(PaperTag.name, func.count())
        .join(Paper, Paper.id == PaperTag.paper_id)
        .where(Paper.user_id == user.id)
        .group_by(PaperTag.name)
        .order_by(func.count().desc(), PaperTag.name)
    )
    return [{"name": name, "count": count} for name, count in rows]


@router.get("/status", response_model=list[ProcessingJobResponse])
def processing_status(db: DB, user: CurrentUser):
    """The latest processing job of every paper."""
    return paper_service.jobs_overview(db, user.id)


@router.get("/status/stream")
def stream_processing_status(user: CurrentUser) -> StreamingResponse:
    """Server-sent events with the running jobs, until all of them have finished."""
    user_id = user.id

    def load() -> list[dict]:
        with session_scope() as db:
            return paper_service.jobs_overview(db, user_id)

    async def events() -> AsyncIterator[str]:
        previous = None
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            # Only the query uses a worker thread; waiting costs nothing.
            jobs = await run_in_threadpool(load)
            current = json.dumps(
                [ProcessingJobResponse(**j).model_dump(mode="json") for j in jobs]
            )
            # A comment line keeps proxies from closing a quiet connection.
            yield f"data: {current}\n\n" if current != previous else ": waiting\n\n"
            previous = current
            if not any(j["status"] in IN_PROGRESS for j in jobs):
                return
            await asyncio.sleep(1.5)

    return StreamingResponse(events(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("/process", response_model=PaperResponse, status_code=202)
@router.post("/reprocess", response_model=PaperResponse, status_code=202)
@limiter.limit("60/minute")
def process(request: Request, db: DB, user: CurrentUser, body: PaperIdRequest):
    """Run the pipeline again, replacing the existing index when it succeeds."""
    return paper_service.reprocess(db, paper_repo.get(db, user.id, body.paper_id))


@router.post("/retry-failed")
def retry_failed(db: DB, user: CurrentUser) -> dict:
    papers = db.scalars(
        select(Paper).where(Paper.user_id == user.id, Paper.processing_status == FAILED)
    ).all()
    retried = [paper_service.enqueue(db, p) for p in papers if p.file_path]
    return {"queued": len(retried)}


@router.get("/{paper_id}", response_model=PaperDetail)
def get_paper(db: DB, user: CurrentUser, paper_id: UUID):
    return paper_repo.get(db, user.id, paper_id)


@router.patch("/{paper_id}", response_model=PaperResponse)
def update_paper(db: DB, user: CurrentUser, paper_id: UUID, body: PaperUpdate):
    paper = paper_repo.get(db, user.id, paper_id)
    return paper_service.update(db, paper, body.changes())


@router.delete("/{paper_id}", status_code=204)
def delete_paper(db: DB, user: CurrentUser, paper_id: UUID) -> None:
    paper_service.delete(db, paper_repo.get(db, user.id, paper_id))


@router.get("/{paper_id}/file")
def download_file(db: DB, user: CurrentUser, paper_id: UUID) -> StreamingResponse:
    paper = paper_repo.get(db, user.id, paper_id)
    storage = get_storage()
    if not paper.file_path or not storage.exists(paper.file_path):
        raise NotFoundError("The PDF file was")
    name = normalize_key(paper.title).replace(" ", "-")[:80].strip("-") or "paper"
    headers = {"Content-Disposition": f'inline; filename="{name}.pdf"'}
    if paper.file_size:
        headers["Content-Length"] = str(paper.file_size)
    return StreamingResponse(
        storage.stream(paper.file_path), media_type="application/pdf", headers=headers
    )


@router.get("/{paper_id}/related", response_model=list[RelatedPaper])
def related(db: DB, user: CurrentUser, paper_id: UUID):
    return search_service.related_papers(db, paper_repo.get(db, user.id, paper_id))


@router.get("/{paper_id}/citations")
def citations(db: DB, user: CurrentUser, paper_id: UUID) -> dict:
    """The bibliography, and the library papers that cite this one."""
    return graph_service.paper_citations(db, paper_repo.get(db, user.id, paper_id))


@router.post("/{paper_id}/reading", status_code=204)
def record_reading(
    db: DB, user: CurrentUser, paper_id: UUID, body: ReadingEventCreate
) -> None:
    paper = paper_repo.get(db, user.id, paper_id)
    paper.last_read_at = func.now()
    db.add(ReadingEvent(user_id=user.id, paper_id=paper.id, seconds=body.seconds))
    db.commit()


# --- Extracted knowledge ---------------------------------------------------------------


def _dossier(db, user, paper_id: UUID) -> Dossier:
    return load_dossiers(db, [paper_repo.get(db, user.id, paper_id)])[0]


@router.get("/{paper_id}/knowledge", response_model=KnowledgeResponse)
def knowledge(db: DB, user: CurrentUser, paper_id: UUID):
    return _dossier(db, user, paper_id)


_PARTS = {
    "entities": EntityItem,
    "methods": NamedItem,
    "datasets": NamedItem,
    "metrics": MetricItem,
    "contributions": StatementItem,
    "limitations": StatementItem,
    "future-work": StatementItem,
}


def _add_part_route(name: str, schema: type) -> None:
    def part(db: DB, user: CurrentUser, paper_id: UUID):
        return getattr(_dossier(db, user, paper_id), name.replace("-", "_"))

    router.add_api_route(
        f"/{{paper_id}}/{name}",
        part,
        response_model=list[schema],
        name=f"paper_{name.replace('-', '_')}",
        summary=f"Extracted {name.replace('-', ' ')}",
    )


for _name, _schema in _PARTS.items():
    _add_part_route(_name, _schema)
