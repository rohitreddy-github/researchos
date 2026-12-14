from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.chat import ChatSession
from app.models.compare import Comparison
from app.models.literature_review import LiteratureReview
from app.models.paper import Paper
from app.models.research_gap import GapReport, ResearchGap, ResearchQuestion
from app.models.workspace import (
    Bookmark,
    Note,
    ProjectItem,
    ProjectTask,
    ReadingListItem,
    ResearchProject,
)


def owned(db: Session, table, user_id: UUID, row_id: UUID, what: str):
    """Load a row that belongs to the user, or answer 404."""
    row = db.scalar(select(table).where(table.id == row_id, table.user_id == user_id))
    if row is None:
        raise NotFoundError(what)
    return row


# --- Projects --------------------------------------------------------------------------


def list_projects(db: Session, user_id: UUID) -> list[dict]:
    projects = db.scalars(
        select(ResearchProject)
        .where(ResearchProject.user_id == user_id)
        .order_by(ResearchProject.status, ResearchProject.created_at.desc())
    ).all()
    ids = [p.id for p in projects]
    items = dict(
        db.execute(
            select(ProjectItem.project_id, func.count())
            .where(ProjectItem.project_id.in_(ids))
            .group_by(ProjectItem.project_id)
        ).all()
    )
    tasks = {
        project_id: (total, done)
        for project_id, total, done in db.execute(
            select(
                ProjectTask.project_id,
                func.count(),
                func.count().filter(ProjectTask.done.is_(True)),
            )
            .where(ProjectTask.project_id.in_(ids))
            .group_by(ProjectTask.project_id)
        )
    }
    return [_summary(p, items.get(p.id, 0), *tasks.get(p.id, (0, 0))) for p in projects]


def _summary(project: ResearchProject, items: int, tasks: int, done: int) -> dict:
    return {
        "id": project.id,
        "title": project.title,
        "description": project.description,
        "status": project.status,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "item_count": items,
        "task_count": tasks,
        "tasks_done": done,
    }


def project_detail(db: Session, project: ResearchProject) -> dict:
    items = resolve_items(db, project.user_id, project.items)
    tasks = project.tasks
    summary = _summary(project, len(items), len(tasks), sum(t.done for t in tasks))
    return summary | {"items": items, "tasks": tasks}


_SIMPLE_ITEMS = {
    "paper": (Paper, Paper.title),
    "note": (Note, Note.title),
    "review": (LiteratureReview, LiteratureReview.title),
    "chat": (ChatSession, ChatSession.title),
    "comparison": (Comparison, Comparison.name),
}


def _titles(
    db: Session, user_id: UUID, kind: str, ids: Sequence[UUID]
) -> dict[UUID, tuple[str, UUID]]:
    """Title and link target of the items of one kind that still exist."""
    if kind in _SIMPLE_ITEMS:
        table, title = _SIMPLE_ITEMS[kind]
        rows = db.execute(
            select(table.id, title).where(table.user_id == user_id, table.id.in_(ids))
        )
        return {i: (t or "Untitled", i) for i, t in rows}
    if kind == "gap":
        stmt = select(ResearchGap.id, ResearchGap.title, ResearchGap.id).join(GapReport)
        stmt = stmt.where(ResearchGap.id.in_(ids))
    else:
        stmt = select(ResearchQuestion.id, ResearchQuestion.question, ResearchGap.id)
        stmt = stmt.join(ResearchGap, ResearchGap.id == ResearchQuestion.gap_id).join(
            GapReport
        )
        stmt = stmt.where(ResearchQuestion.id.in_(ids))
    rows = db.execute(stmt.where(GapReport.user_id == user_id))
    return {i: (title, gap_id) for i, title, gap_id in rows}


def resolve_items(db: Session, user_id: UUID, items: Sequence[ProjectItem]) -> list[dict]:
    """Attach titles. Items whose target was deleted are left out."""
    by_kind: dict[str, list[UUID]] = {}
    for item in items:
        by_kind.setdefault(item.item_type, []).append(item.item_id)
    titles = {kind: _titles(db, user_id, kind, ids) for kind, ids in by_kind.items()}
    return [
        {
            "id": item.id,
            "item_type": item.item_type,
            "item_id": item.item_id,
            "title": titles[item.item_type][item.item_id][0],
            "link_id": titles[item.item_type][item.item_id][1],
        }
        for item in items
        if item.item_id in titles[item.item_type]
    ]


def attach(db: Session, project: ResearchProject, item_type: str, item_id: UUID) -> None:
    if item_id not in _titles(db, project.user_id, item_type, [item_id]):
        raise NotFoundError(item_type.capitalize())
    db.execute(
        insert(ProjectItem)
        .values(project_id=project.id, item_type=item_type, item_id=item_id)
        .on_conflict_do_nothing()
    )
    db.commit()
    db.expire(project)


def project_child(db: Session, project: ResearchProject, table, row_id: UUID, what: str):
    row = db.scalar(select(table).where(table.id == row_id, table.project_id == project.id))
    if row is None:
        raise NotFoundError(what)
    return row


# --- Notes, bookmarks, reading list ----------------------------------------------------


def list_notes(
    db: Session,
    user_id: UUID,
    paper_id: UUID | None = None,
    kind: str | None = None,
    query: str | None = None,
    limit: int = 200,
) -> list[Note]:
    stmt = select(Note).where(Note.user_id == user_id)
    if paper_id:
        stmt = stmt.where(Note.paper_id == paper_id)
    if kind:
        stmt = stmt.where(Note.kind == kind)
    if query:
        stmt = stmt.where(
            Note.title.icontains(query, autoescape=True)
            | Note.content.icontains(query, autoescape=True)
        )
    latest = func.coalesce(Note.updated_at, Note.created_at)
    return list(db.scalars(stmt.order_by(latest.desc()).limit(limit)))


def list_bookmarks(db: Session, user_id: UUID, paper_id: UUID | None = None) -> list[dict]:
    stmt = (
        select(Bookmark, Paper.title)
        .join(Paper, Paper.id == Bookmark.paper_id)
        .where(Bookmark.user_id == user_id)
        .order_by(Bookmark.created_at.desc())
        .limit(500)
    )
    if paper_id:
        stmt = stmt.where(Bookmark.paper_id == paper_id)
    return [bookmark_dict(bookmark, title) for bookmark, title in db.execute(stmt)]


def bookmark_dict(bookmark: Bookmark, paper_title: str) -> dict:
    return {
        "id": bookmark.id,
        "paper_id": bookmark.paper_id,
        "paper_title": paper_title,
        "page": bookmark.page,
        "label": bookmark.label,
        "created_at": bookmark.created_at,
    }


def list_reading(db: Session, user_id: UUID) -> list[dict]:
    rows = db.execute(
        select(ReadingListItem, Paper)
        .join(Paper, Paper.id == ReadingListItem.paper_id)
        .where(ReadingListItem.user_id == user_id)
        .order_by(ReadingListItem.created_at.desc())
    )
    return [reading_dict(item, paper) for item, paper in rows]


def reading_dict(item: ReadingListItem, paper: Paper) -> dict:
    return {
        "id": item.id,
        "paper_id": paper.id,
        "paper_title": paper.title,
        "paper_authors": paper.authors,
        "paper_year": paper.year,
        "status": item.status,
        "created_at": item.created_at,
    }


def add_to_reading_list(db: Session, user_id: UUID, paper: Paper) -> dict:
    """Adding a paper twice is harmless: the existing entry is returned."""
    db.execute(
        insert(ReadingListItem)
        .values(user_id=user_id, paper_id=paper.id, status="to_read")
        .on_conflict_do_nothing()
    )
    db.commit()
    item = db.scalar(
        select(ReadingListItem).where(
            ReadingListItem.user_id == user_id, ReadingListItem.paper_id == paper.id
        )
    )
    return reading_dict(item, paper)
