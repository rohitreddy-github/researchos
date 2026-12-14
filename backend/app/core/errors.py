"""Standard error envelope returned by every endpoint.

    {"success": false,
     "error": {"code": "NOT_FOUND", "message": "...", "request_id": "..."},
     "detail": "..."}

``detail`` repeats the message so clients written against FastAPI's default shape keep
working.
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app.core.logging import get_logger, request_id_var

logger = get_logger(__name__)

_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    503: "SERVICE_UNAVAILABLE",
}


class AppError(Exception):
    """An expected failure that is safe to show to the user."""

    def __init__(self, message: str, status_code: int = 400, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code or _CODES.get(status_code, "ERROR")


class NotFoundError(AppError):
    def __init__(self, what: str):
        super().__init__(f"{what} not found", 404)


def error_response(
    status_code: int,
    message: str,
    code: str | None = None,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, Any] = {
        "code": code or _CODES.get(status_code, "ERROR"),
        "message": message,
        "request_id": request_id_var.get(),
    }
    if details is not None:
        error["details"] = details
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": error, "detail": message},
        headers=headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    from app.services.analytics_service import record_error

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status_code, exc.message, exc.code)

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return error_response(exc.status_code, str(exc.detail), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": ".".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
            for e in exc.errors()
        ]
        first = details[0] if details else {"field": "", "message": "Invalid request"}
        message = first["message"].removeprefix("Value error, ")
        if first["field"]:
            message = f"{first['field']}: {message}"
        return error_response(422, message, details=details)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limited(_: Request, exc: RateLimitExceeded) -> JSONResponse:
        return error_response(
            429, f"Too many requests. Limit: {exc.detail}. Please try again shortly."
        )

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled error",
            extra={"path": request.url.path, "method": request.method},
            exc_info=exc,
        )
        await run_in_threadpool(
            record_error,
            request.url.path,
            request.method,
            request_id_var.get(),
            type(exc).__name__,
        )
        return error_response(
            500,
            "Something went wrong on our side. Please try again.",
            code="INTERNAL_ERROR",
        )
