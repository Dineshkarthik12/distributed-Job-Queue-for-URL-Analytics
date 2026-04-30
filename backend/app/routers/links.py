from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.deps import get_current_user_id, get_db
from app.rate_limit import enforce_rate_limit
from app.schemas import LinkCreateIn, LinkOut
from app.services.links import create_link_tx

router = APIRouter(prefix="/links", tags=["links"])


@router.post("", response_model=LinkOut)
def create_link(
    payload: LinkCreateIn,
    request: Request,
    session: Session = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
):
    enforce_rate_limit(
        f"rl:link:create:user:{user_id}",
        settings.link_create_limit_per_minute,
        60,
    )
    return create_link_tx(session, user_id, str(payload.original_url))
