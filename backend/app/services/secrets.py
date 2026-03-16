from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.core.config import settings

try:
    import boto3
except Exception:  # pragma: no cover - optional dependency in local demo mode
    boto3 = None  # type: ignore[assignment]


_MOCK_SECRETS: dict[str, dict[str, Any]] = {
    "onboardos/gsuite": {"note": "mock session-backed secret"},
    "onboardos/slack": {"note": "mock session-backed secret"},
    "onboardos/github": {"note": "mock session-backed secret"},
}


def tool_secret_name(tool: str) -> str:
    return f"{settings.SECRETS_PREFIX}/{tool}"


@lru_cache(maxsize=32)
def get_secret(secret_name: str) -> dict[str, Any]:
    """
    Fetch a JSON secret from AWS Secrets Manager.

    The current app does not require this for the happy path because browser
    sessions carry authentication, but production deployments commonly need
    companion secrets such as org metadata or future telephony credentials.
    """
    if settings.USE_MOCK_SECRETS:
        return _MOCK_SECRETS.get(secret_name, {})

    if boto3 is None:
        raise RuntimeError("boto3 is not installed")

    client = boto3.client("secretsmanager", region_name=settings.AWS_REGION)
    response = client.get_secret_value(SecretId=secret_name)
    secret_value = response.get("SecretString")
    if not secret_value:
        return {}
    return json.loads(secret_value)
