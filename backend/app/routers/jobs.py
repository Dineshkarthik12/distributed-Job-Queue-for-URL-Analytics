import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.deps import get_current_user_id, get_db
from app.schemas import JobCreateIn, JobOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobOut)
def submit_job(payload: JobCreateIn, session: Session = Depends(get_db), user_id: int = Depends(get_current_user_id)):
    session.execute(text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED"))
    existing = session.execute(
        text("SELECT id, type, status, retry_count, version, created_at FROM jobs WHERE idempotency_key = :key"),
        {"key": payload.idempotency_key},
    ).first()
    if existing:
        return JobOut(**existing._mapping)

    result = session.execute(
        text(
            """
            INSERT INTO jobs (user_id, type, payload, status, retry_count, max_retries, version, idempotency_key)
            VALUES (:user_id, :type, :payload, 'queued', 0, 5, 1, :idempotency_key)
            """
        ),
        {
            "user_id": user_id,
            "type": payload.type,
            "payload": json.dumps(payload.payload),
            "idempotency_key": payload.idempotency_key,
        },
    )
    row = session.execute(
        text("SELECT id, type, status, retry_count, version, created_at FROM jobs WHERE id = :id"),
        {"id": result.lastrowid},
    ).first()
    return JobOut(**row._mapping)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, session: Session = Depends(get_db), user_id: int = Depends(get_current_user_id)):
    row = session.execute(
        text(
            "SELECT id, type, status, retry_count, version, created_at FROM jobs WHERE id = :id AND user_id = :user_id"
        ),
        {"id": job_id, "user_id": user_id},
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobOut(**row._mapping)
