from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

AgentStatusValue = Literal["queued", "running", "blocked", "complete", "failed"]


def utc_now() -> datetime:
    return datetime.now(UTC)


class AgentStatus(BaseModel):
    id: str
    tool: str
    name: str
    icon: str
    status: AgentStatusValue = "queued"
    progress: int = 0
    current_step: str | None = None
    completed_steps: list[str] = Field(default_factory=list)
    error: str | None = None
    duration_seconds: float | None = None
    updated_at: datetime = Field(default_factory=utc_now)
