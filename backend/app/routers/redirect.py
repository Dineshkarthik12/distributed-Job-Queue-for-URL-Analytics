from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.rate_limit import enforce_rate_limit
from app.services.links import cache_link, enqueue_click_event, get_cached_link

router = APIRouter(tags=["redirect"])


@router.get("/{short_code}")
def redirect(short_code: str, request: Request):
    ip = request.client.host if request.client else "unknown"
    enforce_rate_limit(f"rl:redirect:ip:{ip}", settings.redirect_limit_per_minute, 60)

    cached = get_cached_link(short_code)
    if cached:
        link_id, original_url = cached
        enqueue_click_event(link_id, ip, "unknown", request.headers.get("user-agent", ""))
        return RedirectResponse(original_url, status_code=307)

    # Low-latency sync path: one indexed read by short_code, then cache-aside write.
    with SessionLocal() as session:
        row = session.execute(
            text("SELECT id, original_url FROM links WHERE short_code = :short_code"),
            {"short_code": short_code},
        ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Short code not found")

    cache_link(short_code, row.original_url, row.id)
    enqueue_click_event(row.id, ip, "unknown", request.headers.get("user-agent", ""))
    return RedirectResponse(row.original_url, status_code=307)
