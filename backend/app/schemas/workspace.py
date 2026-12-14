import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.common import Schema, ShortText, Title, optional_text

ItemType = Literal["paper", "note", "review", "gap", "question", "chat", "comparison"]
NoteKind = Literal["note", "highlight", "idea", "hypothesis"]
LongText = Annotated[str, optional_text(5000)]


class ProjectCreate(BaseModel):
    title: ShortText
    description: LongText | None = None


class ProjectUpdate(BaseModel):
    title: ShortText | None = None
    description: LongText | None = None
    status: Literal["active", "archived"] | None = None


class ProjectItemCreate(BaseModel):
    item_type: ItemType
    item_id: uuid.UUID


class ProjectItemResponse(BaseModel):
    id: uuid.UUID
    item_type: ItemType
    item_id: uuid.UUID
    title: str
    link_id: uuid.UUID  # what to open: a research question opens its gap


class TaskCreate(BaseModel):
    title: Title


class TaskUpdate(BaseModel):
    title: Title | None = None
    done: bool | None = None


class TaskResponse(Schema):
    id: uuid.UUID
    title: str
    done: bool
    created_at: datetime


class ProjectSummary(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime | None
    item_count: int
    task_count: int
    tasks_done: int


class ProjectDetail(ProjectSummary):
    items: list[ProjectItemResponse]
    tasks: list[TaskResponse]


class NoteLink(BaseModel):
    type: Literal["paper", "dataset", "gap", "review", "chat"]
    id: str = Field(max_length=255)
    label: str = Field(max_length=500)


class NoteCreate(BaseModel):
    title: ShortText
    content: str = Field("", max_length=200_000)
    kind: NoteKind = "note"
    paper_id: uuid.UUID | None = None
    page: int | None = Field(None, ge=1)
    links: list[NoteLink] = Field(default_factory=list, max_length=50)


class NoteUpdate(BaseModel):
    title: ShortText | None = None
    content: str | None = Field(None, max_length=200_000)
    kind: NoteKind | None = None
    paper_id: uuid.UUID | None = None
    page: int | None = Field(None, ge=1)
    links: list[NoteLink] | None = Field(None, max_length=50)


class NoteResponse(Schema):
    id: uuid.UUID
    title: str
    content: str
    kind: str
    paper_id: uuid.UUID | None
    page: int | None
    links: list[NoteLink]
    created_at: datetime
    updated_at: datetime | None


class BookmarkCreate(BaseModel):
    paper_id: uuid.UUID
    page: int | None = Field(None, ge=1)
    label: ShortText | None = None


class BookmarkResponse(BaseModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    paper_title: str
    page: int | None
    label: str | None
    created_at: datetime


class ReadingListCreate(BaseModel):
    paper_id: uuid.UUID


class ReadingListUpdate(BaseModel):
    status: Literal["to_read", "reading", "done"]


class ReadingListResponse(BaseModel):
    id: uuid.UUID
    paper_id: uuid.UUID
    paper_title: str
    paper_authors: str | None
    paper_year: int | None
    status: str
    created_at: datetime


class WorkspaceResponse(BaseModel):
    projects: list[ProjectSummary]
    notes: list[NoteResponse]
    bookmarks: list[BookmarkResponse]
    reading_list: list[ReadingListResponse]
