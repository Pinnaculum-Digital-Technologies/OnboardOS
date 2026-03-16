from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.models.connected_service import ConnectedService, ConnectedServiceAuthSession
from app.models.service_connection import BrowserProfile
from app.services.connected_service_manager import (
    ConnectedServiceManager,
    ConnectedServiceVerificationError,
    build_connected_service_manager,
)


class ConnectedServiceCreate(BaseModel):
    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    instruction_prompt: str = Field(min_length=1)


class CompleteAuthRequest(BaseModel):
    profile_path: str | None = None
    remote_profile_id: str | None = None


class ReauthRequiredRequest(BaseModel):
    last_error: str | None = None


class ConnectedServiceAuthResponse(BaseModel):
    service: ConnectedService
    auth_session: ConnectedServiceAuthSession


class CompleteAuthResponse(BaseModel):
    service: ConnectedService
    browser_profile: BrowserProfile


connected_service_manager: ConnectedServiceManager = build_connected_service_manager()

router = APIRouter(tags=["connected-services"])


@router.get("/connected-services", response_model=list[ConnectedService])
async def list_connected_services() -> list[ConnectedService]:
    return connected_service_manager.list_services()


@router.post("/connected-services", response_model=ConnectedService, status_code=201)
async def create_connected_service(payload: ConnectedServiceCreate) -> ConnectedService:
    return connected_service_manager.create_service(**payload.model_dump())


@router.post("/connected-services/{service_id}/start-auth", response_model=ConnectedServiceAuthResponse)
async def start_connected_service_auth(service_id: str) -> ConnectedServiceAuthResponse:
    try:
        service, auth_session = connected_service_manager.start_authentication(service_id, force_restart=True)
        if service.status == "failed" or auth_session.status == "failed":
            raise HTTPException(status_code=502, detail=auth_session.last_error or service.last_error or "Authentication bootstrap failed")
        return ConnectedServiceAuthResponse(service=service, auth_session=auth_session)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Connected service not found") from exc


@router.post("/connected-services/{service_id}/complete-auth", response_model=CompleteAuthResponse)
async def complete_connected_service_auth(service_id: str, payload: CompleteAuthRequest) -> CompleteAuthResponse:
    try:
        service, browser_profile = connected_service_manager.complete_authentication(service_id, **payload.model_dump())
        return CompleteAuthResponse(service=service, browser_profile=browser_profile)
    except ConnectedServiceVerificationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Connected service not found") from exc


@router.post("/connected-services/{service_id}/reauth-required", response_model=ConnectedService)
async def mark_connected_service_reauth_required(service_id: str, payload: ReauthRequiredRequest) -> ConnectedService:
    try:
        return connected_service_manager.mark_reauth_required(service_id, **payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Connected service not found") from exc


@router.delete("/connected-services/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_connected_service(service_id: str) -> Response:
    try:
        connected_service_manager.delete_service(service_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Connected service not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
