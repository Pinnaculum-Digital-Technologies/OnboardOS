from __future__ import annotations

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


ALLOWED_DOMAINS = {"slack.com", "app.slack.com"}
DEPARTMENT_CHANNELS = {
    "engineering": ["#general", "#engineering", "#dev-alerts"],
    "design": ["#general", "#design"],
    "sales": ["#general", "#sales"],
}


def run_slack_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "slack"
    label = "Slack"

    if should_use_real_agent(tool):
        return _run_real_slack_agent(run_id, employee)

    started = begin_agent(run_id, tool, label)
    return fail_agent(run_id, tool, label, started, RuntimeError(real_agent_skip_reason(tool)))


def _run_real_slack_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "slack"
    label = "Slack"
    started = begin_agent(run_id, tool, label)
    channels = DEPARTMENT_CHANNELS.get(employee.department.lower(), ["#general"])

    try:
        if NovaAct is None or GuardrailDecision is None:
            raise RuntimeError("nova-act is not installed")

        profile = browser_profile_for(tool)
        callbacks = OnboardOSCallbacks(run_id, label, tool)
        bootstrap = bootstrap_nova_session(
            run_id,
            tool,
            label,
            starting_page="https://slack.com/admin",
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
                    f"{label} needs a live workspace-admin sign-in before automation can continue",
                    "warn",
                    tool,
                )
                response = callbacks.ui_takeover(
                    "Sign in to Slack admin in the opened browser, complete any MFA or SSO steps, "
                    "and stop on the member invitation screen once the workspace admin console is ready."
                )
                if not ui_takeover_completed(response):
                    raise RuntimeError("Slack admin sign-in was canceled")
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

            run_store.update_agent(run_id, tool, progress=22, current_step="Open invite members flow")
            act_with_retry(
                nova,
                "Make sure the Slack workspace admin member invitation flow is open and ready before continuing.",
            )
            act_with_retry(nova, "Open the workspace invitation flow for adding a new member.")

            run_store.update_agent(run_id, tool, progress=40, current_step="Enter invitee email")
            act_with_retry(nova, "Click on the invitee email field.")
            nova.page.keyboard.type(employee.email)

            run_store.update_agent(run_id, tool, progress=60, current_step="Set member role")
            act_with_retry(nova, "Set the invitee role to Member.")

            run_store.update_agent(run_id, tool, progress=80, current_step="Assign default channels")
            for channel in channels:
                act_with_retry(nova, f"Search for and select the channel {channel}.")

            run_store.update_agent(run_id, tool, progress=92, current_step="Send invitation")
            act_with_retry(nova, "Send the Slack invitation.")

            result = act_with_retry(
                nova,
                "Return true if the invitation confirmation is visible; otherwise return false.",
                schema={"type": "boolean"},
            )
            confirmed = getattr(result, "parsed_response", result)
            if not confirmed:
                raise RuntimeError("Slack invitation was not confirmed on the page")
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
