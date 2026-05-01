from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.deps import get_db
from app.schemas import LoginIn, SignupIn, TokenOut

router = APIRouter(tags=["auth"])


@router.post("/signup", response_model=TokenOut)
def signup(payload: SignupIn, session: Session = Depends(get_db)):
    try:
        password_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    existing = session.execute(text("SELECT id FROM users WHERE email = :email"), {"email": payload.email}).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already exists")
    result = session.execute(
        text("INSERT INTO users (email, password_hash) VALUES (:email, :password_hash)"),
        {"email": payload.email, "password_hash": password_hash},
    )
    token = create_access_token(result.lastrowid)
    return TokenOut(access_token=token)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, session: Session = Depends(get_db)):
    row = session.execute(
        text("SELECT id, password_hash FROM users WHERE email = :email"), {"email": payload.email}
    ).first()
    if not row or not verify_password(payload.password, row.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return TokenOut(access_token=create_access_token(row.id))
