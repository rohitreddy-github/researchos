"""Search, chat, comparison, literature review and gap analysis."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.repositories.paper_repo import PaperFilter
from app.schemas.common import Query, Question, Schema, ShortText, Title


class Filters(BaseModel):
    year_from: int | None = None
    year_to: int | None = None
    author: str | None = None
    venue: str | None = None
    topic: str | None = None
    tag: str | None = None
    collection_id: uuid.UUID | None = None
    favorite: bool | None = None

    def to_filter(self) -> PaperFilter:
        values = {k: v for k, v in self.model_dump().items() if v not in (None, "")}
        return PaperFilter(**values)


class SearchRequest(BaseModel):
    query: Query
    filters: Filters = Filters()
    limit: int = Field(10, ge=1, le=50)
    offset: int = Field(0, ge=0)


class SearchMatch(BaseModel):
    chunk_id: uuid.UUID
    page: int | None
    section: str | None
    text: str
    semantic: float
    keyword: float


class SearchResult(BaseModel):
    paper_id: uuid.UUID
    title: str
    authors: str | None
    year: int | None
    venue: str | None
    tags: list[str]
    is_favorite: bool
    score: float
    matches: list[SearchMatch]


class SearchResponse(BaseModel):
    query: str
    total: int
    terms: list[str]
    took_ms: int
    results: list[SearchResult]


class RelatedPaper(BaseModel):
    paper_id: uuid.UUID
    title: str
    authors: str | None
    year: int | None
    similarity: float
    score: float
    shared: dict[str, list[str]]


class SearchHistoryItem(Schema):
    id: uuid.UUID
    query: str
    result_count: int | None
    created_at: datetime


class SavedSearchCreate(BaseModel):
    name: ShortText
    query: Query
    filters: Filters = Filters()


class SavedSearchResponse(Schema):
    id: uuid.UUID
    name: str
    query: str
    filters: dict[str, Any] | None
    created_at: datetime


class ChatQuestion(BaseModel):
    question: Question
    session_id: uuid.UUID | None = None
    paper_ids: list[uuid.UUID] | None = Field(None, max_length=200)
    collection_id: uuid.UUID | None = None


class RegenerateRequest(BaseModel):
    paper_ids: list[uuid.UUID] | None = Field(None, max_length=200)
    collection_id: uuid.UUID | None = None


class ChatSessionResponse(Schema):
    id: uuid.UUID
    title: str | None
    created_at: datetime
    updated_at: datetime | None


class Rename(BaseModel):
    title: ShortText


class ChatMessageResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    role: str
    content: str
    citations: list[dict[str, Any]]
    confidence: float | None
    mode: str | None
    created_at: datetime


class ChatAnswerResponse(ChatMessageResponse):
    suggestions: list[str]


class ChatHistoryResponse(BaseModel):
    session: ChatSessionResponse
    messages: list[ChatMessageResponse]


class ComparisonCreate(BaseModel):
    paper_ids: list[uuid.UUID] = Field(min_length=2, max_length=6)
    name: ShortText | None = None


class ComparisonSummary(Schema):
    id: uuid.UUID
    name: str | None
    summary: str | None
    created_at: datetime


class ComparisonResponse(ComparisonSummary):
    data: dict[str, Any]


class ReviewCreate(BaseModel):
    topic: Title | None = None
    paper_ids: list[uuid.UUID] | None = Field(None, max_length=30)


class ReviewUpdate(BaseModel):
    title: ShortText


class SectionUpdate(BaseModel):
    content: str = Field(max_length=100_000)


class ReviewSectionResponse(Schema):
    id: uuid.UUID
    title: str
    content: str | None
    order_index: int


class ReviewSummary(Schema):
    id: uuid.UUID
    topic: str | None
    title: str | None
    status: str
    error: str | None
    mode: str | None
    created_at: datetime
    updated_at: datetime


class ReviewResponse(ReviewSummary):
    paper_ids: list[uuid.UUID] | None
    citations: list[dict[str, Any]] | None
    sections: list[ReviewSectionResponse]


class GapAnalysisRequest(BaseModel):
    title: ShortText | None = None
    paper_ids: list[uuid.UUID] | None = Field(None, max_length=300)
    filters: Filters = Filters()


class ResearchQuestionResponse(Schema):
    id: uuid.UUID
    question: str
    motivation: str
    novelty: Literal["High", "Medium", "Low"]
    feasibility: str
    expected_impact: str


class ResearchGapResponse(Schema):
    id: uuid.UUID
    report_id: uuid.UUID
    gap_type: str
    title: str
    description: str
    reasoning: str
    confidence: float
    novelty: str
    novelty_score: float
    paper_ids: list[uuid.UUID]
    evidence: list[dict[str, Any]]
    questions: list[ResearchQuestionResponse]


class GapReportSummary(Schema):
    id: uuid.UUID
    title: str
    status: str
    stage: str | None
    error: str | None
    mode: str | None
    created_at: datetime
    completed_at: datetime | None


class GapReportResponse(GapReportSummary):
    paper_ids: list[uuid.UUID]
    analysis: dict[str, Any] | None
    gaps: list[ResearchGapResponse]
