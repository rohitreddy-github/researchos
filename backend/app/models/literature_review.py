import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class LiteratureReview(Base):
    __tablename__ = "literature_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    topic = Column(String, nullable=True)
    paper_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True)
    title = Column(String(255), nullable=True)
    # pending | generating | completed | failed
    status = Column(String(50), nullable=False, default="pending")
    error = Column(Text, nullable=True)
    mode = Column(String(20), nullable=True)  # llm | evidence
    # Numbered sources; marker [n] in a section points at the entry with number n.
    citations = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    sections = relationship(
        "ReviewSection",
        back_populates="review",
        cascade="all, delete-orphan",
        order_by="ReviewSection.order_index",
    )


class ReviewSection(Base):
    __tablename__ = "review_sections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_id = Column(
        UUID(as_uuid=True),
        ForeignKey("literature_reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(255), nullable=False)
    content = Column(String, nullable=True)
    order_index = Column(Integer, nullable=False, default=0)

    review = relationship("LiteratureReview", back_populates="sections")
