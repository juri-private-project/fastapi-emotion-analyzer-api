# app/core/auth.py
from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from typing import Annotated, Final

from fastapi import Depends, HTTPException, status

from app.features.auth.service import get_current_apikey_scopes, get_current_user
from app.features.users.models import User as UserModel
from app.features.users.models import UserRole  # ✅ Enum

ERR_FORBIDDEN: Final[str] = "권한이 없습니다."
ERR_SCOPE: Final[str] = "요청에 필요한 스코프가 없습니다."


# ── 역할 가드: 오직 Enum만 ─────────────────────────────────────────
def role_guard(*roles: UserRole) -> Callable[[UserModel], Awaitable[UserModel]]:
    allowed = set(roles)

    async def _dep(user: Annotated[UserModel, Depends(get_current_user)]) -> UserModel:
        # user.role 은 UserRole 로 보장됨
        if user.role not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_FORBIDDEN)
        return user

    return _dep


# 자주 쓰는 별칭 (반드시 Enum)
require_admin = role_guard(UserRole.admin)
require_manager = role_guard(UserRole.manager)
require_admin_or_manager = role_guard(UserRole.admin, UserRole.manager)

# 타입 별칭
AdminUser = Annotated[UserModel, Depends(require_admin)]
ManagerUser = Annotated[UserModel, Depends(require_manager)]
CurrentUser = Annotated[UserModel, Depends(get_current_user)]


# ── Admin 또는 본인(경로 username) ────────────────────────────────
async def require_admin_or_self_by_username(
    username: str,
    current: Annotated[UserModel, Depends(get_current_user)],
) -> UserModel:
    if current.role is UserRole.admin or current.username == username:
        return current
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_FORBIDDEN)


AdminOrSelfByUsername = Annotated[UserModel, Depends(require_admin_or_self_by_username)]


# ── Admin 또는 본인(경로 user_id) ─────────────────────────────────
async def require_admin_or_self_by_user_id(
    user_id: str,
    current: Annotated[UserModel, Depends(get_current_user)],
) -> UserModel:
    if current.role is UserRole.admin or str(current.id) == user_id:
        return current
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_FORBIDDEN)


AdminOrSelfByUserId = Annotated[UserModel, Depends(require_admin_or_self_by_user_id)]


# ── 조회 전용: Admin 또는 Manager 또는 본인(username) ───────────────
async def require_viewer_admin_manager_or_self_by_username(
    username: str,
    current: Annotated[UserModel, Depends(get_current_user)],
) -> UserModel:
    if current.role in (UserRole.admin, UserRole.manager) or current.username == username:
        return current
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_FORBIDDEN)


ViewerAdminManagerOrSelfByUsername = Annotated[
    UserModel, Depends(require_viewer_admin_manager_or_self_by_username)
]


# ── 스코프 가드 (API Key) ────────────────────────────────────────
def scope_guard(*required: str):
    required_set = set(required)

    async def _dep(scopes: Annotated[list[str], Depends(get_current_apikey_scopes)]) -> list[str]:
        if not required_set.issubset(set(scopes)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_SCOPE)
        return scopes

    return _dep


# ── 복합 가드: (역할 허용) 또는 (스코프 보유) ─────────────────────
def role_or_scope_guard(
    allowed_roles: Iterable[UserRole],
    required_scopes: Iterable[str] | None = None,
):
    role_set = set(allowed_roles)
    req_scopes = set(required_scopes or ())

    async def _dep(
        user: Annotated[UserModel, Depends(get_current_user)],
        scopes: Annotated[list[str], Depends(get_current_apikey_scopes)],
    ) -> UserModel:
        if user.role in role_set:
            return user
        if req_scopes and req_scopes.issubset(set(scopes)):
            return user
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERR_FORBIDDEN)

    return _dep
