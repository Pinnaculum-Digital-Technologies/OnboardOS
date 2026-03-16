from __future__ import annotations

import time

from app.core.state import run_store
from app.services.audit import log_event


def begin_agent(run_id: str, tool: str, label: str) -> float:
    started = time.time()
    run_store.update_agent(run_id, tool, status="running", progress=5, current_step="Starting")
    log_event(run_id, "🤖", f"{label} agent started", agent=tool)
    return started


def perform_step(
    run_id: str,
    tool: str,
    *,
    label: str,
    progress: int,
    message: str,
    delay: float = 0.35,
) -> None:
    run_store.update_agent(run_id, tool, progress=progress, current_step=label, completed_step=label)
    log_event(run_id, "•", message, agent=tool)
    time.sleep(delay)


def request_human_action(
    run_id: str,
    tool: str,
    *,
    agent_name: str,
    blocker_type: str,
    description: str,
    step: int,
    step_label: str,
) -> str:
    blocker = run_store.create_blocker(
        run_id,
        agent_name=agent_name,
        blocker_type=blocker_type,
        description=description,
        step=step,
        step_label=step_label,
    )
    run_store.update_agent(run_id, tool, status="blocked", current_step=step_label)
    log_event(run_id, "⏸", f"{agent_name} waiting for human input", "warn", tool)

    event = run_store.get_hitl_event(blocker.id)
    if event is None:
        raise RuntimeError("Missing HITL event")
    event.wait()

    resolved = run_store.get_blocker(run_id, blocker.id)
    if resolved is None or resolved.resolution is None:
        raise RuntimeError("HITL resolution missing")
    if resolved.resolution == "skip":
        raise RuntimeError("Skipped by supervisor")

    run_store.update_agent(run_id, tool, status="running", current_step="Resumed after approval")
    log_event(run_id, "▶", f"{agent_name} resumed by supervisor", "success", tool)
    return resolved.resolution


def complete_agent(run_id: str, tool: str, label: str, started_at: float) -> dict:
    duration = round(time.time() - started_at, 1)
    run_store.update_agent(
        run_id,
        tool,
        status="complete",
        progress=100,
        current_step="Provisioned",
        duration_seconds=duration,
    )
    log_event(run_id, "✅", f"{label} provisioned successfully", "success", tool)
    return {"success": True, "tool": tool, "duration_seconds": duration}


def fail_agent(run_id: str, tool: str, label: str, started_at: float, exc: Exception) -> dict:
    duration = round(time.time() - started_at, 1)
    run_store.update_agent(
        run_id,
        tool,
        status="failed",
        current_step="Failed",
        error=str(exc),
        duration_seconds=duration,
    )
    log_event(run_id, "❌", f"{label} failed: {exc}", "error", tool)
    return {"success": False, "tool": tool, "duration_seconds": duration, "error": str(exc)}
