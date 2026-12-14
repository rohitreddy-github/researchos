from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import ACCESS, decode_token
from app.db.session import SessionLocal
from app.models.user import ROLE_ADMIN, User

_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False
)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DB = Annotated[Session, Depends(get_db)]


def get_current_user(db: DB, token: Annotated[str | None, Depends(_oauth2)]) -> User:
    if not token:
        raise AppError("Please sign in to continue.", 401)
    try:
        user_id = UUID(decode_token(token, ACCESS))
    except (jwt.PyJWTError, ValueError) as exc:
        raise AppError("Your session has expired. Please sign in again.", 401) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("This account is not available.", 401)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_admin(user: CurrentUser) -> User:
    if user.role != ROLE_ADMIN:
        raise AppError("Administrator access is required.", 403)
    return user


AdminUser = Annotated[User, Depends(get_admin)]
