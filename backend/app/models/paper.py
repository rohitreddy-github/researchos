import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base

# Processing states, in pipeline order.
UPLOADED = "Uploaded"
QUEUED = "Queued"
PROCESSING = "Processing"
EMBEDDING = "Embedding"
EXTRACTING = "Extracting Knowledge"
READY = "Ready"
FAILED = "Failed"
IN_PROGRESS = (QUEUED, PROCESSING, EMBEDDING, EXTRACTING)

collection_papers = Table(
    "collection_papers",
    Base.metadata,
    Column(
        "collection_id",
        UUID(as_uuid=True),
        ForeignKey("collections.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "paper_id",
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Paper(Base):
    __tablename__ = "papers"
    __table_args__ = (
        # A DOI identifies a paper, but two users may each own a copy of it.
        Index(
            "uq_papers_user_doi",
            "user_id",
            "doi",
            unique=True,
            postgresql_where=text("doi IS NOT NULL"),
        ),
        Index("ix_papers_user_created", "user_id", "created_at"),
        Index("ix_papers_user_hash", "user_id", "content_hash"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title = Column(String, nullable=False, index=True)
    # True until the title is confirmed by the user or detected from the document.
    title_is_placeholder = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    abstract = Column(Text, nullable=True)
    authors = Column(String, nullable=True)
    journal = Column(String, nullable=True)
    conference = Column(String, nullable=True)
    doi = Column(String, index=True, nullable=True)
    year = Column(Integer, index=True, nullable=True)
    keywords = Column(String, nullable=True)
    file_path = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    content_hash = Column(String(64), nullable=True)
    page_count = Column(Integer, nullable=True)
    used_ocr = Column(Boolean, nullable=False, default=False, server_default="false")
    processing_status = Column(String, default=UPLOADED)
    processing_error = Column(Text, nullable=True)
    is_favorite = Column(Boolean, default=False)
    last_read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    collections = relationship(
        "Collection", secondary=collection_papers, back_populates="papers"
    )
    chunks = relationship(
        "DocumentChunk",
        back_populates="paper",
        cascade="all, delete",
        passive_deletes=True,
    )
    tag_rows = relationship(
        "PaperTag",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def tags(self) -> list[str]:
        return sorted((row.name for row in self.tag_rows), key=str.lower)


class PaperTag(Base):
    __tablename__ = "paper_tags"
    __table_args__ = (UniqueConstraint("paper_id", "name", name="uq_paper_tag"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    paper_id = Column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(60), nullable=False, index=True)


class Collection(Base):
    __tablename__ = "collections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    papers = relationship(
        "Paper", secondary=collection_papers, back_populates="collections"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index(
            "ix_document_chunks_fts",
            text("to_tsvector('english', chunk_text)"),
            postgresql_using="gin",
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    paper_id = Column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    embedding_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    paper = relationship("Paper", back_populates="chunks")


class ProcessingJob(Base):
    """One run of the document pipeline. Kept after completion as history."""

    __tablename__ = "processing_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    paper_id = Column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # queued | running | completed | failed | cancelled (replaced by a newer job)
    status = Column(String(20), nullable=False, default="queued")
    stage = Column(String(50), nullable=True)
    progress = Column(Integer, nullable=False, default=0)
    attempts = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    chunk_count = Column(Integer, nullable=True)
    embedding_model = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)


class PaperReference(Base):
    """An entry of a paper's bibliography, linked to a library paper when we own it."""

    __tablename__ = "paper_references"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    paper_id = Column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_index = Column(Integer, nullable=False)
    raw_text = Column(Text, nullable=False)
    title = Column(Text, nullable=True)
    authors = Column(Text, nullable=True)
    year = Column(Integer, nullable=True)
    doi = Column(String, nullable=True, index=True)
    # Normalised title, used to recognise the same work cited by several papers.
    title_key = Column(String, nullable=True, index=True)
    matched_paper_id = Column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )


class ReadingEvent(Base):
    __tablename__ = "reading_events"
    __table_args__ = (Index("ix_reading_events_user_time", "user_id", "created_at"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    paper_id = Column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE"), nullable=False
    )
    seconds = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
