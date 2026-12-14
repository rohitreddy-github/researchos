from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Registers every table. Relations between them cannot be resolved otherwise, and the worker
# imports fewer models by itself than the API does.
import app.db.base  # noqa: F401
from app.core.config import settings

engine = create_engine(
    settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=20
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """A session for code that runs outside a request (workers, streams, the CLI)."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
