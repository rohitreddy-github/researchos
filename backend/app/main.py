import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.ai.embeddings import load_models
from app.api.deps import DB
from app.api.middleware import RequestContextMiddleware
from app.api.router import api_router
from app.core.config import DEFAULT_SECRET_KEY, settings
from app.core.errors import register_error_handlers
from app.core.limiter import limiter
from app.core.logging import configure_logging, get_logger
from app.core.metrics import register_platform_collector
from app.services.analytics_service import service_health

logger = get_logger(__name__)


def _warm_up() -> None:
    try:
        load_models()
    except Exception as exc:
        logger.warning("Search models could not be loaded yet", extra={"error": str(exc)})


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging(settings.LOG_LEVEL)
    register_platform_collector()
    logger.info(
        "API started",
        extra={"environment": settings.ENVIRONMENT, "version": settings.VERSION},
    )
    if settings.SECRET_KEY == DEFAULT_SECRET_KEY:
        logger.warning(
            "SECRET_KEY is the public default: set your own before others can "
            "reach this server"
        )
    if settings.ENVIRONMENT != "testing":
        # In the background, so the API answers right away.
        threading.Thread(target=_warm_up, name="warm-up", daemon=True).start()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.PROJECT_NAME} API",
        version=settings.VERSION,
        description=(
            "Upload research papers, search and question them with citations, compare "
            "them, draft literature reviews and discover research gaps."
        ),
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["Content-Disposition", "X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/health", tags=["System"])
    def health() -> dict[str, str]:
        """Liveness: the process is up."""
        return {"status": "ok", "version": settings.VERSION}

    @app.get("/health/ready", tags=["System"])
    def ready(db: DB) -> JSONResponse:
        """Readiness: the services the API depends on can be reached."""
        checks = service_health(db)
        ok = all(value == "ok" for value in checks.values())
        return JSONResponse(
            {"status": "ok" if ok else "degraded", "checks": checks},
            status_code=200 if ok else 503,
        )

    @app.get("/metrics", tags=["System"], include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
