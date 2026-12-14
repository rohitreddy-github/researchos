"""Structured knowledge extracted from papers.

Every row records the page and the sentence it came from, so anything built on top of
it (comparisons, research gaps) can show its evidence.
"""

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declared_attr
from sqlalchemy.sql import func

from app.db.base_class import Base


class _KnowledgeMixin:
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page = Column(Integer, nullable=True)
    evidence = Column(Text, nullable=True)

    @declared_attr
    def paper_id(cls):
        return Column(
            UUID(as_uuid=True),
            ForeignKey("papers.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )


class PaperEntity(_KnowledgeMixin, Base):
    __tablename__ = "paper_entities"
    name = Column(String(255), nullable=False)
    label = Column(String(100), nullable=False)  # e.g. ORG, TASK, MODEL, CONCEPT


class PaperMethod(_KnowledgeMixin, Base):
    __tablename__ = "paper_methods"
    name = Column(String(255), nullable=False, index=True)
    description = Column(String, nullable=True)


class PaperDataset(_KnowledgeMixin, Base):
    __tablename__ = "paper_datasets"
    name = Column(String(255), nullable=False, index=True)
    description = Column(String, nullable=True)


class PaperMetric(_KnowledgeMixin, Base):
    __tablename__ = "paper_metrics"
    name = Column(String(255), nullable=False, index=True)
    value = Column(String(255), nullable=True)


class PaperContribution(_KnowledgeMixin, Base):
    __tablename__ = "paper_contributions"
    description = Column(String, nullable=False)


class PaperLimitation(_KnowledgeMixin, Base):
    __tablename__ = "paper_limitations"
    description = Column(String, nullable=False)


class PaperFutureWork(_KnowledgeMixin, Base):
    __tablename__ = "paper_future_work"
    description = Column(String, nullable=False)


class PaperClaim(_KnowledgeMixin, Base):
    """A comparative finding: ``winner`` was reported to beat ``loser``."""

    __tablename__ = "paper_claims"
    winner = Column(String(255), nullable=False, index=True)
    loser = Column(String(255), nullable=False, index=True)


class PaperProfile(Base):
    """One-per-paper narrative fields."""

    __tablename__ = "paper_profiles"

    paper_id = Column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE"), primary_key=True
    )
    summary = Column(Text, nullable=True)
    problem = Column(Text, nullable=True)
    objective = Column(Text, nullable=True)
    methodology = Column(Text, nullable=True)
    architecture = Column(Text, nullable=True)
    results = Column(Text, nullable=True)
    # "llm" or "evidence" (sentences quoted from the paper, no model involved)
    extraction_mode = Column(String(20), nullable=False, default="evidence")
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
