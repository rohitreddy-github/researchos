from uuid import UUID

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.limiter import limiter
from app.models.research_gap import GapReport
from app.schemas.research import (
    GapAnalysisRequest,
    GapReportResponse,
    GapReportSummary,
    ResearchGapResponse,
)
from app.services import gap_service

router = APIRouter()


@router.post("/analyze", response_model=GapReportSummary, status_code=202)
@limiter.limit("10/minute")
def analyze(request: Request, db: DB, user: CurrentUser, body: GapAnalysisRequest):
    """Look for research gaps in the whole library, or in the part that is selected.

    All conclusions are relative to the analysed papers.
    """
    filters = body.filters.to_filter()
    filters.paper_ids = body.paper_ids or None
    return gap_service.start(db, user.id, filters, body.title)


@router.get("", response_model=list[GapReportSummary])
def list_reports(db: DB, user: CurrentUser):
    return db.scalars(
        select(GapReport)
        .where(GapReport.user_id == user.id)
        .order_by(GapReport.created_at.desc())
    ).all()


@router.get("/gaps/{gap_id}", response_model=ResearchGapResponse)
def get_gap(db: DB, user: CurrentUser, gap_id: UUID):
    return gap_service.get_gap(db, user.id, gap_id)


@router.get("/{report_id}", response_model=GapReportResponse)
def get_report(db: DB, user: CurrentUser, report_id: UUID):
    return gap_service.get(db, user.id, report_id)


@router.delete("/{report_id}", status_code=204)
def delete_report(db: DB, user: CurrentUser, report_id: UUID) -> None:
    db.delete(gap_service.get(db, user.id, report_id))
    db.commit()
