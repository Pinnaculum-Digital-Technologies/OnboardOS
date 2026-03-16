from pathlib import Path
from typing import Any, get_args

from app.models.agent import AgentStatus, AgentStatusValue
from app.models.employee import EmployeeCreate, Role, ToolId
from app.models.run import (
    AuditEntry,
    Blocker,
    BlockerType,
    CompletionSummary,
    HandoffReason,
    HandoffStatus,
    LogLevel,
    OnboardingRun,
    RunStatus,
    WelcomeHandoff,
)
from app.models.template import (
    ServiceTemplate,
    TemplateField,
    TemplateFieldSourceType,
    TemplateStage,
    TemplateStageStatus,
    TemplateStageType,
    TemplateStatus,
)


FRONTEND_TYPES_PATH = Path(__file__).resolve().parents[2] / "frontend" / "src" / "api" / "types.ts"


def _read_types_file() -> str:
    return FRONTEND_TYPES_PATH.read_text(encoding="utf-8")


def _assert_union(content: str, name: str, literal_type: Any) -> None:
    expected = " | ".join(f'"{value}"' for value in get_args(literal_type))
    assert f"export type {name} = {expected}" in content


def _interface_block(content: str, interface_name: str) -> str:
    marker = f"export interface {interface_name} {{"
    start = content.index(marker) + len(marker)
    end = content.index("\n}", start)
    return content[start:end]


def _assert_model_fields(content: str, interface_name: str, fields: dict[str, Any]) -> None:
    block = _interface_block(content, interface_name)
    for field_name, field in fields.items():
        if field.exclude:
            continue
        public_name = field.serialization_alias or field.alias or field_name
        assert f"\n  {public_name}:" in block


def test_frontend_types_mirror_backend_contracts() -> None:
    content = _read_types_file()

    assert "Mirrors backend Pydantic models exactly" in content

    _assert_union(content, "Role", Role)
    _assert_union(content, "ToolId", ToolId)
    _assert_union(content, "AgentStatusValue", AgentStatusValue)
    _assert_union(content, "RunStatus", RunStatus)
    _assert_union(content, "BlockerType", BlockerType)
    _assert_union(content, "LogLevel", LogLevel)
    _assert_union(content, "HandoffStatus", HandoffStatus)
    _assert_union(content, "HandoffReason", HandoffReason)
    _assert_union(content, "TemplateStatus", TemplateStatus)
    _assert_union(content, "TemplateFieldSourceType", TemplateFieldSourceType)
    _assert_union(content, "TemplateStageType", TemplateStageType)
    _assert_union(content, "TemplateStageStatus", TemplateStageStatus)

    _assert_model_fields(content, "AgentStatus", AgentStatus.model_fields)
    _assert_model_fields(content, "Blocker", Blocker.model_fields)
    _assert_model_fields(content, "AuditEntry", AuditEntry.model_fields)
    _assert_model_fields(content, "CompletionSummary", CompletionSummary.model_fields)
    _assert_model_fields(content, "WelcomeHandoff", WelcomeHandoff.model_fields)
    _assert_model_fields(content, "TemplateField", TemplateField.model_fields)
    _assert_model_fields(content, "TemplateStage", TemplateStage.model_fields)
    _assert_model_fields(content, "ServiceTemplate", ServiceTemplate.model_fields)
    _assert_model_fields(content, "OnboardingRun", OnboardingRun.model_fields)

    employee_block = _interface_block(content, "EmployeeCreate")
    assert "phone_number: string | null" in employee_block
    assert "phone_number?:" not in employee_block
    assert "connected_service_ids: string[]" in employee_block
    assert "service_connection_ids:" not in employee_block
    assert "service_template_ids:" not in employee_block
    assert 'export type ToolId = "gsuite" | "slack" | "github"' in content
    assert 'export type AgentExecutionMode = "nova_act"' in content
    assert 'export type RuntimeToolMode = "not_ready" | "saved_session" | "live_auth"' in content
    assert "custom_service:" not in employee_block

    welcome_handoff_block = _interface_block(content, "WelcomeHandoff")
    assert "reason: HandoffReason | null" in welcome_handoff_block
    assert "reason?:" not in welcome_handoff_block

    agent_status_block = _interface_block(content, "AgentStatus")
    assert "updated_at: string" in agent_status_block

    onboarding_run_block = _interface_block(content, "OnboardingRun")
    assert "archived_at: string | null" in onboarding_run_block
    assert "restart_of_run_id: string | null" in onboarding_run_block
    assert "connected_services: RunConnectedService[]" in onboarding_run_block
    assert "service_templates:" not in onboarding_run_block
