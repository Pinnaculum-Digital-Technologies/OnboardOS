from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


ConnectedServiceStatus = Literal["draft", "auth_required", "ready", "reauth_required", "failed"]
ConnectedServiceAuthSessionStatus = Literal["pending", "awaiting_admin", "captured", "failed", "expired"]


def utc_now() -> datetime:
    return datetime.now(UTC)


class ConnectedService(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    instruction_prompt: str = Field(min_length=1)
    status: ConnectedServiceStatus = "draft"
    browser_profile_id: str | None = None
    last_verified_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ConnectedServiceAuthSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    service_id: str
    start_url: str
    profile_path: str | None = None
    status: ConnectedServiceAuthSessionStatus = "pending"
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
