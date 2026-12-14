from uuid import UUID

from fastapi import APIRouter, Request
from sqlalchemy import delete, select

from app.api.deps import DB, CurrentUser
from app.core.limiter import limiter
from app.models.search import SavedSearch, SearchHistory
from app.repositories import paper_repo
from app.schemas.paper import PaperIdRequest
from app.schemas.research import (
    RelatedPaper,
    SavedSearchCreate,
    SavedSearchResponse,
    SearchHistoryItem,
    SearchRequest,
    SearchResponse,
)
from app.services import search_service
from app.services.workspace_service import owned

router = APIRouter()


@router.post("", response_model=SearchResponse)
@limiter.limit("60/minute")
def search(request: Request, db: DB, user: CurrentUser, body: SearchRequest):
    """Hybrid semantic and keyword search over the library."""
    return search_service.search(
        db, user.id, body.query, body.filters.to_filter(), body.limit, body.offset
    )


@router.post("/similar", response_model=list[RelatedPaper])
def similar(db: DB, user: CurrentUser, body: PaperIdRequest):
    """Papers in the library that resemble the given one."""
    return search_service.related_papers(db, paper_repo.get(db, user.id, body.paper_id))


@router.get("/history", response_model=list[SearchHistoryItem])
def history(db: DB, user: CurrentUser, limit: int = 30):
    return db.scalars(
        select(SearchHistory)
        .where(SearchHistory.user_id == user.id)
        .order_by(SearchHistory.created_at.desc())
        .limit(min(max(limit, 1), 200))
    ).all()


@router.delete("/history", status_code=204)
def clear_history(db: DB, user: CurrentUser) -> None:
    db.execute(delete(SearchHistory).where(SearchHistory.user_id == user.id))
    db.commit()


@router.get("/saved", response_model=list[SavedSearchResponse])
def saved_searches(db: DB, user: CurrentUser):
    return db.scalars(
        select(SavedSearch)
        .where(SavedSearch.user_id == user.id)
        .order_by(SavedSearch.created_at.desc())
    ).all()


@router.post("/saved", response_model=SavedSearchResponse, status_code=201)
def save_search(db: DB, user: CurrentUser, body: SavedSearchCreate):
    saved = SavedSearch(
        user_id=user.id,
        name=body.name,
        query=body.query,
        filters=body.filters.model_dump(mode="json", exclude_none=True),
    )
    db.add(saved)
    db.commit()
    return saved


@router.delete("/saved/{saved_id}", status_code=204)
def delete_saved_search(db: DB, user: CurrentUser, saved_id: UUID) -> None:
    db.delete(owned(db, SavedSearch, user.id, saved_id, "Saved search"))
    db.commit()
