from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import DB, AdminUser
from app.core.errors import AppError, NotFoundError
from app.models.paper import Paper
from app.models.user import User
from app.repositories import refresh_token_repo
from app.schemas.common import Page
from app.schemas.user import AdminUserResponse, AdminUserUpdate
from app.services import analytics_service

router = APIRouter()


@router.get("/metrics")
def metrics(db: DB, admin: AdminUser) -> dict:
    """System health, queue, jobs, storage, AI usage, users and recent errors."""
    return analytics_service.admin_metrics(db)


def _user_row(user: User, paper_count: int) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "paper_count": paper_count,
    }


@router.get("/users", response_model=Page[AdminUserResponse])
def list_users(
    db: DB,
    admin: AdminUser,
    q: str | None = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    stmt = select(User)
    if q:
        stmt = stmt.where(
            User.email.icontains(q, autoescape=True)
            | User.full_name.icontains(q, autoescape=True)
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    users = db.scalars(
        stmt.order_by(User.created_at.desc()).offset(skip).limit(limit)
    ).all()
    counts = dict(
        db.execute(
            select(Paper.user_id, func.count())
            .where(Paper.user_id.in_([u.id for u in users]))
            .group_by(Paper.user_id)
        ).all()
    )
    return {"items": [_user_row(u, counts.get(u.id, 0)) for u in users], "total": total}


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
def update_user(db: DB, admin: AdminUser, user_id: UUID, body: AdminUserUpdate):
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User")
    if user.id == admin.id:
        raise AppError("You cannot change your own role or status.", 409)
    for name, value in body.model_dump(exclude_none=True).items():
        setattr(user, name, value)
    if body.is_active is False:
        refresh_token_repo.revoke_all(db, user.id)
    db.commit()
    papers = db.scalar(
        select(func.count()).select_from(Paper).where(Paper.user_id == user.id)
    )
    return _user_row(user, papers or 0)
