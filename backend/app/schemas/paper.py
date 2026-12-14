import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import Schema, ShortText, Title, optional_text

Text255 = Annotated[str, optional_text(255)]


class PaperUpdate(BaseModel):
    title: Title | None = None
    abstract: Annotated[str, optional_text(20000)] | None = None
    authors: Annotated[str, optional_text(4000)] | None = None
    journal: Text255 | None = None
    conference: Text255 | None = None
    doi: Text255 | None = None
    year: int | None = Field(None, ge=1500)
    keywords: Annotated[str, optional_text(2000)] | None = None
    is_favorite: bool | None = None
    tags: list[str] | None = None

    @field_validator("year")
    @classmethod
    def _not_in_the_future(cls, value: int | None) -> int | None:
        if value is not None and value > datetime.now(UTC).year + 1:
            raise ValueError("Year is in the future")
        return value

    def changes(self) -> dict[str, Any]:
        """Fields that were sent; an empty string or null clears an optional field."""
        values = self.model_dump(exclude_unset=True)
        for name in ("title", "is_favorite", "tags"):  # these cannot be cleared
            if values.get(name, ...) is None:
                del values[name]
        return {k: (None if v == "" else v) for k, v in values.items()}


class PaperResponse(Schema):
    id: uuid.UUID
    title: str
    abstract: str | None
    authors: str | None
    journal: str | None
    conference: str | None
    doi: str | None
    year: int | None
    keywords: str | None
    tags: list[str]
    is_favorite: bool
    processing_status: str
    processing_error: str | None
    file_size: int | None
    page_count: int | None
    used_ocr: bool
    last_read_at: datetime | None
    created_at: datetime
    updated_at: datetime | None


class PaperDetail(PaperResponse):
    collections: list["CollectionRef"]


class CollectionRef(Schema):
    id: uuid.UUID
    name: str


class CollectionCreate(BaseModel):
    name: ShortText
    description: Annotated[str, optional_text(2000)] | None = None


class CollectionUpdate(BaseModel):
    name: ShortText | None = None
    description: Annotated[str, optional_text(2000)] | None = None


class CollectionResponse(Schema):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    paper_count: int


class PaperIds(BaseModel):
    paper_ids: list[uuid.UUID] = Field(min_length=1, max_length=200)


class PaperIdRequest(BaseModel):
    paper_id: uuid.UUID


class ReadingEventCreate(BaseModel):
    # The client reports while a paper is open, so one event covers a short interval.
    seconds: int = Field(ge=1, le=900)


class ProcessingJobResponse(BaseModel):
    paper_id: uuid.UUID
    title: str
    status: str
    error: str | None
    job_id: uuid.UUID
    stage: str | None
    progress: int
    attempts: int
    chunk_count: int | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class KnowledgeItem(Schema):
    id: uuid.UUID
    page: int | None
    evidence: str | None


class EntityItem(KnowledgeItem):
    name: str
    label: str


class NamedItem(KnowledgeItem):
    name: str
    description: str | None


class MetricItem(KnowledgeItem):
    name: str
    value: str | None


class StatementItem(KnowledgeItem):
    description: str


class ClaimItem(KnowledgeItem):
    winner: str
    loser: str


class ProfileResponse(Schema):
    summary: str | None
    problem: str | None
    objective: str | None
    methodology: str | None
    architecture: str | None
    results: str | None
    extraction_mode: str


class KnowledgeResponse(Schema):
    profile: ProfileResponse | None
    entities: list[EntityItem]
    methods: list[NamedItem]
    datasets: list[NamedItem]
    metrics: list[MetricItem]
    contributions: list[StatementItem]
    limitations: list[StatementItem]
    future_work: list[StatementItem]
    claims: list[ClaimItem]
