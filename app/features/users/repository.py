# app/features/users/repository.py
from __future__ import annotations

from typing import Unpack

from tortoise.expressions import Q
from tortoise.queryset import QuerySet

from app.features.users.schemas import UserCreateData, UserUpdateData

from .models import User, UserRole


# ── 생성 ────────────────────────────────────────────────────────────
async def create_user(**data: Unpack[UserCreateData]) -> User:
    # 필요한 기본값 주입(예: is_active 디폴트)
    if "is_active" not in data:
        data["is_active"] = True
    return await User.create(**data)


# ── 단건 조회 ───────────────────────────────────────────────────────
# 1) PK(UUID 문자열)로 조회
async def get_user_by_id(user_id: str) -> User | None:
    return await User.get_or_none(id=user_id)


# 2) id_bin_hex(하이픈 없는 32자)로 조회  ← ✅ 새 이름
async def get_user_by_hex(user_hex: str) -> User | None:
    return await User.get_or_none(id_bin_hex=user_hex)


async def get_user_by_username(username: str) -> User | None:
    return await User.get_or_none(username=username)


async def get_user_by_email(email: str) -> User | None:
    return await User.get_or_none(email=email)


# ── 목록(검색/페이징) ───────────────────────────────────────────────
async def list_users(
    *,
    q: str | None = None,
    is_active: bool | None = None,
    roles: list[str] | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[User], int]:
    qs: QuerySet[User] = User.all().order_by("-created_at")
    if q:
        qs = qs.filter(
            Q(username__icontains=q) | Q(email__icontains=q) | Q(phone_number__icontains=q)
        )
    if is_active is not None:
        qs = qs.filter(is_active=is_active).filter(role=UserRole.user)
    total = await qs.count()
    rows = await qs.offset((page - 1) * page_size).limit(page_size)
    return list(rows), total


# ── 업데이트 ────────────────────────────────────────────────────────
async def update_user(user_id: str, **data: Unpack[UserUpdateData]) -> User | None:
    user = await User.get_or_none(id=user_id)
    if not user:
        return None
    for k, v in data.items():
        setattr(user, k, v)
    await user.save()
    return user


# ── 유틸 ───────────────────────────────────────────────────────────
async def deactivate_user(user_id: str) -> bool:
    updated = await User.filter(id=user_id).update(is_active=False)
    return updated > 0


async def delete_user(user_id: str) -> bool:
    deleted = await User.filter(id=user_id).delete()
    return deleted > 0
