from datetime import UTC, datetime, timedelta
from functools import lru_cache
from uuid import UUID

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.core.security import (
    REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.repositories import refresh_token_repo, user_repo

logger = get_logger(__name__)

# Two browser tabs may refresh at the same moment with the same token. Within this
# window that is treated as one session; later reuse means the token was stolen.
_ROTATION_GRACE = timedelta(seconds=30)
_GOOGLE_CERTS = "https://www.googleapis.com/oauth2/v3/certs"
# Checked when the account does not exist, so response time does not reveal that.
_DUMMY_HASH = get_password_hash("not-a-real-password")


def register(db: Session, email: str, password: str, full_name: str | None) -> User:
    if user_repo.get_by_email(db, email):
        raise AppError("An account with this email already exists.", 409)
    user = User(
        email=user_repo.normalize_email(email),
        hashed_password=get_password_hash(password),
        full_name=full_name,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("An account with this email already exists.", 409) from exc
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = user_repo.get_by_email(db, email)
    hashed = user.hashed_password if user else None
    if not verify_password(password, hashed or _DUMMY_HASH) or not hashed:
        raise AppError("Incorrect email or password.", 401)
    if not user.is_active:
        raise AppError("This account has been deactivated.", 403)
    return user


def issue_tokens(db: Session, user_id: UUID) -> dict[str, str]:
    refresh = create_refresh_token(str(user_id))
    expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token_repo.delete_expired(db, user_id)
    refresh_token_repo.add(db, user_id, refresh, expires_at)
    db.commit()
    return {
        "access_token": create_access_token(str(user_id)),
        "refresh_token": refresh,
        "token_type": "bearer",
    }


def rotate_refresh_token(db: Session, token: str) -> dict[str, str]:
    expired = AppError("Your session has expired. Please sign in again.", 401)
    try:
        user_id = UUID(decode_token(token, REFRESH))
    except (jwt.PyJWTError, ValueError) as exc:
        raise expired from exc

    row = refresh_token_repo.get_for_update(db, token)
    if row is None or row.user_id != user_id:
        raise expired
    now = datetime.now(UTC)
    if row.revoked:
        if row.rotated_at is None:
            raise expired
        if now - row.rotated_at > _ROTATION_GRACE:
            logger.warning(
                "Refresh token reused; ending all sessions", extra={"user_id": str(user_id)}
            )
            refresh_token_repo.revoke_all(db, user_id)
            db.commit()
            raise expired
    else:
        row.revoked, row.rotated_at = True, now

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise expired
    return issue_tokens(db, user_id)


def change_password(db: Session, user: User, current: str | None, new: str) -> None:
    if user.has_password and not verify_password(current or "", user.hashed_password):
        raise AppError("Your current password is incorrect.", 400)
    user.hashed_password = get_password_hash(new)
    refresh_token_repo.revoke_all(db, user.id)
    db.commit()


def login_with_google(db: Session, credential: str) -> User:
    claims = _verify_google_token(credential)
    user = user_repo.get_by_google_sub(db, claims["sub"])
    if user is None:
        # Never link by email automatically: addresses are not verified at sign-up, so
        # someone else may have registered this one and would keep password access.
        if user_repo.get_by_email(db, claims["email"]):
            raise AppError(
                "An account with this email already exists. Sign in with your password, "
                "then connect Google in Settings.",
                409,
            )
        user = User(
            email=user_repo.normalize_email(claims["email"]),
            full_name=claims.get("name"),
            avatar=claims.get("picture"),
            google_sub=claims["sub"],
        )
        db.add(user)
        db.commit()
    if not user.is_active:
        raise AppError("This account has been deactivated.", 403)
    return user


def connect_google(db: Session, user: User, credential: str) -> None:
    claims = _verify_google_token(credential)
    owner = user_repo.get_by_google_sub(db, claims["sub"])
    if owner is not None and owner.id != user.id:
        raise AppError("This Google account belongs to another user.", 409)
    user.google_sub = claims["sub"]
    db.commit()


@lru_cache
def _google_keys() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(_GOOGLE_CERTS, timeout=10)


def _verify_google_token(credential: str) -> dict:
    if not settings.GOOGLE_CLIENT_ID:
        raise AppError("Google sign-in is not configured on this server.", 503)
    try:
        key = _google_keys().get_signing_key_from_jwt(credential).key
        claims = jwt.decode(
            credential,
            key,
            algorithms=["RS256"],
            audience=settings.GOOGLE_CLIENT_ID,
            issuer=["https://accounts.google.com", "accounts.google.com"],
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except jwt.PyJWTError as exc:
        raise AppError("Google sign-in could not be verified.", 401) from exc
    if not claims.get("email") or not claims.get("email_verified"):
        raise AppError("Your Google account has no verified email address.", 401)
    return claims
