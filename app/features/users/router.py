from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.auth import AdminOrSelfByUserId, AdminUser, require_admin_or_manager

from . import repository as repo
from .models import User
from .schemas import UserCreateIn, UserOut, UserUpdateIn
from .service import register_user, update_profile

router = APIRouter(prefix="/users", tags=["users"])


def to_out(u: User) -> UserOut:
    return UserOut(
        id=str(u.id),
        id_bin_hex=u.id_bin_hex,
        username=u.username,
        email=u.email,
        phone_number=u.phone_number,
        role=u.role,
        is_active=u.is_active,
        created_at=u.created_at,
        updated_at=u.updated_at,
    )


@router.post("", response_model=UserOut)
async def create_user(_: AdminUser, body: UserCreateIn):
    try:
        u = await register_user(
            username=body.username,
            email=body.email,
            phone_number=body.phone_number,
            password=body.password,
            role=body.role,
        )
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return to_out(u)


@router.get("", response_model=list[UserOut], dependencies=[Depends(require_admin_or_manager)])
async def get_list_users(
    q: str | None = Query(None),
    is_active: bool | None = Query(None),
    role: str | None = Query(None, pattern="^(admin|manager|user)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    roles = [role] if role else None
    rows, total = await repo.list_users(
        q=q, is_active=is_active, roles=roles, page=page, page_size=page_size
    )
    return [to_out(r) for r in rows], total


# id_bin_hex 기준
@router.get("/{user_id}", response_model=UserOut)
async def get_user(_: AdminOrSelfByUserId, user_id: str):
    u = await repo.get_user_by_id(user_id)
    if not u:
        raise HTTPException(404, "존재하지 않는 사용자입니다.")
    return to_out(u)


@router.patch("/{user_id}", response_model=UserOut)
async def patch_user(_: AdminOrSelfByUserId, user_id: str, body: UserUpdateIn):
    u = await update_profile(
        user_id=user_id,
        email=body.email,
        phone_number=body.phone_number,
        password=body.password,
        role=body.role,
        is_active=body.is_active,
    )
    if not u:
        raise HTTPException(404, "존재하지 않는 사용자입니다.")
    return to_out(u)
