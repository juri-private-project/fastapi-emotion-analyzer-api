from __future__ import annotations

from datetime import datetime
from typing import Literal, TypedDict

from pydantic import BaseModel, EmailStr, Field

from app.features.users.models import UserRole

UserRoleLiteral = Literal["admin", "manager", "user"]


class UserCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    phone_number: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=8)
    role: UserRoleLiteral = "user"
    is_active: bool = True


# 1) 생성 페이로드
class UserCreateData(TypedDict):
    id: str
    id_bin_hex: str
    username: str
    email: str
    phone_number: str
    password_hash: str
    role: UserRole
    is_active: bool


class UserOut(BaseModel):
    id: str
    id_bin_hex: str
    username: str
    email: EmailStr
    phone_number: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserUpdateIn(BaseModel):
    email: EmailStr | None = None
    phone_number: str | None = Field(default=None, min_length=3, max_length=20)
    password: str = Field(min_length=8)
    role: str | None = Field(default=None, pattern="^(admin|manager|user)$")
    is_active: bool | None = None


# 2) 수정 페이로드(전부 선택)
class UserUpdateData(TypedDict, total=False):
    email: str
    phone_number: str
    password_hash: str
    role: UserRole
    is_active: bool
