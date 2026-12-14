from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.ai.llm import get_llm
from app.api.deps import DB, CurrentUser
from app.core.config import settings
from app.core.errors import AppError
from app.core.security import verify_password
from app.models.paper import Paper
from app.models.user import User
from app.repositories import user_repo
from app.schemas.common import Message
from app.schemas.user import (
    AccountDelete,
    GoogleCredential,
    PasswordChange,
    Preferences,
    UserResponse,
    UserUpdate,
)
from app.services import auth_service, paper_service

router = APIRouter()


def user_response(user: User) -> dict:
    stored = user.preferences or {}
    known = {k: v for k, v in stored.items() if k in Preferences.model_fields}
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "avatar": user.avatar,
        "role": user.role,
        "is_active": user.is_active,
        "has_password": user.has_password,
        "google_connected": user.google_sub is not None,
        "preferences": known,
        "created_at": user.created_at,
    }


@router.get("/me", response_model=UserResponse)
def read_me(user: CurrentUser):
    return user_response(user)


@router.patch("/me", response_model=UserResponse)
def update_me(db: DB, user: CurrentUser, body: UserUpdate):
    if "full_name" in body.model_fields_set:
        user.full_name = body.full_name or None
    if body.email and user_repo.normalize_email(body.email) != user.email:
        if user.has_password and not verify_password(
            body.current_password or "", user.hashed_password
        ):
            raise AppError("Enter your current password to change your email address.")
        if user_repo.get_by_email(db, body.email):
            raise AppError("An account with this email already exists.", 409)
        user.email = user_repo.normalize_email(body.email)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("An account with this email already exists.", 409) from exc
    return user_response(user)


@router.put("/me/preferences", response_model=Preferences)
def update_preferences(db: DB, user: CurrentUser, body: Preferences):
    user.preferences = (user.preferences or {}) | body.model_dump()
    db.commit()
    return body


@router.post("/me/password", response_model=Message)
def change_password(db: DB, user: CurrentUser, body: PasswordChange):
    """Set a new password. All sessions, including this one, have to sign in again."""
    auth_service.change_password(db, user, body.current_password, body.new_password)
    return {"message": "Password changed"}


@router.post("/me/google", response_model=UserResponse)
def connect_google(db: DB, user: CurrentUser, body: GoogleCredential):
    auth_service.connect_google(db, user, body.credential)
    return user_response(user)


@router.delete("/me", status_code=204)
def delete_account(db: DB, user: CurrentUser, body: AccountDelete) -> None:
    """Delete the account together with every paper, file and generated document."""
    if user.has_password and not verify_password(body.password or "", user.hashed_password):
        raise AppError("Your password is incorrect.", 400)
    for paper in db.scalars(select(Paper).where(Paper.user_id == user.id)).all():
        paper_service.delete(db, paper)
    db.delete(user)
    db.commit()


@router.get("/me/ai-status")
def ai_status(user: CurrentUser) -> dict:
    """Which models answer this user's requests."""
    llm = get_llm()
    return {
        "available": llm is not None,
        "provider": llm.provider.name if llm else None,
        "model": llm.provider.model if llm else None,
        "embedding_model": settings.EMBEDDING_MODEL,
        "reranker": settings.RERANKER_MODEL if settings.RERANKER_ENABLED else None,
    }
