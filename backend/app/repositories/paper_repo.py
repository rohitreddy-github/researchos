"""Queries over a user's papers. Every function is scoped to one owner."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, NotFoundError
from app.models.knowledge import PaperDataset, PaperEntity, PaperMethod
from app.models.paper import READY, Paper, PaperTag, collection_papers


@dataclass
class PaperFilter:
    query: str | None = None  # plain text over title, authors, keywords and venue
    status: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    author: str | None = None
    venue: str | None = None
    topic: str | None = None
    tag: str | None = None
    collection_id: UUID | None = None
    favorite: bool | None = None
    paper_ids: Sequence[UUID] | None = None


def _contains(column, text: str):
    escaped = text.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def filtered(user_id: UUID, f: PaperFilter) -> Select[tuple[Paper]]:
    stmt = select(Paper).where(Paper.user_id == user_id)
    if f.paper_ids is not None:
        stmt = stmt.where(Paper.id.in_(f.paper_ids))
    if f.query:
        columns = (Paper.title, Paper.authors, Paper.keywords, Paper.journal)
        stmt = stmt.where(
            or_(
                *(_contains(c, f.query) for c in columns),
                _contains(Paper.conference, f.query),
                Paper.id.in_(
                    select(PaperTag.paper_id).where(_contains(PaperTag.name, f.query))
                ),
            )
        )
    if f.status:
        stmt = stmt.where(Paper.processing_status == f.status)
    if f.year_from is not None:
        stmt = stmt.where(Paper.year >= f.year_from)
    if f.year_to is not None:
        stmt = stmt.where(Paper.year <= f.year_to)
    if f.author:
        stmt = stmt.where(_contains(Paper.authors, f.author))
    if f.venue:
        stmt = stmt.where(
            or_(_contains(Paper.journal, f.venue), _contains(Paper.conference, f.venue))
        )
    if f.topic:
        stmt = stmt.where(
            or_(
                _contains(Paper.keywords, f.topic),
                _contains(Paper.title, f.topic),
                *(
                    Paper.id.in_(select(m.paper_id).where(_contains(m.name, f.topic)))
                    for m in (PaperEntity, PaperMethod, PaperDataset)
                ),
            )
        )
    if f.tag:
        stmt = stmt.where(
            Paper.id.in_(
                select(PaperTag.paper_id).where(
                    func.lower(PaperTag.name) == f.tag.strip().lower()
                )
            )
        )
    if f.collection_id:
        stmt = stmt.where(
            Paper.id.in_(
                select(collection_papers.c.paper_id).where(
                    collection_papers.c.collection_id == f.collection_id
                )
            )
        )
    if f.favorite is not None:
        stmt = stmt.where(Paper.is_favorite.is_(f.favorite))
    return stmt


_SORTS = {
    "newest": (Paper.created_at.desc(), Paper.id),
    "oldest": (Paper.created_at.asc(), Paper.id),
    "title": (func.lower(Paper.title).asc(), Paper.id),
    "year": (Paper.year.desc().nulls_last(), Paper.created_at.desc(), Paper.id),
    "recently_read": (Paper.last_read_at.desc().nulls_last(), Paper.id),
}


def list_page(
    db: Session, user_id: UUID, f: PaperFilter, sort: str, skip: int, limit: int
) -> tuple[list[Paper], int]:
    stmt = filtered(user_id, f)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    order = _SORTS.get(sort, _SORTS["newest"])
    papers = db.scalars(stmt.order_by(*order).offset(skip).limit(limit)).all()
    return list(papers), total


def get(db: Session, user_id: UUID, paper_id: UUID) -> Paper:
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user_id))
    if paper is None:
        raise NotFoundError("Paper")
    return paper


def get_ready(db: Session, user_id: UUID, paper_ids: Sequence[UUID]) -> list[Paper]:
    """The requested papers in the requested order; all must be owned and processed."""
    wanted = list(dict.fromkeys(paper_ids))
    rows = db.scalars(select(Paper).where(Paper.user_id == user_id, Paper.id.in_(wanted)))
    found = {p.id: p for p in rows}
    if len(found) < len(wanted):
        raise NotFoundError("One or more of the selected papers")
    unfinished = [p.title for p in found.values() if p.processing_status != READY]
    if unfinished:
        raise AppError(
            f"These papers are not processed yet: {', '.join(unfinished[:5])}", 409
        )
    return [found[i] for i in wanted]


def find_by_hash(db: Session, user_id: UUID, content_hash: str) -> Paper | None:
    return db.scalar(
        select(Paper)
        .where(Paper.user_id == user_id, Paper.content_hash == content_hash)
        .limit(1)
    )


def find_by_doi(db: Session, user_id: UUID, doi: str) -> Paper | None:
    return db.scalar(
        select(Paper).where(Paper.user_id == user_id, func.lower(Paper.doi) == doi.lower())
    )
