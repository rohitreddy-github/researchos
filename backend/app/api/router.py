from fastapi import APIRouter

from app.api.endpoints import (
    admin,
    auth,
    chat,
    collections,
    compare,
    insights,
    literature_review,
    papers,
    research_gap,
    search,
    users,
    workspace,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(papers.router, prefix="/papers", tags=["Papers"])
api_router.include_router(collections.router, prefix="/collections", tags=["Collections"])
api_router.include_router(search.router, prefix="/search", tags=["Search"])
api_router.include_router(chat.router, prefix="/chat", tags=["AI assistant"])
api_router.include_router(compare.router, prefix="/compare", tags=["Comparison"])
api_router.include_router(
    literature_review.router, prefix="/literature-review", tags=["Literature review"]
)
api_router.include_router(
    research_gap.router, prefix="/research-gap", tags=["Research gaps"]
)
api_router.include_router(workspace.router, tags=["Workspace"])
api_router.include_router(insights.router, tags=["Insights"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
