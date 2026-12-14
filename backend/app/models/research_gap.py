import uuid

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class GapReport(Base):
    """One run of the Research Gap Discovery Engine over a set of papers."""

    __tablename__ = "gap_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(255), nullable=False)
    # pending | running | completed | failed
    status = Column(String(20), nullable=False, default="pending")
    stage = Column(String(60), nullable=True)
    error = Column(Text, nullable=True)
    mode = Column(String(20), nullable=True)  # llm | evidence
    paper_ids = Column(JSONB, nullable=False, default=list)
    # Clusters, trends, coverage, limitation themes and contradictions.
    analysis = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    gaps = relationship(
        "ResearchGap",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ResearchGap.order_index",
    )


class ResearchGap(Base):
    __tablename__ = "research_gaps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(
        UUID(as_uuid=True),
        ForeignKey("gap_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_index = Column(Integer, nullable=False, default=0)
    gap_type = Column(String(40), nullable=False)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    reasoning = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    novelty = Column(String(10), nullable=False)  # High | Medium | Low
    novelty_score = Column(Float, nullable=False)
    paper_ids = Column(JSONB, nullable=False, default=list)
    # [{paper_id, title, page, text}]
    evidence = Column(JSONB, nullable=False, default=list)

    report = relationship("GapReport", back_populates="gaps")
    questions = relationship(
        "ResearchQuestion",
        back_populates="gap",
        cascade="all, delete-orphan",
        order_by="ResearchQuestion.order_index",
    )


class ResearchQuestion(Base):
    __tablename__ = "research_questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    gap_id = Column(
        UUID(as_uuid=True),
        ForeignKey("research_gaps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_index = Column(Integer, nullable=False, default=0)
    question = Column(Text, nullable=False)
    motivation = Column(Text, nullable=False)
    novelty = Column(String(10), nullable=False)
    feasibility = Column(Text, nullable=False)
    expected_impact = Column(Text, nullable=False)

    gap = relationship("ResearchGap", back_populates="questions")
