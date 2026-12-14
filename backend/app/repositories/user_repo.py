from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(
        select(User)
        .where(func.lower(User.email) == normalize_email(email))
        .order_by(User.created_at)
        .limit(1)
    )


def get_by_google_sub(db: Session, sub: str) -> User | None:
    return db.scalar(select(User).where(User.google_sub == sub))
