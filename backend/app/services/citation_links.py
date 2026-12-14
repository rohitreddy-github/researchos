"""Connects bibliography entries with the papers in the same user's library."""

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.ai.pdf import Reference
from app.ai.text import normalize_key
from app.models.paper import Paper, PaperReference

_MIN_TITLE_KEY = 15  # shorter titles ("Deep learning") match unrelated works


def title_key(title: str | None) -> str | None:
    return normalize_key(title or "")[:250] or None


def store_references(db: Session, paper: Paper, references: list[Reference]) -> None:
    """Insert a paper's bibliography, linking entries that are in the library."""
    library = db.execute(
        select(Paper.id, Paper.title, Paper.doi).where(
            Paper.user_id == paper.user_id, Paper.id != paper.id
        )
    ).all()
    by_doi = {doi.lower(): pid for pid, _, doi in library if doi}
    by_title = {
        key: pid
        for pid, title, _ in library
        if (key := title_key(title)) and len(key) >= _MIN_TITLE_KEY
    }
    db.add_all(
        PaperReference(
            paper_id=paper.id,
            order_index=index,
            raw_text=ref.raw_text,
            title=ref.title,
            authors=ref.authors,
            year=ref.year,
            doi=ref.doi,
            title_key=ref.title_key,
            matched_paper_id=by_doi.get(ref.doi or "") or by_title.get(ref.title_key or ""),
        )
        for index, ref in enumerate(references)
    )


def link_incoming(db: Session, paper: Paper) -> None:
    """Point references in the user's other papers at this paper."""
    others = select(Paper.id).where(Paper.user_id == paper.user_id, Paper.id != paper.id)
    db.execute(
        update(PaperReference)
        .where(PaperReference.matched_paper_id == paper.id)
        .values(matched_paper_id=None)
        .execution_options(synchronize_session=False)
    )
    key = title_key(paper.title)
    matches = []
    if paper.doi:
        matches.append(PaperReference.doi == paper.doi.lower())
    if key and len(key) >= _MIN_TITLE_KEY:
        matches.append(PaperReference.title_key == key)
    if matches:
        db.execute(
            update(PaperReference)
            .where(PaperReference.paper_id.in_(others), or_(*matches))
            .values(matched_paper_id=paper.id)
            .execution_options(synchronize_session=False)
        )
