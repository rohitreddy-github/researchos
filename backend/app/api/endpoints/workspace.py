"""Projects, notes, bookmarks and the reading list."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import DB, CurrentUser
from app.models.workspace import (
    Bookmark,
    Note,
    ProjectItem,
    ProjectTask,
    ReadingListItem,
    ResearchProject,
)
from app.repositories import paper_repo
from app.schemas.workspace import (
    BookmarkCreate,
    BookmarkResponse,
    NoteCreate,
    NoteKind,
    NoteResponse,
    NoteUpdate,
    ProjectCreate,
    ProjectDetail,
    ProjectItemCreate,
    ProjectSummary,
    ProjectUpdate,
    ReadingListCreate,
    ReadingListResponse,
    ReadingListUpdate,
    TaskCreate,
    TaskResponse,
    TaskUpdate,
    WorkspaceResponse,
)
from app.services import workspace_service as service

router = APIRouter()


@router.get("/workspace", response_model=WorkspaceResponse)
def workspace(db: DB, user: CurrentUser):
    """Everything the workspace page shows first."""
    return {
        "projects": service.list_projects(db, user.id),
        "notes": service.list_notes(db, user.id, limit=20),
        "bookmarks": service.list_bookmarks(db, user.id)[:20],
        "reading_list": service.list_reading(db, user.id),
    }


# --- Projects --------------------------------------------------------------------------


def _project(db, user, project_id: UUID) -> ResearchProject:
    return service.owned(db, ResearchProject, user.id, project_id, "Project")


@router.get("/projects", response_model=list[ProjectSummary])
def list_projects(db: DB, user: CurrentUser):
    return service.list_projects(db, user.id)


@router.post("/projects", response_model=ProjectDetail, status_code=201)
def create_project(db: DB, user: CurrentUser, body: ProjectCreate):
    project = ResearchProject(user_id=user.id, **body.model_dump())
    db.add(project)
    db.commit()
    return service.project_detail(db, project)


@router.get("/projects/{project_id}", response_model=ProjectDetail)
def get_project(db: DB, user: CurrentUser, project_id: UUID):
    return service.project_detail(db, _project(db, user, project_id))


@router.patch("/projects/{project_id}", response_model=ProjectDetail)
def update_project(db: DB, user: CurrentUser, project_id: UUID, body: ProjectUpdate):
    project = _project(db, user, project_id)
    for name, value in body.model_dump(exclude_unset=True).items():
        if value is not None or name == "description":
            setattr(project, name, value)
    db.commit()
    return service.project_detail(db, project)


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(db: DB, user: CurrentUser, project_id: UUID) -> None:
    """Delete the project. The papers and notes attached to it are kept."""
    db.delete(_project(db, user, project_id))
    db.commit()


@router.post("/projects/{project_id}/items", response_model=ProjectDetail, status_code=201)
def attach_item(db: DB, user: CurrentUser, project_id: UUID, body: ProjectItemCreate):
    project = _project(db, user, project_id)
    service.attach(db, project, body.item_type, body.item_id)
    return service.project_detail(db, project)


@router.delete("/projects/{project_id}/items/{item_id}", status_code=204)
def detach_item(db: DB, user: CurrentUser, project_id: UUID, item_id: UUID) -> None:
    project = _project(db, user, project_id)
    db.delete(service.project_child(db, project, ProjectItem, item_id, "Item"))
    db.commit()


@router.post("/projects/{project_id}/tasks", response_model=TaskResponse, status_code=201)
def add_task(db: DB, user: CurrentUser, project_id: UUID, body: TaskCreate):
    task = ProjectTask(project_id=_project(db, user, project_id).id, title=body.title)
    db.add(task)
    db.commit()
    return task


@router.patch("/projects/{project_id}/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    db: DB, user: CurrentUser, project_id: UUID, task_id: UUID, body: TaskUpdate
):
    project = _project(db, user, project_id)
    task = service.project_child(db, project, ProjectTask, task_id, "Task")
    for name, value in body.model_dump(exclude_none=True).items():
        setattr(task, name, value)
    db.commit()
    return task


@router.delete("/projects/{project_id}/tasks/{task_id}", status_code=204)
def delete_task(db: DB, user: CurrentUser, project_id: UUID, task_id: UUID) -> None:
    project = _project(db, user, project_id)
    db.delete(service.project_child(db, project, ProjectTask, task_id, "Task"))
    db.commit()


# --- Notes -----------------------------------------------------------------------------


@router.get("/notes", response_model=list[NoteResponse])
def list_notes(
    db: DB,
    user: CurrentUser,
    paper_id: UUID | None = None,
    kind: NoteKind | None = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
):
    return service.list_notes(db, user.id, paper_id, kind, q)


@router.post("/notes", response_model=NoteResponse, status_code=201)
def create_note(db: DB, user: CurrentUser, body: NoteCreate):
    if body.paper_id:
        paper_repo.get(db, user.id, body.paper_id)
    note = Note(user_id=user.id, **body.model_dump())
    db.add(note)
    db.commit()
    return note


@router.get("/notes/{note_id}", response_model=NoteResponse)
def get_note(db: DB, user: CurrentUser, note_id: UUID):
    return service.owned(db, Note, user.id, note_id, "Note")


@router.patch("/notes/{note_id}", response_model=NoteResponse)
def update_note(db: DB, user: CurrentUser, note_id: UUID, body: NoteUpdate):
    note = service.owned(db, Note, user.id, note_id, "Note")
    if body.paper_id:
        paper_repo.get(db, user.id, body.paper_id)
    for name, value in body.model_dump(exclude_unset=True).items():
        if value is not None or name in ("paper_id", "page"):
            setattr(note, name, value)
    db.commit()
    return note


@router.delete("/notes/{note_id}", status_code=204)
def delete_note(db: DB, user: CurrentUser, note_id: UUID) -> None:
    db.delete(service.owned(db, Note, user.id, note_id, "Note"))
    db.commit()


# --- Bookmarks -------------------------------------------------------------------------


@router.get("/bookmarks", response_model=list[BookmarkResponse])
def list_bookmarks(db: DB, user: CurrentUser, paper_id: UUID | None = None):
    return service.list_bookmarks(db, user.id, paper_id)


@router.post("/bookmarks", response_model=BookmarkResponse, status_code=201)
def create_bookmark(db: DB, user: CurrentUser, body: BookmarkCreate):
    paper = paper_repo.get(db, user.id, body.paper_id)
    bookmark = Bookmark(user_id=user.id, **body.model_dump())
    db.add(bookmark)
    db.commit()
    return service.bookmark_dict(bookmark, paper.title)


@router.delete("/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark(db: DB, user: CurrentUser, bookmark_id: UUID) -> None:
    db.delete(service.owned(db, Bookmark, user.id, bookmark_id, "Bookmark"))
    db.commit()


# --- Reading list ----------------------------------------------------------------------


@router.get("/reading-list", response_model=list[ReadingListResponse])
def reading_list(db: DB, user: CurrentUser):
    return service.list_reading(db, user.id)


@router.post("/reading-list", response_model=ReadingListResponse, status_code=201)
def add_to_reading_list(db: DB, user: CurrentUser, body: ReadingListCreate):
    paper = paper_repo.get(db, user.id, body.paper_id)
    return service.add_to_reading_list(db, user.id, paper)


@router.patch("/reading-list/{item_id}", response_model=ReadingListResponse)
def update_reading_item(db: DB, user: CurrentUser, item_id: UUID, body: ReadingListUpdate):
    item = service.owned(db, ReadingListItem, user.id, item_id, "Reading list entry")
    item.status = body.status
    db.commit()
    return service.reading_dict(item, paper_repo.get(db, user.id, item.paper_id))


@router.delete("/reading-list/{item_id}", status_code=204)
def remove_reading_item(db: DB, user: CurrentUser, item_id: UUID) -> None:
    db.delete(service.owned(db, ReadingListItem, user.id, item_id, "Reading list entry"))
    db.commit()
