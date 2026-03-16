from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field


ServiceConnectionStatus = Literal["draft", "auth_required", "ready", "reauth_required", "failed"]
BrowserProfileStatus = Literal["draft", "ready", "invalid", "reauth_required"]
BrowserProfileProvider = Literal["filesystem", "agentcore"]
ConnectionAuthSessionStatus = Literal["pending", "awaiting_admin", "captured", "failed", "expired"]


def utc_now() -> datetime:
    return datetime.now(UTC)


class BrowserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    provider: BrowserProfileProvider
    profile_path: str | None = None
    remote_profile_id: str | None = None
    status: BrowserProfileStatus = "draft"
    last_verified_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ServiceConnection(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    template_id: str
    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    instruction_prompt: str = Field(min_length=1)
    status: ServiceConnectionStatus = "draft"
    browser_profile_id: str | None = None
    last_verified_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ConnectionAuthSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    connection_id: str
    start_url: str
    profile_path: str | None = None
    status: ConnectionAuthSessionStatus = "pending"
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
