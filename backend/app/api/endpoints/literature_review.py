from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from sqlalchemy import func, select

from app.api.deps import DB, CurrentUser
from app.core.errors import AppError, NotFoundError
from app.core.limiter import limiter
from app.models.literature_review import LiteratureReview
from app.schemas.research import (
    ReviewCreate,
    ReviewResponse,
    ReviewSectionResponse,
    ReviewSummary,
    ReviewUpdate,
    SectionUpdate,
)
from app.services import exporter, review_service

router = APIRouter()


@router.post("", response_model=ReviewResponse, status_code=202)
@limiter.limit("10/minute")
def create_review(request: Request, db: DB, user: CurrentUser, body: ReviewCreate):
    """Start a review from a topic, from selected papers, or from both."""
    return review_service.start(db, user.id, body.topic, body.paper_ids)


@router.get("", response_model=list[ReviewSummary])
def list_reviews(db: DB, user: CurrentUser):
    return db.scalars(
        select(LiteratureReview)
        .where(LiteratureReview.user_id == user.id)
        .order_by(LiteratureReview.created_at.desc())
    ).all()


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(db: DB, user: CurrentUser, review_id: UUID):
    return review_service.get(db, user.id, review_id)


@router.patch("/{review_id}", response_model=ReviewSummary)
def rename_review(db: DB, user: CurrentUser, review_id: UUID, body: ReviewUpdate):
    review = review_service.get(db, user.id, review_id)
    review.title = body.title
    db.commit()
    return review


@router.put("/{review_id}/sections/{section_id}", response_model=ReviewSectionResponse)
def update_section(
    db: DB, user: CurrentUser, review_id: UUID, section_id: UUID, body: SectionUpdate
):
    """Save an edited section."""
    review = review_service.get(db, user.id, review_id)
    section = next((s for s in review.sections if s.id == section_id), None)
    if section is None:
        raise NotFoundError("Section")
    section.content = body.content
    review.updated_at = func.now()
    db.commit()
    return section


@router.get("/{review_id}/export")
def export_review(db: DB, user: CurrentUser, review_id: UUID, format: Literal["md", "pdf"]):
    review = review_service.get(db, user.id, review_id)
    if review.status != "completed":
        raise AppError("The review is not finished yet.", 409)
    return exporter.export_review(review, format)


@router.delete("/{review_id}", status_code=204)
def delete_review(db: DB, user: CurrentUser, review_id: UUID) -> None:
    db.delete(review_service.get(db, user.id, review_id))
    db.commit()
