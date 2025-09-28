from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    identifier: str  # username or email
    password: str


class TokenOut(BaseModel):
    # access_jti: str
    access_expires_at: datetime
    access_token: str  # 원문(1회만 반환)
    # refresh_token: str  # 원문(1회만 반환)
    # refresh_expires_at: datetime


class RefreshIn(BaseModel):
    refresh_token: str


class LogoutIn(BaseModel):
    access_jti: str


class SessionOut(BaseModel):
    jti: str
    ip_address: str | None = None
    user_agent: str | None = None
    expires_at: datetime
    is_active: bool
    created_at: datetime


class ApiKeyCreateIn(BaseModel):
    scopes: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None


class ApiKeyOut(BaseModel):
    id: str
    key_raw: str  # 1회만 반환
    scopes: list[str]
    expires_at: datetime | None = None
