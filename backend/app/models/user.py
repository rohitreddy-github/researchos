import uuid

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from app.db.base_class import Base

ROLE_USER = "user"
ROLE_ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    # Null for accounts that only sign in with Google.
    hashed_password = Column(String, nullable=True)
    google_sub = Column(String, unique=True, nullable=True)
    full_name = Column(String, nullable=True)
    avatar = Column(String, nullable=True)
    role = Column(String(20), nullable=False, default=ROLE_USER, server_default="user")
    preferences = Column(JSONB, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def has_password(self) -> bool:
        return self.hashed_password is not None
