from __future__ import annotations

from app.models.run import CompletionSummary, OnboardingRun, RunStatus, WelcomeHandoff
from app.services.audit import log_event
from app.services.sonic import generate_welcome_script, send_welcome_voice_handoff


TERMINAL_RUN_STATUSES: set[RunStatus] = {"complete", "complete_with_errors", "failed"}


def is_terminal_run_status(status: RunStatus) -> bool:
    return status in TERMINAL_RUN_STATUSES


def derive_tool_totals(run: OnboardingRun) -> tuple[int, int, int]:
    total_tools = len(run.agents)
    successful_tools = sum(agent.status == "complete" for agent in run.agents)
    failed_tools = total_tools - successful_tools
    return total_tools, successful_tools, failed_tools


def build_completion_summary(run: OnboardingRun) -> CompletionSummary:
    if not is_terminal_run_status(run.status):
        raise ValueError(f"Run {run.id} is not in a terminal state")
    if run.completed_at is None:
        raise ValueError(f"Run {run.id} is missing completed_at")

    total_tools, successful_tools, failed_tools = derive_tool_totals(run)
    duration_seconds = run.duration_seconds
    if duration_seconds is None:
        duration_seconds = max((run.completed_at - run.created_at).total_seconds(), 0.0)

    return CompletionSummary(
        terminal_status=run.status,
        finished_at=run.completed_at,
        total_tools=total_tools,
        successful_tools=successful_tools,
        failed_tools=failed_tools,
        duration_seconds=duration_seconds,
    )


def build_welcome_handoff(run: OnboardingRun) -> WelcomeHandoff:
    if not is_terminal_run_status(run.status):
        raise ValueError(f"Run {run.id} is not in a terminal state")

    message_preview = generate_welcome_script(run.employee)

    if run.status != "complete":
        return WelcomeHandoff(
            status="skipped",
            reason="run_not_fully_complete",
            message_preview=message_preview,
        )

    if not run.employee.phone_number:
        return WelcomeHandoff(
            status="skipped",
            reason="missing_phone_number",
            message_preview=message_preview,
        )

    try:
        return send_welcome_voice_handoff(run.employee)
    except Exception:
        return WelcomeHandoff(
            status="failed",
            reason=None,
            message_preview=message_preview,
        )


def _log_welcome_handoff(run: OnboardingRun, handoff: WelcomeHandoff) -> None:
    if handoff.status in {"mocked", "queued"}:
        icon = "phone"
        level = "success"
    elif handoff.status == "skipped":
        icon = "phone-off"
        level = "info"
    else:
        icon = "phone-error"
        level = "error"

    if handoff.reason is None:
        message = f"Welcome handoff {handoff.status}"
    else:
        message = f"Welcome handoff {handoff.status} ({handoff.reason})"

    log_event(run.id, icon, message, level, agent="sonic")


def finalize_run_completion(run: OnboardingRun) -> tuple[CompletionSummary, WelcomeHandoff]:
    summary = build_completion_summary(run)
    handoff = build_welcome_handoff(run)
    _log_welcome_handoff(run, handoff)
    return summary, handoff
