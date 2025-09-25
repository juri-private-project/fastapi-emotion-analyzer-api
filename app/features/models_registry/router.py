from __future__ import annotations

from fastapi import APIRouter, Query

from .schemas import ModelCreateIn, ModelOut
from .service import activate_model, list_models, register_model

router = APIRouter(prefix="/models", tags=["models"])


@router.post("", response_model=ModelOut)
async def create_model(body: ModelCreateIn):
    m = await register_model(**body.dict())
    return ModelOut(**m.__dict__)


@router.post("/{model_id}/activate")
async def activate_endpoint(model_id: str):
    name, mid = await activate_model(model_id)
    return {"name": name, "id": mid, "status": "active"}


@router.get("", response_model=list[ModelOut])
async def list_endpoint(
    name: str | None = Query(None),
    status: str | None = Query(None, pattern="^(active|inactive|shadow)$"),
    limit: int = Query(100, ge=1, le=1000),
):
    rows = await list_models(name=name, status=status, limit=limit)
    return [ModelOut(**r.__dict__) for r in rows]
