from __future__ import annotations

import threading
from urllib.parse import urlparse
from typing import Any

from app.core.config import settings
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.models.run import RunConnectedService
from app.services.audit import log_event
from app.services.connected_service_manager import build_connected_service_manager
from app.services.persistent_service_browser_manager import build_persistent_service_browser_manager
from app.services.session_verification import saved_session_reauth_message

from .hitl_callbacks import OnboardOSCallbacks
from .nova_runtime import (
    GuardrailDecision,
    GuardrailInputState,
    NOVA_ACT_AVAILABLE,
    act_with_retry,
    bootstrap_nova_session,
    has_nova_act_credentials,
    nova_act_api_key,
)
from .simulated import begin_agent, complete_agent, fail_agent

_SERVICE_SESSION_LOCKS: dict[str, threading.Lock] = {}
_SERVICE_SESSION_LOCKS_GUARD = threading.Lock()


def _service_session_lock(service_id: str) -> threading.Lock:
    with _SERVICE_SESSION_LOCKS_GUARD:
        return _SERVICE_SESSION_LOCKS.setdefault(service_id, threading.Lock())


def run_connected_service(run_id: str, employee: EmployeeCreate, connected_service: RunConnectedService) -> dict:
    started = begin_agent(run_id, connected_service.id, connected_service.name)

    if not NOVA_ACT_AVAILABLE:
        return fail_agent(run_id, connected_service.id, connected_service.name, started, RuntimeError("nova-act is not installed"))
    if not has_nova_act_credentials():
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError("NOVA_ACT_API_KEY is not configured for the backend."),
        )
    if connected_service.browser_profile_id is None:
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError("Saved connected service session is unavailable"),
        )

    manager = build_connected_service_manager()
    browser_profile = manager.get_browser_profile(connected_service.browser_profile_id)
    if browser_profile is None or not browser_profile.profile_path:
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError("Saved connected service session is unavailable"),
        )

    service_lock = _service_session_lock(connected_service.id)
    if not service_lock.acquire(blocking=False):
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError(f"{connected_service.name} session is already in use by another onboarding run"),
        )

    callbacks = OnboardOSCallbacks(run_id, connected_service.name, connected_service.id)
    persistent_browser_manager = build_persistent_service_browser_manager()
    bootstrap_ready = threading.Event()
    finished = threading.Event()
    cancelled = threading.Event()
    worker_state: dict[str, Any] = {"result": None, "bootstrap_error": None}

    def _runner() -> None:
        bootstrap = None
        try:
            persistent_browser = persistent_browser_manager.ensure_browser(
                connected_service.id,
                browser_profile.profile_path,
                connected_service.base_url,
                force_restart=False,
                headless=settings.NOVA_ACT_HEADLESS,
            )
            bootstrap = bootstrap_nova_session(
                run_id,
                connected_service.id,
                connected_service.name,
                starting_page=connected_service.base_url,
                cdp_endpoint_url=persistent_browser.ws_url,
                cdp_use_existing_page=False,
                human_input_callbacks=callbacks,
                state_guardrail=_guardrail_for(connected_service.base_url),
                headless=settings.NOVA_ACT_HEADLESS,
                nova_act_api_key=nova_act_api_key(),
            )
            worker_state["bootstrap_error"] = bootstrap.error
            bootstrap_ready.set()

            if cancelled.is_set():
                if bootstrap.ok and bootstrap.close is not None:
                    bootstrap.close()
                return

            if not bootstrap.ok or bootstrap.nova is None or bootstrap.close is None:
                worker_state["result"] = fail_agent(
                    run_id,
                    connected_service.id,
                    connected_service.name,
                    started,
                    RuntimeError(bootstrap.error or f"{connected_service.name} browser startup failed"),
                )
                return

            try:
                run_store.update_agent(run_id, connected_service.id, status="running", progress=25, current_step="Browser ready")
                reauth_message = saved_session_reauth_message(bootstrap.nova)
                if reauth_message is not None:
                    manager.mark_reauth_required(connected_service.id, last_error=reauth_message)
                    log_event(run_id, "🔐", reauth_message, "warn", agent=connected_service.id)
                    worker_state["result"] = fail_agent(
                        run_id,
                        connected_service.id,
                        connected_service.name,
                        started,
                        RuntimeError(reauth_message),
                    )
                    return
                log_event(run_id, "•", f"Run saved instructions: {connected_service.name}", agent=connected_service.id)
                act_with_retry(bootstrap.nova, _connected_service_prompt(employee, connected_service))
                run_store.update_agent(run_id, connected_service.id, completed_step="Saved instructions")
                if not cancelled.is_set():
                    worker_state["result"] = complete_agent(run_id, connected_service.id, connected_service.name, started)
            except Exception as exc:
                if not cancelled.is_set():
                    worker_state["result"] = fail_agent(run_id, connected_service.id, connected_service.name, started, exc)
            finally:
                bootstrap.close()
        finally:
            bootstrap_ready.set()
            finished.set()
            service_lock.release()

    worker = threading.Thread(
        target=_runner,
        name=f"connected-service-run-{run_id}-{connected_service.id}",
        daemon=True,
    )
    try:
        worker.start()
    except Exception:
        service_lock.release()
        raise

    if not bootstrap_ready.wait(timeout=settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS):
        cancelled.set()
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError(f"{connected_service.name} browser bootstrap timed out"),
        )

    finished.wait()
    result = worker_state.get("result")
    if result is None:
        return fail_agent(
            run_id,
            connected_service.id,
            connected_service.name,
            started,
            RuntimeError(worker_state.get("bootstrap_error") or f"{connected_service.name} run ended unexpectedly"),
        )
    return result


def _connected_service_prompt(employee: EmployeeCreate, connected_service: RunConnectedService) -> str:
    lines = [
        f"Connected service: {connected_service.name}",
        f"Base URL: {connected_service.base_url}",
        "Use the authenticated admin session already available in the browser.",
        f"Employee full name: {employee.full_name}",
        f"Employee email: {employee.email}",
        f"Department: {employee.department}",
        f"Role: {employee.role}",
        f"Manager: {employee.manager_name}",
    ]
    if employee.phone_number:
        lines.append(f"Phone number: {employee.phone_number}")
    lines.append("Saved instructions:")
    lines.append(connected_service.instruction_prompt)
    lines.append(f"Stay within the intended service domain for {connected_service.base_url}.")
    lines.append("Confirm success only after the requested onboarding work is complete.")
    return "\n".join(lines)


def _guardrail_for(start_url: str):
    allowed_domain = _registrable_domain(urlparse(start_url).hostname or "")

    def _guardrail(state: GuardrailInputState):
        if GuardrailDecision is None:
            raise RuntimeError("nova-act guardrails are unavailable")

        browser_domain = _registrable_domain(urlparse(getattr(state, "browser_url", "")).hostname or "")
        if not allowed_domain or browser_domain == allowed_domain:
            return GuardrailDecision.PASS
        return GuardrailDecision.BLOCK

    return _guardrail


def _registrable_domain(hostname: str) -> str:
    parts = [part for part in hostname.lower().split(".") if part]
    if len(parts) < 2:
        return hostname.lower()
    return ".".join(parts[-2:])
