from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DB, CurrentUser
from app.api.endpoints.users import user_response
from app.core.config import settings
from app.core.limiter import limiter
from app.repositories import refresh_token_repo
from app.schemas.common import Message
from app.schemas.user import (
    GoogleCredential,
    RefreshRequest,
    Token,
    UserCreate,
    UserResponse,
)
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
@limiter.limit("5/minute")
def register(request: Request, db: DB, body: UserCreate):
    """Create an account with an email address and a password."""
    user = auth_service.register(db, body.email, body.password, body.full_name)
    return user_response(user)


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login(request: Request, db: DB, form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """Sign in. `username` is the email address."""
    user = auth_service.authenticate(db, form.username, form.password)
    return auth_service.issue_tokens(db, user.id)


@router.get("/providers")
def providers() -> dict[str, str | None]:
    """What the sign-in page has to offer. A Google client id is not a secret."""
    return {"google_client_id": settings.GOOGLE_CLIENT_ID or None}


@router.post("/google", response_model=Token)
@limiter.limit("10/minute")
def google_login(request: Request, db: DB, body: GoogleCredential):
    """Sign in with the ID token returned by Google Identity Services."""
    user = auth_service.login_with_google(db, body.credential)
    return auth_service.issue_tokens(db, user.id)


@router.post("/refresh", response_model=Token)
@limiter.limit("30/minute")
def refresh(request: Request, db: DB, body: RefreshRequest):
    """Exchange a refresh token for a new pair. The old token stops working."""
    return auth_service.rotate_refresh_token(db, body.refresh_token)


@router.post("/logout", response_model=Message)
def logout(db: DB, user: CurrentUser, body: RefreshRequest):
    refresh_token_repo.revoke(db, user.id, body.refresh_token)
    db.commit()
    return {"message": "Signed out"}


@router.post("/logout-all", response_model=Message)
def logout_everywhere(db: DB, user: CurrentUser):
    """End every session of this account."""
    refresh_token_repo.revoke_all(db, user.id)
    db.commit()
    return {"message": "Signed out on all devices"}
