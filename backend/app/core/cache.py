"""Small JSON cache on Redis.

Keys are scoped to a user and to that user's library version, so one ``invalidate_user``
call drops everything derived from the library. A cache failure is never fatal: the
caller just computes the value again.
"""

import hashlib
import json
from collections.abc import Callable
from functools import lru_cache
from typing import Any

import redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_redis() -> redis.Redis:
    return redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_timeout=2,
        socket_connect_timeout=2,
    )


def _version_key(user_id: Any) -> str:
    return f"library-version:{user_id}"


def cached(
    user_id: Any,
    namespace: str,
    params: Any,
    compute: Callable[[], Any],
    ttl: int | None = None,
) -> Any:
    """Return the cached JSON value for these parameters, computing it on a miss."""
    if not settings.CACHE_ENABLED:
        return compute()
    key = None
    try:
        client = get_redis()
        version = client.get(_version_key(user_id)) or "0"
        raw = json.dumps(params, sort_keys=True, default=str)
        digest = hashlib.sha256(raw.encode()).hexdigest()[:32]
        key = f"cache:{namespace}:{user_id}:{version}:{digest}"
        hit = client.get(key)
        if hit is not None:
            return json.loads(hit)
    except redis.RedisError as exc:
        logger.warning("Cache read failed", extra={"error": str(exc)})
        key = None

    value = compute()
    if key is not None:
        try:
            client.set(
                key, json.dumps(value, default=str), ex=ttl or settings.CACHE_TTL_SECONDS
            )
        except redis.RedisError as exc:
            logger.warning("Cache write failed", extra={"error": str(exc)})
    return value


def invalidate_user(user_id: Any) -> None:
    if not settings.CACHE_ENABLED:
        return
    try:
        get_redis().incr(_version_key(user_id))
    except redis.RedisError as exc:
        logger.warning("Cache invalidation failed", extra={"error": str(exc)})
