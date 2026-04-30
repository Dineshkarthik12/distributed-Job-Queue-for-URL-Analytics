from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.deps import get_current_user_id, get_db
from app.schemas import AnalyticsOut

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/links/{link_id}", response_model=AnalyticsOut)
def get_link_analytics(link_id: int, session: Session = Depends(get_db), user_id: int = Depends(get_current_user_id)):
    owner = session.execute(text("SELECT id FROM links WHERE id = :id AND user_id = :user_id"), {"id": link_id, "user_id": user_id}).first()
    if not owner:
        raise HTTPException(status_code=404, detail="Link not found")

    total = session.execute(text("SELECT total_clicks FROM link_stats WHERE link_id = :link_id"), {"link_id": link_id}).first()
    daily_rows = session.execute(
        text("SELECT day, clicks FROM daily_link_stats WHERE link_id = :link_id ORDER BY day DESC LIMIT 30"),
        {"link_id": link_id},
    ).all()
    return AnalyticsOut(
        link_id=link_id,
        total_clicks=total.total_clicks if total else 0,
        daily=[{"day": r.day, "clicks": r.clicks} for r in daily_rows],
    )
