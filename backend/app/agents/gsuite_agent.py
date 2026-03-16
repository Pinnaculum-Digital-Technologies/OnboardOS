from __future__ import annotations

import time

from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.services.audit import log_event

from .hitl_callbacks import OnboardOSCallbacks
from .nova_runtime import (
    GuardrailDecision,
    GuardrailInputState,
    NovaAct,
    act_with_retry,
    bootstrap_nova_session,
    browser_profile_for,
    nova_act_api_key,
    real_agent_skip_reason,
    should_use_real_agent,
    ui_takeover_completed,
)
from .simulated import begin_agent, complete_agent, fail_agent


ALLOWED_DOMAINS = {"admin.google.com", "accounts.google.com", "google.com", "myaccount.google.com"}


def run_gsuite_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "gsuite"
    label = "Google Workspace"

    if should_use_real_agent(tool):
        return _run_real_gsuite_agent(run_id, employee)

    started = begin_agent(run_id, tool, label)
    return fail_agent(run_id, tool, label, started, RuntimeError(real_agent_skip_reason(tool)))


def _run_real_gsuite_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "gsuite"
    label = "Google Workspace"
    started = begin_agent(run_id, tool, label)

    try:
        if NovaAct is None or GuardrailDecision is None:
            raise RuntimeError("nova-act is not installed")

        profile = browser_profile_for(tool)
        callbacks = OnboardOSCallbacks(run_id, label, tool)
        bootstrap = bootstrap_nova_session(
            run_id,
            tool,
            label,
            starting_page="https://admin.google.com/ac/users",
            user_data_dir=profile.user_data_dir,
            clone_user_data_dir=profile.clone_user_data_dir,
            human_input_callbacks=callbacks,
            state_guardrail=_guardrail,
            headless=profile.headless,
            nova_act_api_key=nova_act_api_key(),
        )
        if not bootstrap.ok or bootstrap.nova is None or bootstrap.close is None:
            raise RuntimeError(bootstrap.error or f"{label} browser startup failed")

        nova = bootstrap.nova
        try:
            if profile.requires_live_auth:
                log_event(
                    run_id,
                    "🔐",
                    f"{label} needs a live admin sign-in before automation can continue",
                    "warn",
                    tool,
                )
                response = callbacks.ui_takeover(
                    "Sign in to Google Workspace admin in the opened browser, complete any MFA or SSO steps, "
                    "and stop on the Users page once the admin console is ready."
                )
                if not ui_takeover_completed(response):
                    raise RuntimeError("Google Workspace sign-in was canceled")
                run_store.update_agent(
                    run_id,
                    tool,
                    status="running",
                    progress=18,
                    current_step="Authentication complete",
                    completed_step="Admin sign-in complete",
                )
            else:
                run_store.update_agent(run_id, tool, completed_step="Saved admin session loaded")

            run_store.update_agent(
                run_id,
                tool,
                progress=22,
                current_step="Open Add User flow",
                completed_step="Session ready",
            )
            act_with_retry(
                nova,
                "Make sure the Google Workspace admin Users page is open and ready for user creation before continuing.",
            )
            act_with_retry(nova, "Open the add-user flow from the Google Workspace admin users page.")

            parts = employee.full_name.strip().split()
            first_name = parts[0]
            last_name = " ".join(parts[1:]) or parts[0]

            run_store.update_agent(run_id, tool, progress=35, current_step="Enter employee name")
            act_with_retry(nova, "Click on the first-name field.")
            nova.page.keyboard.type(first_name)
            act_with_retry(nova, "Click on the last-name field.")
            nova.page.keyboard.type(last_name)

            run_store.update_agent(run_id, tool, progress=55, current_step="Enter account username")
            act_with_retry(nova, "Click on the username field.")
            nova.page.keyboard.type(employee.email.split("@")[0])

            run_store.update_agent(run_id, tool, progress=75, current_step="Set organizational unit")
            act_with_retry(nova, f"Set the organizational unit to '{employee.department}'.")

            run_store.update_agent(run_id, tool, progress=90, current_step="Confirm account creation")
            act_with_retry(nova, "Submit the form to create the user account.")

            result = act_with_retry(
                nova,
                "Return true if the account creation confirmation is visible; otherwise return false.",
                schema={"type": "boolean"},
            )
            confirmed = getattr(result, "parsed_response", result)
            if not confirmed:
                raise RuntimeError("Account creation was not confirmed on the page")
        finally:
            bootstrap.close()

        return complete_agent(run_id, tool, label, started)
    except Exception as exc:
        return fail_agent(run_id, tool, label, started, exc)


def _guardrail(state: GuardrailInputState):
    if GuardrailDecision is None:
        raise RuntimeError("nova-act guardrails are unavailable")
    if any(domain in state.browser_url for domain in ALLOWED_DOMAINS):
        return GuardrailDecision.PASS
    return GuardrailDecision.BLOCK
