# app/features/models_registry/router.py
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.auth import CurrentUser, require_admin_or_manager

from .models import ModelRecord, ModelStatus
from .schemas import ModelActivateIn, ModelCreateIn, ModelOut
from .service import activate_model as svc_activate
from .service import list_models as svc_list
from .service import register_model

router = APIRouter(prefix="/models", tags=["models"])

NAME_Q = Query(default=None)
STATUS_Q = Query(default=None)
PAGE_Q = Query(default=1, ge=1)
PAGE_SIZE_Q = Query(default=20, ge=1, le=100)


def to_out(m: ModelRecord) -> ModelOut:
    return ModelOut(
        id=str(m.id),
        name=m.name,
        version=m.version,
        artifact_url=m.artifact_url,
        status=m.status.value if hasattr(m.status, "value") else str(m.status),
        description=m.description,
        tags=m.tags,
        owner_id=str(m.owner_id) if m.owner_id else None,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


@router.post("", response_model=ModelOut, dependencies=[Depends(require_admin_or_manager)])
async def create(user: CurrentUser, body: ModelCreateIn):
    rec = await register_model(
        owner_id=str(user.id), status=ModelStatus.inactive, **body.model_dump()
    )
    return to_out(rec)


@router.get("", response_model=list[ModelOut], dependencies=[Depends(require_admin_or_manager)])
async def list_api(
    name: str | None = NAME_Q,
    status: ModelStatus | None = STATUS_Q,
    page: int = PAGE_Q,
    page_size: int = PAGE_SIZE_Q,
):
    items, _total = await svc_list(name=name, status=status, page=page, page_size=page_size)
    return [to_out(x) for x in items]


@router.post("/activate", dependencies=[Depends(require_admin_or_manager)])
async def activate(body: ModelActivateIn):
    name, activated_id = await svc_activate(target_id=body.target_id)
    return {"name": name, "activated_id": activated_id}
