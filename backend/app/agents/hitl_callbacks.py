from __future__ import annotations

from app.core.state import run_store
from app.services.audit import log_event

try:
    from nova_act.tools.human.interface.human_input_callback import (
        ApprovalResponse,
        HumanInputCallbacksBase,
        UiTakeoverResponse,
    )
except Exception:  # pragma: no cover - local fallback when nova-act is unavailable
    ApprovalResponse = None  # type: ignore[assignment]
    UiTakeoverResponse = None  # type: ignore[assignment]

    try:
        from nova_act import HumanInputCallbacksBase  # type: ignore[attr-defined]
    except Exception:
        class HumanInputCallbacksBase:  # type: ignore[no-redef]
            """Fallback base class used when nova-act is not installed."""


def _approval_response(approved: bool):
    if ApprovalResponse is None:
        return approved
    return ApprovalResponse.YES if approved else ApprovalResponse.CANCEL


def _ui_takeover_response(completed: bool):
    if UiTakeoverResponse is None:
        return completed
    return UiTakeoverResponse.COMPLETE if completed else UiTakeoverResponse.CANCEL


def _screenshot_url(most_recent_screenshot: str | None) -> str | None:
    if not most_recent_screenshot:
        return None
    return f"data:image/png;base64,{most_recent_screenshot}"


class OnboardOSCallbacks(HumanInputCallbacksBase):
    def __init__(self, run_id: str, agent_name: str, tool: str) -> None:
        super().__init__()
        self.run_id = run_id
        self.agent_name = agent_name
        self.tool = tool

    def approve(self, prompt: str):
        blocker = run_store.create_blocker(
            self.run_id,
            agent_name=self.agent_name,
            blocker_type="approval",
            description=prompt,
            step=self._current_step_number(),
            step_label="Supervisor approval required",
            screenshot_url=_screenshot_url(getattr(self, "most_recent_screenshot", None)),
        )
        run_store.update_agent(self.run_id, self.tool, status="blocked", current_step="Supervisor approval required")
        log_event(self.run_id, "⏸", f"{self.agent_name} paused for approval", "warn", self.tool)

        event = run_store.get_hitl_event(blocker.id)
        if event is None:
            return _approval_response(False)

        event.wait()

        resolved = run_store.get_blocker(self.run_id, blocker.id)
        approved = resolved is not None and resolved.resolution == "proceed"
        next_status = "running" if approved else "failed"
        next_step = "Resumed after approval" if approved else "Skipped by supervisor"
        run_store.update_agent(self.run_id, self.tool, status=next_status, current_step=next_step)
        log_event(
            self.run_id,
            "▶" if approved else "⏭",
            f"{self.agent_name} {'resumed' if approved else 'was skipped'} by supervisor",
            "success" if approved else "warn",
            self.tool,
        )
        return _approval_response(approved)

    def ui_takeover(self, prompt: str):
        blocker = run_store.create_blocker(
            self.run_id,
            agent_name=self.agent_name,
            blocker_type="ui_takeover",
            description=prompt,
            step=self._current_step_number(),
            step_label=self._extract_step_label(prompt),
            screenshot_url=_screenshot_url(getattr(self, "most_recent_screenshot", None)),
        )
        run_store.update_agent(self.run_id, self.tool, status="blocked", current_step=blocker.step_label)
        log_event(self.run_id, "🖐", f"{self.agent_name} requested UI takeover", "warn", self.tool)

        event = run_store.get_hitl_event(blocker.id)
        if event is None:
            return _ui_takeover_response(False)

        event.wait()

        resolved = run_store.get_blocker(self.run_id, blocker.id)
        completed = resolved is not None and resolved.resolution == "proceed"
        next_status = "running" if completed else "failed"
        next_step = "Resumed after takeover" if completed else "Skipped by supervisor"
        run_store.update_agent(self.run_id, self.tool, status=next_status, current_step=next_step)
        log_event(
            self.run_id,
            "▶" if completed else "⏭",
            f"{self.agent_name} {'regained control' if completed else 'was skipped'} after UI takeover",
            "success" if completed else "warn",
            self.tool,
        )
        return _ui_takeover_response(completed)

    def _current_step_number(self) -> int:
        run = run_store.get(self.run_id)
        if run is None:
            return 1
        agent = next((item for item in run.agents if item.tool == self.tool), None)
        if agent is None:
            return 1
        return len(agent.completed_steps) + 1

    def _extract_step_label(self, prompt: str) -> str:
        lower_prompt = prompt.lower()
        if "mfa" in lower_prompt or "two-factor" in lower_prompt:
            return "MFA verification required"
        if "captcha" in lower_prompt:
            return "CAPTCHA detected"
        if "login" in lower_prompt or "sign in" in lower_prompt:
            return "Login required"
        return "Manual action required"
