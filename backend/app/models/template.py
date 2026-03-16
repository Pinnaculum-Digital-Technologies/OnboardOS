from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


TemplateStatus = Literal["active", "draft", "archived"]
TemplateFieldSourceType = Literal["employee", "admin_input", "constant"]
TemplateStageType = Literal["open_page", "fill_fields", "click_action", "approval", "verify"]
TemplateStageStatus = Literal["pending", "running", "blocked", "complete", "failed", "skipped"]
TemplateReadinessSeverity = Literal["blocking", "warning"]
TemplateReadinessStatus = Literal["ready", "warning", "blocked"]


def utc_now() -> datetime:
    return datetime.now(UTC)


class TemplateField(BaseModel):
    key: str
    label: str
    source_type: TemplateFieldSourceType
    source_key: str | None = None
    required: bool = False
    default_value: str | None = None


class TemplateStage(BaseModel):
    order: int = Field(ge=1)
    type: TemplateStageType
    title: str = Field(min_length=1)
    instructions: str | None = None
    target: str | None = None
    field_mappings: dict[str, str] = Field(default_factory=dict)
    requires_approval: bool = False
    verification_rule: str | None = None
    continue_on_failure: bool = False
    status: TemplateStageStatus = "pending"


class ServiceTemplate(BaseModel):
    id: str
    name: str = Field(min_length=1)
    slug: str = Field(min_length=1)
    description: str | None = None
    icon: str | None = None
    start_url: str = Field(min_length=1)
    is_builtin: bool
    is_editable: bool
    status: TemplateStatus = "active"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    fields: list[TemplateField] = Field(default_factory=list)
    stages: list[TemplateStage] = Field(default_factory=list)


class TemplateReadinessIssue(BaseModel):
    severity: TemplateReadinessSeverity
    code: str
    message: str


class TemplateReadinessReport(BaseModel):
    template_id: str
    template_name: str
    status: TemplateReadinessStatus
    issues: list[TemplateReadinessIssue] = Field(default_factory=list)


class TemplateReadinessSummary(BaseModel):
    ready: int = 0
    warning: int = 0
    blocked: int = 0


class TemplateReadinessResponse(BaseModel):
    templates: list[TemplateReadinessReport]
    summary: TemplateReadinessSummary
