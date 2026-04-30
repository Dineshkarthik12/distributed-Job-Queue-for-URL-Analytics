from fastapi import HTTPException

from app.redis_client import redis_cache


def enforce_rate_limit(key: str, limit: int, window_seconds: int = 60):
    current = redis_cache.incr(key)
    if current == 1:
        redis_cache.expire(key, window_seconds)
    if current > limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
