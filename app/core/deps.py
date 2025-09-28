from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException


def require_user_id(x_user_id: str | None = Header(None)) -> str:
    """
    X-User-Id 헤더 필수 의존성.
    - 주의: Header 기본값은 Annotated 안이 아닌 '=' 로 지정해야 함.
    """
    if not x_user_id:
        raise HTTPException(status_code=401, detail="X-User-Id header required")
    return x_user_id


# 편의 타입: 핸들러에 user_id: UserIdDep 로 받기
UserIdDep = Annotated[str, Depends(require_user_id)]
