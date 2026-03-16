from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.models.service_connection import BrowserProfile, ConnectionAuthSession, ServiceConnection
from app.services.service_connection_manager import ServiceConnectionManager, build_connection_manager


class ServiceConnectionCreate(BaseModel):
    template_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    instruction_prompt: str = Field(min_length=1)


class CompleteAuthRequest(BaseModel):
    profile_path: str | None = None
    remote_profile_id: str | None = None


class ReauthRequiredRequest(BaseModel):
    last_error: str | None = None


class AuthSetupResponse(BaseModel):
    connection: ServiceConnection
    auth_session: ConnectionAuthSession


class CompleteAuthResponse(BaseModel):
    connection: ServiceConnection
    browser_profile: BrowserProfile


connection_manager: ServiceConnectionManager = build_connection_manager()

router = APIRouter(tags=["connected-services"])


@router.get("/service-connections", response_model=list[ServiceConnection])
async def list_service_connections() -> list[ServiceConnection]:
    return connection_manager.list_connections()


@router.post("/service-connections", response_model=ServiceConnection, status_code=201)
async def create_service_connection(payload: ServiceConnectionCreate) -> ServiceConnection:
    try:
        return connection_manager.create_draft_connection(**payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Template not found") from exc


@router.post("/service-connections/{connection_id}/start-auth", response_model=AuthSetupResponse)
async def start_service_connection_auth(connection_id: str) -> AuthSetupResponse:
    try:
        connection, auth_session = connection_manager.start_authentication(connection_id)
        if connection.status == "failed" or auth_session.status == "failed":
            raise HTTPException(status_code=502, detail=auth_session.last_error or connection.last_error or "Authentication bootstrap failed")
        return AuthSetupResponse(connection=connection, auth_session=auth_session)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Service connection not found") from exc


@router.post("/service-connections/{connection_id}/complete-auth", response_model=CompleteAuthResponse)
async def complete_service_connection_auth(connection_id: str, payload: CompleteAuthRequest) -> CompleteAuthResponse:
    try:
        connection, browser_profile = connection_manager.complete_authentication(connection_id, **payload.model_dump())
        return CompleteAuthResponse(connection=connection, browser_profile=browser_profile)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Service connection not found") from exc


@router.post("/service-connections/{connection_id}/reauth-required", response_model=ServiceConnection)
async def mark_service_connection_reauth_required(
    connection_id: str,
    payload: ReauthRequiredRequest,
) -> ServiceConnection:
    try:
        return connection_manager.mark_reauth_required(connection_id, **payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Service connection not found") from exc
