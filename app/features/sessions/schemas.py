from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Mood(StrEnum):
    sad = "sad"
    angry = "angry"
    tired = "tired"
    stressed = "stressed"
    anxious = "anxious"
    frustrated = "frustrated"
    lonely = "lonely"
    okay = "okay"
    happy = "happy"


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


ModeLiteral = Literal["comfort", "reflect", "reframe", "plan"]
ToneLiteral = Literal["warm", "neutral", "direct"]
StyleLiteral = Literal["formal", "casual"]


class TalkIn(BaseModel):
    text: str
    mode: ModeLiteral = Field(default="comfort")
    tone: ToneLiteral = Field(default="warm")
    style: StyleLiteral = Field(default="formal")


class TalkOut(BaseModel):
    user_message_id: str
    assistant_message_id: str
    assistant_text: str
