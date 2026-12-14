"""Imports every model so that ``Base.metadata`` is complete."""

from app.db.base_class import Base
from app.models import (  # noqa: F401
    chat,
    compare,
    knowledge,
    literature_review,
    paper,
    research_gap,
    search,
    token,
    usage,
    user,
    workspace,
)

__all__ = ["Base"]
