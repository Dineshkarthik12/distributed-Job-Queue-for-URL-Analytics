from fastapi import Depends, Header, HTTPException

from app.auth import decode_access_token
from app.db import db_session


def get_db():
    with db_session() as session:
        yield session


def get_current_user_id(authorization: str = Header(default="")) -> int:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    try:
        return decode_access_token(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token")


DBSessionDep = Depends(get_db)
UserIdDep = Depends(get_current_user_id)
