import json
import logging
import time
from datetime import datetime, timedelta

from sqlalchemy import text

from app.config import settings
from app.db import db_session
from app.redis_client import redis_queue

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def process_analytics_batch(batch_size: int = 200):
    events = []
    for _ in range(batch_size):
        item = redis_queue.lpop(settings.analytics_queue_key)
        if not item:
            break
        events.append(json.loads(item))
    if not events:
        return

    with db_session() as session:
        session.execute(text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED"))
        for event in events:
            session.execute(
                text(
                    """
                    INSERT INTO click_events (link_id, clicked_at, ip, device, user_agent)
                    VALUES (:link_id, :clicked_at, :ip, :device, :user_agent)
                    """
                ),
                event,
            )
            session.execute(
                text(
                    """
                    INSERT INTO link_stats (link_id, total_clicks)
                    VALUES (:link_id, 1)
                    ON DUPLICATE KEY UPDATE total_clicks = total_clicks + 1
                    """
                ),
                {"link_id": event["link_id"]},
            )
            session.execute(
                text(
                    """
                    INSERT INTO daily_link_stats (link_id, day, clicks)
                    VALUES (:link_id, DATE(:clicked_at), 1)
                    ON DUPLICATE KEY UPDATE clicks = clicks + 1
                    """
                ),
                {"link_id": event["link_id"], "clicked_at": event["clicked_at"]},
            )
    logger.info("Processed analytics batch size=%s", len(events))


def recover_stuck_jobs(lock_timeout_minutes: int = 5):
    with db_session() as session:
        session.execute(
            text(
                """
                UPDATE jobs
                SET status='queued', locked_at=NULL, version=version+1
                WHERE status='processing' AND locked_at < :cutoff
                """
            ),
            {"cutoff": datetime.utcnow() - timedelta(minutes=lock_timeout_minutes)},
        )


def fetch_and_process_jobs(batch_size: int = 20):
    with db_session() as session:
        session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        jobs = session.execute(
            text(
                """
                SELECT id, type, payload, retry_count, max_retries, version
                FROM jobs
                WHERE status='queued' AND (next_retry_at IS NULL OR next_retry_at <= NOW())
                ORDER BY created_at
                LIMIT :batch_size
                FOR UPDATE SKIP LOCKED
                """
            ),
            {"batch_size": batch_size},
        ).all()
        for job in jobs:
            session.execute(
                text(
                    """
                    UPDATE jobs
                    SET status='processing', locked_at=NOW(), version=version+1
                    WHERE id=:id AND version=:version
                    """
                ),
                {"id": job.id, "version": job.version},
            )

    for job in jobs:
        try:
            _ = job.payload  # place to route to typed handlers
            with db_session() as session:
                version = session.execute(text("SELECT version FROM jobs WHERE id=:id"), {"id": job.id}).scalar_one()
                updated = session.execute(
                    text(
                        """
                        UPDATE jobs
                        SET status='completed', locked_at=NULL, version=version+1
                        WHERE id=:id AND version=:version
                        """
                    ),
                    {"id": job.id, "version": version},
                ).rowcount
                if updated == 0:
                    logger.warning("Optimistic lock conflict while completing job id=%s", job.id)
        except Exception as exc:
            with db_session() as session:
                current = session.execute(
                    text("SELECT retry_count, max_retries, version FROM jobs WHERE id=:id"), {"id": job.id}
                ).first()
                retry_count = current.retry_count + 1
                if retry_count > current.max_retries:
                    session.execute(
                        text(
                            """
                            UPDATE jobs
                            SET status='dead_letter', retry_count=:retry_count, last_error=:last_error, locked_at=NULL, version=version+1
                            WHERE id=:id AND version=:version
                            """
                        ),
                        {
                            "id": job.id,
                            "retry_count": retry_count,
                            "last_error": str(exc)[:1000],
                            "version": current.version,
                        },
                    )
                    redis_queue.rpush(settings.dead_letter_queue_key, str(job.id))
                else:
                    delay_seconds = min(2 ** retry_count, 300)
                    session.execute(
                        text(
                            """
                            UPDATE jobs
                            SET status='queued',
                                retry_count=:retry_count,
                                next_retry_at=:next_retry_at,
                                last_error=:last_error,
                                locked_at=NULL,
                                version=version+1
                            WHERE id=:id AND version=:version
                            """
                        ),
                        {
                            "id": job.id,
                            "retry_count": retry_count,
                            "next_retry_at": datetime.utcnow() + timedelta(seconds=delay_seconds),
                            "last_error": str(exc)[:1000],
                            "version": current.version,
                        },
                    )


def run():
    while True:
        recover_stuck_jobs()
        process_analytics_batch()
        fetch_and_process_jobs()
        time.sleep(1)


if __name__ == "__main__":
    run()
