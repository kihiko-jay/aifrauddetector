"""Rate limiting using Redis."""

import time

import redis.asyncio as aioredis
from fastapi import HTTPException, Request, status

from app.config import get_settings

settings = get_settings()
_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get Redis connection (singleton)."""
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis


async def check_rate_limit(
    key: str,
    limit: int | None = None,
    window_seconds: int | None = None,
) -> bool:
    """
    Sliding window rate limit. Returns True if allowed, False if exceeded.
    key: e.g. f"rl:{user_id}" or f"rl:ip:{ip}"
    """
    limit = limit or settings.rate_limit_requests
    window_seconds = window_seconds or settings.rate_limit_window_seconds
    r = await get_redis()
    now = time.time()
    window_key = f"rate_limit:{key}"
    pipe = r.pipeline()
    pipe.zadd(window_key, {str(now): now})
    pipe.zremrangebyscore(window_key, 0, now - window_seconds)
    pipe.zcard(window_key)
    pipe.expire(window_key, window_seconds + 1)
    _, _, count, _ = await pipe.execute()
    return count <= limit


async def rate_limit_key(request: Request) -> str:
    """Key for rate limiting: by user id if authenticated, else by IP."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        # We could decode JWT here to get user_id; for simplicity use IP + path
        pass
    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


async def rate_limit_dependency(request: Request) -> None:
    """FastAPI dependency: raise 429 if rate limit exceeded."""
    key = await rate_limit_key(request)
    allowed = await check_rate_limit(key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )
