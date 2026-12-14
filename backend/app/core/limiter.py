import jwt
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.security import ACCESS, decode_token


def rate_limit_key(request: Request) -> str:
    """Limit signed-in users individually and everyone else by address."""
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        try:
            return f"user:{decode_token(header[7:], ACCESS)}"
        except jwt.PyJWTError:
            pass
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(
    key_func=rate_limit_key,
    storage_uri=settings.REDIS_URL if settings.RATE_LIMIT_ENABLED else "memory://",
    in_memory_fallback_enabled=True,
    enabled=settings.RATE_LIMIT_ENABLED,
)
