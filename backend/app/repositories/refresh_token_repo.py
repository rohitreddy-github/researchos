import hashlib
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.token import RefreshToken


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def add(db: Session, user_id: UUID, token: str, expires_at: datetime) -> None:
    db.add(RefreshToken(user_id=user_id, token=_digest(token), expires_at=expires_at))


def get_for_update(db: Session, token: str) -> RefreshToken | None:
    """Lock the row, so two requests cannot rotate the same token at once."""
    return db.scalar(
        select(RefreshToken).where(RefreshToken.token == _digest(token)).with_for_update()
    )


def revoke(db: Session, user_id: UUID, token: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token == _digest(token), RefreshToken.user_id == user_id)
        .values(revoked=True, rotated_at=None)
    )


def revoke_all(db: Session, user_id: UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id)
        .values(revoked=True, rotated_at=None)
    )


def delete_expired(db: Session, user_id: UUID) -> None:
    db.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id, RefreshToken.expires_at < datetime.now(UTC)
        )
    )
