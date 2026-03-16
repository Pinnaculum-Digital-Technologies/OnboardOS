from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.db.sqlite import SQLiteDatabase
from app.models.template import (
    ServiceTemplate,
    TemplateField,
    TemplateReadinessResponse,
    TemplateStage,
)
from app.repositories.template_repository import TemplateRepository
from app.services.template_store import TemplateStore


class ServiceTemplateCreate(BaseModel):
    name: str = Field(min_length=1)
    slug: str = Field(min_length=1)
    description: str | None = None
    icon: str | None = None
    start_url: str = Field(min_length=1)
    fields: list[TemplateField] = Field(default_factory=list)
    stages: list[TemplateStage] = Field(default_factory=list)


class TemplateReadinessRequest(BaseModel):
    template_ids: list[str] = Field(default_factory=list)


def build_template_store() -> TemplateStore:
    template_path = Path(settings.SERVICE_TEMPLATES_PATH)
    return TemplateStore(
        template_path,
        repository=TemplateRepository(SQLiteDatabase(template_path.with_suffix(".db"))),
    )


template_store = build_template_store()

router = APIRouter(tags=["services"])


@router.get("/services", response_model=list[ServiceTemplate])
@router.get("/templates", response_model=list[ServiceTemplate])
async def list_templates() -> list[ServiceTemplate]:
    return template_store.list_templates()


@router.post("/services", response_model=ServiceTemplate, status_code=201)
@router.post("/templates", response_model=ServiceTemplate, status_code=201)
async def create_template(payload: ServiceTemplateCreate) -> ServiceTemplate:
    try:
        return template_store.create_template(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/services/readiness", response_model=TemplateReadinessResponse)
@router.post("/templates/readiness", response_model=TemplateReadinessResponse)
async def get_template_readiness(payload: TemplateReadinessRequest) -> TemplateReadinessResponse:
    templates_by_id = {template.id: template for template in template_store.list_templates()}
    selected_templates: list[ServiceTemplate] = []

    for template_id in payload.template_ids:
        template = templates_by_id.get(template_id)
        if template is None:
            raise HTTPException(status_code=404, detail=f"Service not found: {template_id}")
        selected_templates.append(template)

    return template_store.evaluate_templates_readiness(selected_templates)


@router.put("/services/{template_id}", response_model=ServiceTemplate)
@router.put("/templates/{template_id}", response_model=ServiceTemplate)
async def update_template(template_id: str, payload: ServiceTemplateCreate) -> ServiceTemplate:
    try:
        return template_store.update_template(template_id, payload.model_dump())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Service not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/services/{template_id}/clone", response_model=ServiceTemplate, status_code=201)
@router.post("/templates/{template_id}/clone", response_model=ServiceTemplate, status_code=201)
async def clone_template(template_id: str) -> ServiceTemplate:
    try:
        return template_store.clone_template(template_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Service not found") from exc
