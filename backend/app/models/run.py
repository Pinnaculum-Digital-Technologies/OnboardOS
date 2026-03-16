from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from .agent import AgentStatus
from .connected_service import ConnectedServiceStatus
from .employee import EmployeeCreate
from .template import ServiceTemplate


RunStatus = Literal["pending", "running", "blocked", "complete", "failed", "complete_with_errors"]
BlockerType = Literal["approval", "ui_takeover"]
LogLevel = Literal["info", "warn", "error", "success"]
HandoffStatus = Literal["queued", "mocked", "skipped", "failed"]
HandoffReason = Literal["missing_phone_number", "run_not_fully_complete"]


def utc_now() -> datetime:
    return datetime.now(UTC)


class Blocker(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_name: str
    blocker_type: BlockerType
    description: str
    screenshot_url: str | None = None
    step: int
    step_label: str
    resolved: bool = False
    resolution: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class AuditEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=utc_now)
    icon: str
    message: str
    level: LogLevel = "info"
    agent: str | None = None


class CompletionSummary(BaseModel):
    terminal_status: RunStatus
    finished_at: datetime
    total_tools: int = Field(ge=0)
    successful_tools: int = Field(ge=0)
    failed_tools: int = Field(ge=0)
    duration_seconds: float = Field(ge=0)


class WelcomeHandoff(BaseModel):
    status: HandoffStatus
    reason: HandoffReason | None = None
    message_preview: str = Field(min_length=1)
    created_at: datetime = Field(default_factory=utc_now)


class RunConnectedService(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    slug: str | None = None
    icon: str | None = None
    base_url: str = Field(validation_alias=AliasChoices("base_url", "start_url"))
    instruction_prompt: str = ""
    status: ConnectedServiceStatus = "ready"
    browser_profile_id: str | None = None
    last_verified_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class OnboardingRun(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    employee: EmployeeCreate
    status: RunStatus = "pending"
    restart_of_run_id: str | None = None
    connected_services: list[RunConnectedService] = Field(default_factory=list)
    service_templates: list[ServiceTemplate] = Field(default_factory=list, exclude=True)
    agents: list[AgentStatus] = Field(default_factory=list)
    blockers: list[Blocker] = Field(default_factory=list)
    audit_log: list[AuditEntry] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    archived_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    completion_summary: CompletionSummary | None = None
    welcome_handoff: WelcomeHandoff | None = None
