from __future__ import annotations

import time

from app.core.config import settings
from app.core.state import run_store
from app.models.run import AuditEntry, LogLevel

try:
    import boto3
except Exception:  # pragma: no cover - optional dependency in local demo mode
    boto3 = None  # type: ignore[assignment]


_cloudwatch = None


def _cloudwatch_client():
    global _cloudwatch
    if _cloudwatch is None and boto3 is not None:
        _cloudwatch = boto3.client("logs", region_name=settings.AWS_REGION)
    return _cloudwatch


def log_event(
    run_id: str,
    icon: str,
    message: str,
    level: LogLevel = "info",
    agent: str | None = None,
) -> None:
    entry = AuditEntry(icon=icon, message=message, level=level, agent=agent)
    run_store.add_audit(run_id, entry)

    if not settings.is_production:
        return

    client = _cloudwatch_client()
    if client is None:
        return

    try:
        client.put_log_events(
            logGroupName=settings.CLOUDWATCH_LOG_GROUP,
            logStreamName=run_id,
            logEvents=[
                {
                    "timestamp": int(time.time() * 1000),
                    "message": f"[{level.upper()}] {icon} {message}",
                }
            ],
        )
    except Exception:
        # CloudWatch export is best-effort and must not affect onboarding runs.
        return
