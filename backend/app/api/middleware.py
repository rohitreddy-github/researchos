import re
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import get_logger, request_id_var
from app.core.metrics import HTTP_LATENCY, HTTP_REQUESTS

logger = get_logger("app.access")

_QUIET = {"/health", "/health/ready", "/metrics"}
_SAFE_ID = re.compile(r"[\w\-.]{1,64}")


def _route_template(path: str, route: object) -> str:
    """The route, not the URL, so that ids do not create endless time series.

    A route only knows its path within its own router, so the part before it is taken
    from the URL.
    """
    template = getattr(route, "path", None)
    if template is None:
        return "unmatched"
    own = template.split("/")[1:]
    segments = path.split("/")
    return "/".join(segments[: len(segments) - len(own)] + own)


class RequestContextMiddleware:
    """Gives every request an id, a log line, metrics and security headers."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        supplied = dict(scope["headers"]).get(b"x-request-id", b"").decode("latin-1")
        request_id = supplied if _SAFE_ID.fullmatch(supplied) else uuid.uuid4().hex
        # Not reset afterwards: the handler for unexpected errors runs further out.
        request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500

        async def send_with_headers(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Referrer-Policy", "no-referrer")
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            self._record(scope, status, time.perf_counter() - started)

    @staticmethod
    def _record(scope: Scope, status: int, seconds: float) -> None:
        path = scope["path"]
        if path in _QUIET:
            return
        route = _route_template(path, scope.get("route"))
        HTTP_REQUESTS.labels(scope["method"], route, str(status)).inc()
        HTTP_LATENCY.labels(scope["method"], route).observe(seconds)
        logger.info(
            "request",
            extra={
                "method": scope["method"],
                "path": path,
                "status": status,
                "duration_ms": round(seconds * 1000, 1),
            },
        )
