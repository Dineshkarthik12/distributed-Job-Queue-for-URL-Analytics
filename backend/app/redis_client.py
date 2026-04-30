import redis

from app.config import settings


redis_cache = redis.Redis.from_url(settings.redis_url, decode_responses=True)
redis_queue = redis.Redis.from_url(
    settings.redis_url.rsplit("/", 1)[0] + f"/{settings.redis_queue_db}", decode_responses=True
)
