"""Knowledge graph, citation graph, dashboard and analytics."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import DB, CurrentUser
from app.core.cache import cached
from app.core.errors import AppError
from app.models.paper import READY
from app.repositories import paper_repo
from app.repositories.paper_repo import PaperFilter
from app.services import analytics_service, graph_service

router = APIRouter()


@router.get("/knowledge-graph")
def knowledge_graph(
    db: DB,
    user: CurrentUser,
    types: Annotated[str, Query(description="Comma-separated node types")] = (
        "author,method,dataset,topic"
    ),
    paper_id: UUID | None = None,
    collection_id: UUID | None = None,
    max_nodes: Annotated[int, Query(ge=10, le=500)] = 150,
) -> dict:
    """Papers linked through what they share."""
    kinds = [t.strip() for t in types.split(",") if t.strip()]
    if unknown := set(kinds) - set(graph_service.NODE_TYPES):
        raise AppError(f"Unknown node type: {', '.join(sorted(unknown))}", 422)
    filters = PaperFilter(
        status=READY,
        collection_id=collection_id,
        paper_ids=[paper_id] if paper_id else None,
    )

    def build() -> dict:
        papers = list(db.scalars(paper_repo.filtered(user.id, filters)))
        return graph_service.knowledge_graph(db, papers, kinds, max_nodes)

    params = {"types": kinds, "filters": vars(filters), "max": max_nodes}
    return cached(user.id, "knowledge-graph", params, build)


@router.get("/citations/graph")
def citation_graph(
    db: DB, user: CurrentUser, min_citations: Annotated[int, Query(ge=1, le=20)] = 2
) -> dict:
    """Who cites whom. `min_citations` is how many library papers must cite an outside
    work before it is shown."""
    return cached(
        user.id,
        "citation-graph",
        {"min": min_citations},
        lambda: graph_service.citation_graph(db, user.id, min_citations),
    )


@router.get("/dashboard")
def dashboard(db: DB, user: CurrentUser) -> dict:
    return analytics_service.dashboard(db, user.id)


@router.get("/analytics")
def analytics(
    db: DB, user: CurrentUser, days: Annotated[int, Query(ge=7, le=365)] = 30
) -> dict:
    return analytics_service.analytics(db, user.id, days)
