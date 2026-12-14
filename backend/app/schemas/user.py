import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field

from app.schemas.common import Schema, ShortText, optional_text


def _fits_bcrypt(password: str) -> str:
    if len(password.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes long")
    return password


NewPassword = Annotated[str, Field(min_length=8), AfterValidator(_fits_bcrypt)]


class UserCreate(BaseModel):
    email: EmailStr
    password: NewPassword
    full_name: ShortText | None = None


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: Annotated[str, optional_text(255)] | None = None
    # Needed to change the email address, which is the sign-in name.
    current_password: str | None = None


class PasswordChange(BaseModel):
    current_password: str | None = None
    new_password: NewPassword


class AccountDelete(BaseModel):
    password: str | None = None
    confirm: Literal["DELETE"]


class Preferences(BaseModel):
    theme: Literal["light", "dark", "system"] = "system"
    default_year_from: int | None = Field(None, ge=1900, le=2100)
    stream_answers: bool = True


class UserResponse(Schema):
    id: uuid.UUID
    email: str
    full_name: str | None
    avatar: str | None
    role: str
    is_active: bool
    has_password: bool
    google_connected: bool = False
    preferences: Preferences
    created_at: datetime


class AdminUserResponse(Schema):
    id: uuid.UUID
    email: str
    full_name: str | None
    role: str
    is_active: bool
    created_at: datetime
    paper_count: int


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    role: Literal["user", "admin"] | None = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str


class RefreshRequest(BaseModel):
    refresh_token: str


class GoogleCredential(BaseModel):
    credential: str
