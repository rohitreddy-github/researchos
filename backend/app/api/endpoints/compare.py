from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.errors import AppError
from app.core.limiter import limiter
from app.models.compare import Comparison
from app.repositories import paper_repo
from app.schemas.research import ComparisonCreate, ComparisonResponse, ComparisonSummary
from app.services import compare_service, exporter
from app.services.workspace_service import owned

router = APIRouter()


@router.post("", response_model=ComparisonResponse, status_code=201)
@limiter.limit("15/minute")
def create_comparison(request: Request, db: DB, user: CurrentUser, body: ComparisonCreate):
    """Compare two to six processed papers across twelve categories."""
    papers = paper_repo.get_ready(db, user.id, body.paper_ids)
    if len(papers) < 2:
        raise AppError("Select at least two different papers.", 422)
    return compare_service.create(db, user.id, papers, body.name)


@router.get("", response_model=list[ComparisonSummary])
def list_comparisons(db: DB, user: CurrentUser):
    return db.scalars(
        select(Comparison)
        .where(Comparison.user_id == user.id)
        .order_by(Comparison.created_at.desc())
    ).all()


@router.get("/{comparison_id}", response_model=ComparisonResponse)
def get_comparison(db: DB, user: CurrentUser, comparison_id: UUID):
    return owned(db, Comparison, user.id, comparison_id, "Comparison")


@router.get("/{comparison_id}/export")
def export_comparison(
    db: DB, user: CurrentUser, comparison_id: UUID, format: Literal["md", "csv", "pdf"]
):
    comparison = owned(db, Comparison, user.id, comparison_id, "Comparison")
    return exporter.export_comparison(comparison, format)


@router.delete("/{comparison_id}", status_code=204)
def delete_comparison(db: DB, user: CurrentUser, comparison_id: UUID) -> None:
    db.delete(owned(db, Comparison, user.id, comparison_id, "Comparison"))
    db.commit()
