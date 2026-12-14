import json
from collections.abc import Iterator
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.api.endpoints.papers import SSE_HEADERS
from app.core.errors import AppError
from app.core.limiter import limiter
from app.models.chat import ChatMessage, ChatSession
from app.schemas.research import (
    ChatAnswerResponse,
    ChatHistoryResponse,
    ChatQuestion,
    ChatSessionResponse,
    RegenerateRequest,
    Rename,
)
from app.services import rag_service
from app.services.rag_service import ChatRequest, get_session, message_to_dict

router = APIRouter()


def _stream(db: DB, user_id: UUID, request: ChatRequest) -> StreamingResponse:
    # Validation errors are raised here, while a normal error response is possible.
    prepared = rag_service.prepare(db, user_id, request)

    def events() -> Iterator[str]:
        for event in rag_service.answer(user_id, prepared):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers=SSE_HEADERS)


@router.post("")
@limiter.limit("30/minute")
def ask(request: Request, db: DB, user: CurrentUser, body: ChatQuestion):
    """Ask a question; the answer arrives as server-sent events.

    Event types: `session`, `sources`, `token`, `final` (the stored message with its
    citations) and `error`.
    """
    return _stream(db, user.id, ChatRequest(**body.model_dump()))


@router.post("/ask", response_model=ChatAnswerResponse)
@limiter.limit("30/minute")
def ask_without_streaming(request: Request, db: DB, user: CurrentUser, body: ChatQuestion):
    """Ask a question and wait for the complete answer."""
    prepared = rag_service.prepare(db, user.id, ChatRequest(**body.model_dump()))
    for event in rag_service.answer(user.id, prepared):
        if event["type"] == "final":
            return event["message"]
        if event["type"] == "error":
            raise AppError(event["message"], 503)
    raise AppError("The answer could not be generated.", 503)


@router.post("/{session_id}/regenerate")
@limiter.limit("30/minute")
def regenerate(
    request: Request,
    db: DB,
    user: CurrentUser,
    session_id: UUID,
    body: RegenerateRequest,
):
    """Replace the last answer of a conversation with a new one."""
    return _stream(
        db,
        user.id,
        ChatRequest(
            question="", session_id=session_id, regenerate=True, **body.model_dump()
        ),
    )


@router.get("/history", response_model=list[ChatSessionResponse])
def conversations(db: DB, user: CurrentUser):
    return db.scalars(
        select(ChatSession)
        .where(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc().nulls_last(), ChatSession.created_at.desc())
        .limit(200)
    ).all()


@router.get("/{session_id}", response_model=ChatHistoryResponse)
def conversation(db: DB, user: CurrentUser, session_id: UUID):
    session = get_session(db, user.id, session_id)
    messages = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at)
    )
    return {"session": session, "messages": [message_to_dict(m) for m in messages]}


@router.patch("/{session_id}", response_model=ChatSessionResponse)
def rename_conversation(db: DB, user: CurrentUser, session_id: UUID, body: Rename):
    session = get_session(db, user.id, session_id)
    session.title = body.title
    db.commit()
    return session


@router.delete("/{session_id}", status_code=204)
def delete_conversation(db: DB, user: CurrentUser, session_id: UUID) -> None:
    db.delete(get_session(db, user.id, session_id))
    db.commit()
