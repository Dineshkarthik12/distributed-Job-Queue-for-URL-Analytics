import json
import random
import string
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.redis_client import redis_cache, redis_queue


def random_short_code(length: int = 7) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def enqueue_click_event(link_id: int, ip: str, device: str, user_agent: str):
    event = {
        "link_id": link_id,
        "clicked_at": datetime.utcnow().isoformat(),
        "ip": ip,
        "device": device,
        "user_agent": user_agent,
    }
    redis_queue.rpush(settings.analytics_queue_key, json.dumps(event))


def cache_link(short_code: str, original_url: str, link_id: int):
    redis_cache.setex(f"link:{short_code}", 900, f"{link_id}|{original_url}")


def get_cached_link(short_code: str):
    value = redis_cache.get(f"link:{short_code}")
    if not value:
        return None
    link_id, original_url = value.split("|", 1)
    return int(link_id), original_url


def create_link_tx(session: Session, user_id: int, original_url: str, max_tries: int = 5):
    # Explicit transaction to demonstrate ACID around uniqueness checks and insert.
    session.execute(text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED"))
    for _ in range(max_tries):
        short_code = random_short_code()
        try:
            row = session.execute(
                text(
                    "INSERT INTO links (user_id, short_code, original_url) VALUES (:user_id, :short_code, :original_url)"
                ),
                {"user_id": user_id, "short_code": short_code, "original_url": original_url},
            )
            link_id = row.lastrowid
            cache_link(short_code, original_url, link_id)
            return {"id": link_id, "short_code": short_code, "original_url": original_url}
        except IntegrityError:
            session.rollback()
            continue
    raise ValueError("Unable to generate unique short code")
