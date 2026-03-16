from fastapi import APIRouter

from app.models.runtime import RuntimeConfigResponse, RuntimeConfigUpdate
from app.services.runtime_config import get_runtime_config, update_runtime_config


router = APIRouter(tags=["runtime"])


@router.get("/runtime/config", response_model=RuntimeConfigResponse)
async def read_runtime_config() -> RuntimeConfigResponse:
    return get_runtime_config()


@router.patch("/runtime/config", response_model=RuntimeConfigResponse)
async def patch_runtime_config(payload: RuntimeConfigUpdate) -> RuntimeConfigResponse:
    return update_runtime_config(payload)
