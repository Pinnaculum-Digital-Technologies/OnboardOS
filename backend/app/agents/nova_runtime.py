from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any
from collections.abc import Callable

from app.core.config import settings
from app.core.state import run_store
from app.services.audit import log_event

try:
    from nova_act import (
        ActAgentError,
        ActClientError,
        ActExecutionError,
        ActServerError,
        GuardrailDecision,
        GuardrailInputState,
        NovaAct,
    )
    from nova_act.tools.human.interface.human_input_callback import ApprovalResponse, UiTakeoverResponse
except Exception:  # pragma: no cover - optional dependency in demo mode
    ActAgentError = None  # type: ignore[assignment]
    ActClientError = None  # type: ignore[assignment]
    ActExecutionError = None  # type: ignore[assignment]
    ActServerError = None  # type: ignore[assignment]
    GuardrailDecision = None  # type: ignore[assignment]
    GuardrailInputState = Any  # type: ignore[assignment]
    NovaAct = None  # type: ignore[assignment]
    ApprovalResponse = None  # type: ignore[assignment]
    UiTakeoverResponse = None  # type: ignore[assignment]


NOVA_ACT_AVAILABLE = NovaAct is not None and GuardrailDecision is not None


@dataclass(frozen=True)
class BrowserProfile:
    user_data_dir: str | None
    clone_user_data_dir: bool
    headless: bool
    requires_live_auth: bool


@dataclass(frozen=True)
class NovaBootstrapResult:
    ok: bool
    nova: Any | None = None
    close: Callable[[], None] | None = None
    error: str | None = None


def nova_act_api_key() -> str | None:
    return settings.NOVA_ACT_API_KEY or os.environ.get("NOVA_ACT_API_KEY")


def has_nova_act_credentials() -> bool:
    return bool(nova_act_api_key())


def configure_nova_act_environment() -> None:
    api_key = nova_act_api_key()
    if api_key and not os.environ.get("NOVA_ACT_API_KEY"):
        os.environ["NOVA_ACT_API_KEY"] = api_key
    # Always skip Playwright's auto-install.  The auto-install runs
    # `playwright install chromium --with-deps` which invokes sudo and
    # hangs indefinitely in a server process.  Users should run
    # `python -m playwright install chromium` once before starting the app.
    if not os.environ.get("NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL"):
        os.environ["NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL"] = "true"


def _run_exists(run_id: str) -> bool:
    return run_store.get(run_id) is not None


def _safe_update_agent(run_id: str, tool: str, **kwargs: Any) -> None:
    if _run_exists(run_id):
        run_store.update_agent(run_id, tool, **kwargs)


def _safe_log_event(
    run_id: str,
    icon: str,
    message: str,
    level: str = "info",
    agent: str | None = None,
) -> None:
    if _run_exists(run_id):
        log_event(run_id, icon, message, level, agent)


def bootstrap_nova_session(
    run_id: str,
    tool: str,
    label: str,
    *,
    starting_page: str | None,
    timeout_seconds: float | None = None,
    user_data_dir: str | None = None,
    clone_user_data_dir: bool = False,
    cdp_endpoint_url: str | None = None,
    cdp_use_existing_page: bool = False,
    human_input_callbacks: Any | None = None,
    state_guardrail: Any | None = None,
    headless: bool = False,
    nova_act_api_key: str | None = None,
) -> NovaBootstrapResult:
    if NovaAct is None:
        return NovaBootstrapResult(ok=False, error="nova-act is not installed")

    effective_timeout = timeout_seconds
    if effective_timeout is None:
        effective_timeout = settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS

    configure_nova_act_environment()
    _safe_update_agent(run_id, tool, status="running", progress=10, current_step="Bootstrapping browser")
    _safe_log_event(run_id, "🟠", f"Bootstrapping browser for {label}", agent=tool)

    logs_dir = os.path.join(settings.NOVA_ACT_LOGS_DIR, run_id, tool)
    os.makedirs(logs_dir, exist_ok=True)

    try:
        started = time.monotonic()
        context = NovaAct(
            starting_page=starting_page,
            user_data_dir=user_data_dir,
            clone_user_data_dir=clone_user_data_dir,
            cdp_endpoint_url=cdp_endpoint_url,
            cdp_use_existing_page=cdp_use_existing_page,
            human_input_callbacks=human_input_callbacks,
            state_guardrail=state_guardrail,
            headless=headless,
            nova_act_api_key=nova_act_api_key,
            ignore_https_errors=settings.NOVA_ACT_IGNORE_HTTPS_ERRORS,
            logs_directory=logs_dir,
            tty=False,
        )
        session = context.__enter__()
        elapsed = time.monotonic() - started
        if elapsed > effective_timeout:
            context.__exit__(None, None, None)
            error = f"{label} browser bootstrap timed out"
            _safe_log_event(run_id, "❌", error, "error", tool)
            return NovaBootstrapResult(ok=False, error=error)
    except Exception as exc:
        error = f"{label} browser startup failed: {exc}"
        _safe_log_event(run_id, "❌", error, "error", tool)
        return NovaBootstrapResult(ok=False, error=error)

    _safe_update_agent(run_id, tool, progress=15, current_step="Browser ready", completed_step="Bootstrapping browser")
    _safe_log_event(run_id, "✅", f"{label} browser ready", "success", tool)
    return NovaBootstrapResult(ok=True, nova=session, close=lambda: context.__exit__(None, None, None))


def session_dir_for(tool: str) -> str:
    return os.path.join(settings.SESSIONS_DIR, tool)


def existing_session_dir(tool: str) -> str | None:
    session_dir = session_dir_for(tool)
    if not os.path.isdir(session_dir):
        return None
    try:
        with os.scandir(session_dir) as entries:
            return session_dir if any(True for _ in entries) else None
    except OSError:
        return session_dir


def browser_profile_for(tool: str) -> BrowserProfile:
    session_dir = existing_session_dir(tool)
    if session_dir is not None:
        return BrowserProfile(
            user_data_dir=session_dir,
            clone_user_data_dir=True,
            headless=settings.NOVA_ACT_HEADLESS,
            requires_live_auth=False,
        )
    return BrowserProfile(
        user_data_dir=None,
        clone_user_data_dir=False,
        headless=False,
        requires_live_auth=True,
    )


def real_agent_preflight_error(tool: str) -> str | None:
    if tool == "github" and settings.GITHUB_ORG == "YOUR_ORG":
        return "GITHUB_ORG is not set"
    return None


def should_use_real_agent(tool: str) -> bool:
    if not NOVA_ACT_AVAILABLE:
        return False
    if not has_nova_act_credentials():
        return False
    preflight_error = real_agent_preflight_error(tool)
    if preflight_error is not None:
        return False
    return True


def real_agent_skip_reason(tool: str) -> str:
    if not NOVA_ACT_AVAILABLE:
        return "nova-act is not installed"
    if not has_nova_act_credentials():
        return "NOVA_ACT_API_KEY is not set"
    preflight_error = real_agent_preflight_error(tool)
    if preflight_error is not None:
        return preflight_error
    return "real-agent execution unavailable"


def approval_granted(response: Any) -> bool:
    if ApprovalResponse is None:
        return bool(response)
    return response == ApprovalResponse.YES


def ui_takeover_completed(response: Any) -> bool:
    if UiTakeoverResponse is None:
        return bool(response)
    return response == UiTakeoverResponse.COMPLETE


def act_with_retry(
    nova: NovaAct,
    prompt: str,
    *,
    schema: dict[str, Any] | None = None,
    max_retries: int = 2,
) -> Any:
    current_prompt = prompt
    for attempt in range(max_retries + 1):
        try:
            return nova.act(current_prompt, schema=schema)
        except Exception as exc:
            if ActClientError is not None and isinstance(exc, ActClientError):
                raise
            if ActExecutionError is not None and isinstance(exc, ActExecutionError):
                raise
            if ActAgentError is not None and isinstance(exc, ActAgentError):
                if attempt == max_retries:
                    raise
                current_prompt = f"Try again from a clean state: {prompt}"
                continue
            if ActServerError is not None and isinstance(exc, ActServerError):
                if attempt == max_retries:
                    raise
                time.sleep(2**attempt)
                continue
            raise
