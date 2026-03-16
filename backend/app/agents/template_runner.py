from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from app.core.config import settings
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.models.service_connection import ServiceConnection as StoredServiceConnection
from app.models.template import ServiceTemplate, TemplateField, TemplateStage
from app.services.service_connection_manager import build_connection_manager
from app.services.audit import log_event

from .hitl_callbacks import OnboardOSCallbacks
from .nova_runtime import (
    GuardrailDecision,
    GuardrailInputState,
    NOVA_ACT_AVAILABLE,
    act_with_retry,
    bootstrap_nova_session,
    browser_profile_for,
    has_nova_act_credentials,
    nova_act_api_key,
    ui_takeover_completed,
)
from .simulated import begin_agent, complete_agent, fail_agent


def run_template_service(run_id: str, employee: EmployeeCreate, service_template: ServiceTemplate) -> dict:
    started = begin_agent(run_id, service_template.slug, service_template.name)
    start_url = _resolved_start_url(service_template)
    connection = _selected_ready_connection(employee, service_template)

    if not NOVA_ACT_AVAILABLE:
        return fail_agent(run_id, service_template.slug, service_template.name, started, RuntimeError("nova-act is not installed"))
    if not has_nova_act_credentials():
        return fail_agent(
            run_id,
            service_template.slug,
            service_template.name,
            started,
            RuntimeError("NOVA_ACT_API_KEY is not configured for the backend."),
        )

    profile = _runtime_profile_for(employee, service_template, connection=connection)
    callbacks = OnboardOSCallbacks(run_id, service_template.name, service_template.slug)
    bootstrap = bootstrap_nova_session(
        run_id,
        service_template.slug,
        service_template.name,
        starting_page=start_url,
        user_data_dir=profile.user_data_dir,
        clone_user_data_dir=profile.clone_user_data_dir,
        human_input_callbacks=callbacks,
        state_guardrail=_guardrail_for(start_url),
        headless=profile.headless,
        nova_act_api_key=nova_act_api_key(),
    )

    if not bootstrap.ok or bootstrap.nova is None or bootstrap.close is None:
        return fail_agent(
            run_id,
            service_template.slug,
            service_template.name,
            started,
            RuntimeError(bootstrap.error or f"{service_template.name} browser startup failed"),
        )

    context = _execution_context(employee, service_template)
    nova = bootstrap.nova

    try:
        if profile.requires_live_auth:
            log_event(
                run_id,
                "🔐",
                f"{service_template.name} needs a live admin sign-in before automation can continue",
                "warn",
                service_template.slug,
            )
            response = callbacks.ui_takeover(
                f"Sign in to {service_template.name} in the opened browser, complete any MFA or SSO steps, "
                f"navigate to {start_url}, and continue once the requested admin flow is ready."
            )
            if not ui_takeover_completed(response):
                raise RuntimeError(f"{service_template.name} sign-in was canceled")
            run_store.update_agent(
                run_id,
                service_template.slug,
                status="running",
                progress=18,
                current_step="Authentication complete",
            )
        else:
            run_store.update_agent(run_id, service_template.slug, current_step="Browser ready")

        if connection is not None and connection.instruction_prompt:
            run_store.update_agent(
                run_id,
                service_template.slug,
                status="running",
                progress=55,
                current_step="Following saved instructions",
            )
            log_event(
                run_id,
                "•",
                f"Run saved instructions: {connection.name}",
                agent=service_template.slug,
            )
            _execute_connected_service_prompt(
                nova,
                employee,
                service_template,
                connection,
                context,
                start_url,
            )
            run_store.update_agent(run_id, service_template.slug, completed_step="Saved instructions")
            return complete_agent(run_id, service_template.slug, service_template.name, started)

        for stage in sorted(service_template.stages, key=lambda item: item.order):
            stage_message = _stage_audit_message(stage, service_template, start_url)
            run_store.update_agent(
                run_id,
                service_template.slug,
                status="running",
                progress=_stage_progress(stage, service_template.stages),
                current_step=_stage_current_step(stage, service_template, start_url),
            )
            log_event(run_id, "•", stage_message, agent=service_template.slug)

            if stage.type == "approval" or stage.requires_approval:
                run_store.create_blocker(
                    run_id,
                    agent_name=service_template.name,
                    blocker_type="approval",
                    description=_approval_blocker_description(stage, service_template),
                    step=stage.order,
                    step_label=stage.title,
                )
                return {"success": False, "tool": service_template.slug, "error": "Approval required"}

            _execute_stage(nova, employee, service_template, stage, context, start_url)
            run_store.update_agent(run_id, service_template.slug, completed_step=stage.title)

        return complete_agent(run_id, service_template.slug, service_template.name, started)
    except Exception as exc:
        return fail_agent(run_id, service_template.slug, service_template.name, started, _mapped_stage_error(exc))
    finally:
        bootstrap.close()


def _runtime_profile_for(
    employee: EmployeeCreate,
    service_template: ServiceTemplate,
    *,
    connection: StoredServiceConnection | None = None,
):
    connection = connection or _selected_ready_connection(employee, service_template)
    if connection is None or connection.browser_profile_id is None:
        return browser_profile_for(service_template.slug)

    connection_manager = build_connection_manager()
    browser_profile = connection_manager.get_browser_profile(connection.browser_profile_id)
    if browser_profile is None or not browser_profile.profile_path:
        return browser_profile_for(service_template.slug)

    return type(browser_profile_for(service_template.slug))(
        user_data_dir=browser_profile.profile_path,
        clone_user_data_dir=True,
        headless=settings.NOVA_ACT_HEADLESS,
        requires_live_auth=False,
    )


def _selected_ready_connection(employee: EmployeeCreate, service_template: ServiceTemplate) -> StoredServiceConnection | None:
    if not employee.connected_service_ids:
        return None

    connection_manager = build_connection_manager()
    for connection_id in employee.connected_service_ids:
        connection = connection_manager.get_connection(connection_id)
        if connection is None:
            continue
        if connection.template_id == service_template.id and connection.status == "ready":
            return connection
    return None


def _execute_stage(
    nova: Any,
    employee: EmployeeCreate,
    service_template: ServiceTemplate,
    stage: TemplateStage,
    context: dict[str, str],
    start_url: str,
) -> None:
    prompt = _stage_prompt(employee, service_template, stage, context, start_url)
    if stage.type == "verify":
        result = act_with_retry(nova, prompt, schema={"type": "boolean"})
        confirmed = getattr(result, "parsed_response", result)
        if not confirmed:
            raise RuntimeError("Verification failed")
        return

    act_with_retry(nova, prompt)


def _execute_connected_service_prompt(
    nova: Any,
    employee: EmployeeCreate,
    service_template: ServiceTemplate,
    connection: StoredServiceConnection,
    context: dict[str, str],
    start_url: str,
) -> None:
    act_with_retry(
        nova,
        _connected_service_prompt(employee, service_template, connection, context, start_url),
    )


def _execution_context(employee: EmployeeCreate, service_template: ServiceTemplate) -> dict[str, str]:
    context = {
        "full_name": employee.full_name,
        "email": str(employee.email),
        "department": employee.department,
        "role": employee.role,
        "manager_name": employee.manager_name,
        "start_date": employee.start_date,
    }
    if employee.phone_number:
        context["phone_number"] = employee.phone_number

    for field in service_template.fields:
        value = _resolve_field_value(employee, field)
        if value is not None:
            context[field.key] = value

    return context


def _resolve_field_value(employee: EmployeeCreate, field: TemplateField) -> str | None:
    if field.source_type == "employee":
        source_key = field.source_key or field.key
        value = getattr(employee, source_key, None)
        return None if value is None else str(value)
    if field.source_type == "constant":
        return field.default_value or field.source_key
    return field.default_value or field.source_key


def _stage_prompt(
    employee: EmployeeCreate,
    service_template: ServiceTemplate,
    stage: TemplateStage,
    context: dict[str, str],
    start_url: str,
) -> str:
    lines = [
        f"Service: {service_template.name}",
        f"Service slug: {service_template.slug}",
        f"Start URL: {start_url}",
        f"Employee: {employee.full_name} <{employee.email}>",
        f"Department: {employee.department}",
        f"Manager: {employee.manager_name}",
        f"Stage: {stage.title}",
        f"Stage type: {stage.type}",
    ]

    if stage.target:
        lines.append(f"Target: {stage.target}")
    if stage.instructions:
        lines.append(f"Instructions: {stage.instructions}")

    if stage.type == "open_page":
        lines.append(f"Open or navigate to the page or area '{stage.target or start_url}'.")
        lines.append("Do not treat URLs as click targets.")

    elif stage.type == "fill_fields":
        source_key, destination_key = _primary_mapping(stage)
        value = context.get(source_key, source_key)
        lines.append(
            f"Enter the value '{value}' into the destination field '{destination_key}'."
        )
        if stage.target:
            lines.append(f"Use '{stage.target}' as the form or section hint.")

    elif stage.type == "click_action":
        lines.append(f"Find and trigger the visible UI action '{stage.target}'.")
        lines.append("The target should be a button, link, menu item, or selector hint, not a URL.")

    elif stage.type == "verify":
        lines.append(f"Return true only if this verification passes: {stage.verification_rule}.")
        if stage.target:
            lines.append(f"Use '{stage.target}' as the evidence location.")

    lines.append(f"Stay within the intended service domain for {start_url}.")
    return "\n".join(lines)


def _connected_service_prompt(
    employee: EmployeeCreate,
    service_template: ServiceTemplate,
    connection: StoredServiceConnection,
    context: dict[str, str],
    start_url: str,
) -> str:
    lines = [
        f"Connected service: {connection.name}",
        f"Service: {service_template.name}",
        f"Start URL: {start_url}",
        "Use the authenticated admin session that is already available in the browser.",
        f"Employee full name: {employee.full_name}",
        f"Employee email: {employee.email}",
        f"Department: {employee.department}",
        f"Manager: {employee.manager_name}",
    ]

    if employee.phone_number:
        lines.append(f"Phone number: {employee.phone_number}")

    if context:
        lines.append("Resolved context values:")
        lines.extend(f"- {key}: {value}" for key, value in sorted(context.items()))

    lines.append("Saved instructions:")
    lines.append(connection.instruction_prompt)
    lines.append(f"Stay within the intended service domain for {start_url}.")
    lines.append("Confirm success only after the requested onboarding work is complete.")
    return "\n".join(lines)


def _stage_progress(stage: TemplateStage, stages: list[TemplateStage]) -> int:
    total = max(len(stages), 1)
    return min(int((stage.order / total) * 100), 95)


def _stage_audit_message(stage: TemplateStage, service_template: ServiceTemplate, start_url: str) -> str:
    if stage.type == "open_page":
        return f"Open page: {stage.target or start_url}"

    if stage.type == "fill_fields":
        source, destination = _primary_mapping(stage)
        message = f"Fill fields: {source} → {destination}"
        if stage.target:
            return f"{message} in {stage.target}"
        return message

    if stage.type == "click_action":
        return f"Click action: {stage.target}"

    if stage.type == "approval":
        return f"Approval requested: {stage.target or service_template.name}"

    if stage.type == "verify":
        message = f"Verify: {stage.verification_rule}"
        if stage.target:
            return f"{message} on {stage.target}"
        return message

    return f"{service_template.name}: {stage.title}"


def _stage_current_step(stage: TemplateStage, service_template: ServiceTemplate, start_url: str) -> str:
    if stage.type == "approval":
        return f"Waiting for approval: {stage.target or service_template.name}"
    return _stage_audit_message(stage, service_template, start_url)


def _approval_blocker_description(stage: TemplateStage, service_template: ServiceTemplate) -> str:
    if stage.instructions:
        return stage.instructions
    if stage.target:
        return f"Approval required for {stage.target}"
    return f"Approval required for {service_template.name}"


def _primary_mapping(stage: TemplateStage) -> tuple[str, str]:
    if stage.field_mappings:
        return next(iter(stage.field_mappings.items()))
    return ("", "")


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


def _resolved_start_url(service_template: ServiceTemplate) -> str:
    if service_template.slug == "github" and "YOUR_ORG" in service_template.start_url and settings.GITHUB_ORG != "YOUR_ORG":
        return service_template.start_url.replace("YOUR_ORG", settings.GITHUB_ORG)
    return service_template.start_url


def _mapped_stage_error(exc: Exception) -> Exception:
    message = str(exc)
    if "Page.screenshot" in message and "fonts to load" in message:
        return RuntimeError("Nova Act page capture timed out while waiting for fonts to load")
    return exc
