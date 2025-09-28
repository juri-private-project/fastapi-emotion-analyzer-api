from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class JournalCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str
    mood: str | None = None  # 예: "happy", "sad", "angry" 등 자유 텍스트
    is_private: bool = True
    tags: list[str] | None = None


class JournalUpdateIn(BaseModel):
    title: str | None = None
    content: str | None = None
    mood: str | None = None
    is_private: bool | None = None
    tags: list[str] | None = None


class JournalOut(BaseModel):
    id: str
    user_id: str
    title: str
    content: str
    mood: str | None
    is_private: bool
    tags: list[str]
    created_at: datetime
    updated_at: datetime
