from datetime import datetime

from pydantic import BaseModel, Field


class SessionCreateIn(BaseModel):
    title: str | None = Field(default=None)
    mood: str | None = Field(default=None)


class SessionOut(BaseModel):
    id: str
    user_id: str
    title: str | None = None
    mood: str | None = None
    started_at: datetime
    closed_at: datetime | None = None


class TalkIn(BaseModel):
    text: str
    mode: str = Field(default="comfort", pattern="^(comfort|reflect|reframe|plan)$")
    tone: str = Field(default="warm", pattern="^(warm|neutral|direct)$")
    style: str = Field(default="formal", pattern="^(formal|casual)$")


class TalkOut(BaseModel):
    user_message_id: str
    assistant_message_id: str
    assistant_text: str
