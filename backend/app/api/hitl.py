from pydantic import BaseModel
from fastapi import APIRouter, HTTPException

from app.core.state import run_store
from app.services.audit import log_event


class BlockerResolutionRequest(BaseModel):
    blocker_id: str


router = APIRouter(tags=["hitl"])


@router.post("/runs/{run_id}/proceed")
async def proceed_blocker(run_id: str, request: BlockerResolutionRequest) -> dict:
    if run_store.get(run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    event = run_store.resolve_blocker(run_id, request.blocker_id, "proceed")
    if event is None:
        raise HTTPException(status_code=404, detail="Blocker not found")
    event.set()
    log_event(run_id, "▶", f"Supervisor resumed blocker {request.blocker_id}", "success")
    return {"status": "ok"}


@router.post("/runs/{run_id}/skip")
async def skip_blocker(run_id: str, request: BlockerResolutionRequest) -> dict:
    if run_store.get(run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    event = run_store.resolve_blocker(run_id, request.blocker_id, "skip")
    if event is None:
        raise HTTPException(status_code=404, detail="Blocker not found")
    event.set()
    log_event(run_id, "⏭", f"Supervisor skipped blocker {request.blocker_id}", "warn")
    return {"status": "ok"}
