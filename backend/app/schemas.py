from datetime import date, datetime

from pydantic import BaseModel, EmailStr, HttpUrl


class SignupIn(BaseModel):
    email: EmailStr
    password: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LinkCreateIn(BaseModel):
    original_url: HttpUrl


class LinkOut(BaseModel):
    id: int
    short_code: str
    original_url: str


class JobCreateIn(BaseModel):
    type: str
    payload: dict
    idempotency_key: str


class JobOut(BaseModel):
    id: int
    type: str
    status: str
    retry_count: int
    version: int
    created_at: datetime


class AnalyticsOut(BaseModel):
    link_id: int
    total_clicks: int
    daily: list[dict[str, date | int]]
