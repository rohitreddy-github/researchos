from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.paper import Collection, Paper, collection_papers


def list_with_counts(db: Session, user_id: UUID) -> list[tuple[Collection, int]]:
    count = func.count(collection_papers.c.paper_id)
    rows = db.execute(
        select(Collection, count)
        .outerjoin(collection_papers, collection_papers.c.collection_id == Collection.id)
        .where(Collection.user_id == user_id)
        .group_by(Collection.id)
        .order_by(func.lower(Collection.name))
    )
    return [(collection, total) for collection, total in rows]


def get(db: Session, user_id: UUID, collection_id: UUID) -> Collection:
    collection = db.scalar(
        select(Collection).where(
            Collection.id == collection_id, Collection.user_id == user_id
        )
    )
    if collection is None:
        raise NotFoundError("Collection")
    return collection


def paper_count(db: Session, collection_id: UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(collection_papers)
            .where(collection_papers.c.collection_id == collection_id)
        )
        or 0
    )


def add_papers(db: Session, collection: Collection, paper_ids: list[UUID]) -> None:
    owned = db.scalars(
        select(Paper.id).where(Paper.user_id == collection.user_id, Paper.id.in_(paper_ids))
    ).all()
    if len(owned) < len(set(paper_ids)):
        raise NotFoundError("Paper")
    if owned:
        db.execute(
            insert(collection_papers)
            .values([{"collection_id": collection.id, "paper_id": i} for i in owned])
            .on_conflict_do_nothing()
        )


def remove_paper(db: Session, collection: Collection, paper_id: UUID) -> None:
    db.execute(
        delete(collection_papers).where(
            collection_papers.c.collection_id == collection.id,
            collection_papers.c.paper_id == paper_id,
        )
    )
