from __future__ import annotations

from app.core.config import settings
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


ALLOWED_DOMAINS = {"github.com", "github.dev", "githubassets.com"}
ROLE_TEAMS = {
    "software_engineer": ["developers", "engineering"],
    "designer": ["design", "product"],
    "manager": ["managers", "engineering"],
    "sales": [],
}


def run_github_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "github"
    label = "GitHub"

    if should_use_real_agent(tool):
        return _run_real_github_agent(run_id, employee)

    started = begin_agent(run_id, tool, label)
    return fail_agent(run_id, tool, label, started, RuntimeError(real_agent_skip_reason(tool)))


def _run_real_github_agent(run_id: str, employee: EmployeeCreate) -> dict:
    tool = "github"
    label = "GitHub"
    started = begin_agent(run_id, tool, label)
    teams = ROLE_TEAMS.get(employee.role, [])

    try:
        if NovaAct is None or GuardrailDecision is None:
            raise RuntimeError("nova-act is not installed")
        if settings.GITHUB_ORG == "YOUR_ORG":
            raise RuntimeError("Set GITHUB_ORG before running the real GitHub agent")

        profile = browser_profile_for(tool)
        callbacks = OnboardOSCallbacks(run_id, label, tool)
        bootstrap = bootstrap_nova_session(
            run_id,
            tool,
            label,
            starting_page=f"https://github.com/orgs/{settings.GITHUB_ORG}/people",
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
                    f"{label} needs a live organization-admin sign-in before automation can continue",
                    "warn",
                    tool,
                )
                response = callbacks.ui_takeover(
                    f"Sign in to GitHub in the opened browser, complete any MFA or SSO steps, navigate to the "
                    f"{settings.GITHUB_ORG} organization People page, and continue once the invitation screen is ready."
                )
                if not ui_takeover_completed(response):
                    raise RuntimeError("GitHub admin sign-in was canceled")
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

            run_store.update_agent(run_id, tool, progress=22, current_step="Open invite member flow")
            act_with_retry(
                nova,
                f"Make sure the GitHub organization People page for {settings.GITHUB_ORG} is open and ready before continuing.",
            )
            act_with_retry(nova, "Open the GitHub organization member invitation flow.")

            run_store.update_agent(run_id, tool, progress=45, current_step="Enter username or email")
            act_with_retry(nova, "Click on the username or email field.")
            nova.page.keyboard.type(employee.email)

            if teams:
                run_store.update_agent(run_id, tool, progress=70, current_step="Assign default teams")
                for team in teams:
                    act_with_retry(nova, f"Assign the invited member to the {team} team.")

            run_store.update_agent(run_id, tool, progress=85, current_step="Set organization role")
            act_with_retry(nova, "Set the organization role to Member.")

            run_store.update_agent(run_id, tool, progress=92, current_step="Send invitation")
            act_with_retry(nova, "Send the GitHub organization invitation.")

            result = act_with_retry(
                nova,
                "Return true if the organization invitation was sent successfully; otherwise return false.",
                schema={"type": "boolean"},
            )
            confirmed = getattr(result, "parsed_response", result)
            if not confirmed:
                raise RuntimeError("GitHub invitation was not confirmed on the page")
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
