from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.auth import CurrentUser, role_or_scope_guard
from app.features.users.models import UserRole

from .models import RequestRecord
from .schemas import InferenceIn, InferenceOut, RequestOut
from .service import list_requests_for_user, run_inference

router = APIRouter(prefix="/inference", tags=["inference"])

# 실행 권한: admin/manager 또는 scopes(inference:run)
runner_guard = role_or_scope_guard({UserRole.admin, UserRole.manager}, {"inference:run"})
reader_guard = role_or_scope_guard({UserRole.admin, UserRole.manager}, {"inference:read"})


def req_to_out(r: RequestRecord) -> RequestOut:
    return RequestOut(
        id=str(r.id),
        user_id=str(r.user_id),
        model_name=r.model_name,
        model_version=r.model_version,
        status=r.status.value if hasattr(r.status, "value") else str(r.status),
        latency_ms=r.latency_ms,
        created_at=r.created_at,
    )


@router.post("", response_model=InferenceOut, dependencies=[Depends(runner_guard)])
async def infer(user: CurrentUser, body: InferenceIn):
    """
    추론 실행 후 결과 반환
    """
    result = await run_inference(
        user_id=str(user.id),
        model_name=body.model_name,
        model_version=body.model_version,
        prompt=body.prompt,
        options=body.options,
    )
    # ✅ service가 dict를 반환 → 언패킹해도 안전
    return InferenceOut(**result)


@router.get("/requests", response_model=list[RequestOut], dependencies=[Depends(reader_guard)])
async def list_my_requests(user: CurrentUser):
    """
    본인 요청 최근 목록
    """
    rows = await list_requests_for_user(user_id=str(user.id), limit=200)
    return [req_to_out(r) for r in rows]
