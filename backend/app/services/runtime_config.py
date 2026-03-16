from __future__ import annotations

import os

from app.agents.nova_runtime import (
    NOVA_ACT_AVAILABLE,
    existing_session_dir,
    has_nova_act_credentials,
    real_agent_preflight_error,
)
from app.core.config import BACKEND_DIR, settings
from app.models.runtime import RuntimeConfigResponse, RuntimeConfigUpdate, ToolRuntimeStatus


TOOL_LABELS = {
    "gsuite": "Google Workspace",
    "slack": "Slack",
    "github": "GitHub",
}
ENV_PATH = BACKEND_DIR / ".env"


def get_runtime_config() -> RuntimeConfigResponse:
    tool_statuses = [_tool_status(tool) for tool in TOOL_LABELS]
    issues = _issues(tool_statuses)
    live_enabled = [tool.live_enabled for tool in tool_statuses]

    return RuntimeConfigResponse(
        app_env=settings.APP_ENV,
        nova_act_available=NOVA_ACT_AVAILABLE,
        nova_act_api_key_set=has_nova_act_credentials(),
        github_org=None if settings.GITHUB_ORG == "YOUR_ORG" else settings.GITHUB_ORG,
        agent_execution_mode=settings.AGENT_EXECUTION_MODE,
        nova_act_headless=settings.NOVA_ACT_HEADLESS,
        sessions_dir=settings.SESSIONS_DIR,
        live_agent_ready=any(live_enabled),
        all_tools_live_ready=all(live_enabled),
        issues=issues,
        tools=tool_statuses,
    )


def validate_tools_live_ready(tools: list[str]) -> list[str]:
    issues: list[str] = []
    for tool in tools:
        status = _tool_status(tool)
        if not status.live_enabled:
            issues.append(f"{status.label}: {status.detail}")
    return issues


def update_runtime_config(payload: RuntimeConfigUpdate) -> RuntimeConfigResponse:
    if payload.nova_act_api_key is not None and payload.nova_act_api_key.strip():
        api_key = payload.nova_act_api_key.strip()
        settings.NOVA_ACT_API_KEY = api_key
        os.environ["NOVA_ACT_API_KEY"] = api_key

    if payload.github_org is not None:
        github_org = payload.github_org.strip()
        settings.GITHUB_ORG = github_org or "YOUR_ORG"
        os.environ["GITHUB_ORG"] = settings.GITHUB_ORG

    if payload.agent_execution_mode is not None:
        settings.AGENT_EXECUTION_MODE = payload.agent_execution_mode
        os.environ["AGENT_EXECUTION_MODE"] = payload.agent_execution_mode

    if payload.nova_act_headless is not None:
        settings.NOVA_ACT_HEADLESS = payload.nova_act_headless
        os.environ["NOVA_ACT_HEADLESS"] = "true" if payload.nova_act_headless else "false"

    if payload.persist_to_env:
        _write_env_file()

    return get_runtime_config()


def _tool_status(tool: str) -> ToolRuntimeStatus:
    label = TOOL_LABELS[tool]

    if not NOVA_ACT_AVAILABLE:
        return ToolRuntimeStatus(
            tool=tool,  # type: ignore[arg-type]
            label=label,
            live_enabled=False,
            mode="not_ready",
            detail="nova-act is not installed in the backend environment.",
        )

    if not has_nova_act_credentials():
        return ToolRuntimeStatus(
            tool=tool,  # type: ignore[arg-type]
            label=label,
            live_enabled=False,
            mode="not_ready",
            detail="Set NOVA_ACT_API_KEY to enable live browser automation.",
        )

    preflight_error = real_agent_preflight_error(tool)
    if preflight_error is not None:
        return ToolRuntimeStatus(
            tool=tool,  # type: ignore[arg-type]
            label=label,
            live_enabled=False,
            mode="not_ready",
            detail=preflight_error,
        )

    session_dir = existing_session_dir(tool)
    if session_dir is not None:
        return ToolRuntimeStatus(
            tool=tool,  # type: ignore[arg-type]
            label=label,
            live_enabled=True,
            mode="saved_session",
            detail=f"Saved admin session found at {session_dir}.",
        )

    return ToolRuntimeStatus(
        tool=tool,  # type: ignore[arg-type]
        label=label,
        live_enabled=True,
        mode="live_auth",
        detail="Will open a visible browser and pause for a live sign-in when needed.",
    )


def _issues(tool_statuses: list[ToolRuntimeStatus]) -> list[str]:
    issues: list[str] = []

    if not NOVA_ACT_AVAILABLE:
        issues.append("nova-act is not installed in the backend environment.")
        return issues

    if not has_nova_act_credentials():
        issues.append("NOVA_ACT_API_KEY is not configured for the backend.")

    if settings.GITHUB_ORG == "YOUR_ORG":
        issues.append("GitHub live automation needs GITHUB_ORG to be set.")

    disabled_tools = [tool.label for tool in tool_statuses if not tool.live_enabled]
    if disabled_tools and len(disabled_tools) != len(tool_statuses):
        issues.append(f"Some tools still need configuration: {', '.join(disabled_tools)}.")

    return issues


def _write_env_file() -> None:
    ENV_PATH.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(
        [
            f"APP_ENV={_quote(settings.APP_ENV)}",
            f"FRONTEND_URL={_quote(settings.FRONTEND_URL)}",
            f"SECRET_KEY={_quote(settings.SECRET_KEY)}",
            f"AWS_REGION={_quote(settings.AWS_REGION)}",
            f"AWS_S3_BUCKET={_quote(settings.AWS_S3_BUCKET)}",
            f"CLOUDWATCH_LOG_GROUP={_quote(settings.CLOUDWATCH_LOG_GROUP)}",
            f"NOVA_ACT_API_KEY={_quote(settings.NOVA_ACT_API_KEY or '')}",
            f"SESSIONS_DIR={_quote(settings.SESSIONS_DIR)}",
            f"GITHUB_ORG={_quote(settings.GITHUB_ORG)}",
            f"AGENT_EXECUTION_MODE={_quote(settings.AGENT_EXECUTION_MODE)}",
            f"NOVA_ACT_HEADLESS={'true' if settings.NOVA_ACT_HEADLESS else 'false'}",
            f"NOVA_ACT_IGNORE_HTTPS_ERRORS={'true' if settings.NOVA_ACT_IGNORE_HTTPS_ERRORS else 'false'}",
            f"NOVA_ACT_LOGS_DIR={_quote(settings.NOVA_ACT_LOGS_DIR)}",
            f"SECRETS_PREFIX={_quote(settings.SECRETS_PREFIX)}",
            f"USE_MOCK_SECRETS={'true' if settings.USE_MOCK_SECRETS else 'false'}",
            "",
        ]
    )
    ENV_PATH.write_text(content, encoding="utf-8")


def _quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
