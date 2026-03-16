from typing import Literal

from pydantic import BaseModel, Field

from .employee import ToolId


AgentExecutionMode = Literal["nova_act"]
RuntimeToolMode = Literal["not_ready", "saved_session", "live_auth"]


class ToolRuntimeStatus(BaseModel):
    tool: ToolId
    label: str
    live_enabled: bool
    mode: RuntimeToolMode
    detail: str


class RuntimeConfigResponse(BaseModel):
    app_env: str
    nova_act_available: bool
    nova_act_api_key_set: bool
    github_org: str | None
    agent_execution_mode: AgentExecutionMode
    nova_act_headless: bool
    sessions_dir: str
    live_agent_ready: bool
    all_tools_live_ready: bool
    issues: list[str] = Field(default_factory=list)
    tools: list[ToolRuntimeStatus] = Field(default_factory=list)


class RuntimeConfigUpdate(BaseModel):
    nova_act_api_key: str | None = None
    github_org: str | None = None
    agent_execution_mode: AgentExecutionMode | None = None
    nova_act_headless: bool | None = None
    persist_to_env: bool = True
