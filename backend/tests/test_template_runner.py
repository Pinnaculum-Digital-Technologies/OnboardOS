from types import SimpleNamespace

import pytest

from app.agents import template_runner
from app.agents.template_runner import run_template_service
from app.core.config import settings
from app.core.state import run_store
from app.db.sqlite import SQLiteDatabase
from app.models.employee import EmployeeCreate
from app.models.service_connection import BrowserProfile as StoredBrowserProfile, ServiceConnection
from app.models.template import ServiceTemplate, TemplateField, TemplateStage
from app.repositories.service_connection_repository import ServiceConnectionRepository
from app.repositories.template_repository import TemplateRepository
from app.services.template_library import builtin_templates


def employee_fixture() -> EmployeeCreate:
    return EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        phone_number="+15550100",
    )


def slack_template() -> ServiceTemplate:
    return ServiceTemplate(
        id="builtin-slack",
        name="Slack Workspace Onboarding",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        stages=[
            TemplateStage(order=1, type="open_page", title="Open Slack admin"),
            TemplateStage(order=2, type="fill_fields", title="Enter invitee email"),
            TemplateStage(order=3, type="verify", title="Verify invitation"),
        ],
    )


def approval_template() -> ServiceTemplate:
    return ServiceTemplate(
        id="custom-approval",
        name="Approval Service",
        slug="slack",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        stages=[TemplateStage(order=1, type="approval", title="Approve access")],
    )


def reset_run_store() -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()


def install_fake_nova(
    monkeypatch: pytest.MonkeyPatch,
    *,
    verify_response: bool = True,
    requires_live_auth: bool = False,
    captured_prompts: list[tuple[str, dict | None]] | None = None,
    expected_start_url: str | None = None,
) -> None:
    class FakeCallbacks:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def ui_takeover(self, _prompt: str):
            return True

    class FakeNova:
        page = SimpleNamespace(keyboard=SimpleNamespace(type=lambda *_args, **_kwargs: None))

    def fake_bootstrap(*_args, **kwargs):
        if expected_start_url is not None:
            assert kwargs["starting_page"] == expected_start_url
        return SimpleNamespace(ok=True, nova=FakeNova(), close=lambda: None)

    def fake_act(_nova, prompt: str, *, schema=None, max_retries=2):
        if captured_prompts is not None:
            captured_prompts.append((prompt, schema))
        if schema is not None:
            return SimpleNamespace(parsed_response=verify_response)
        return "ok"

    monkeypatch.setattr(template_runner, "NOVA_ACT_AVAILABLE", True, raising=False)
    monkeypatch.setattr(template_runner, "has_nova_act_credentials", lambda: True, raising=False)
    monkeypatch.setattr(
        template_runner,
        "browser_profile_for",
        lambda _tool: SimpleNamespace(
            user_data_dir=None,
            clone_user_data_dir=False,
            headless=True,
            requires_live_auth=requires_live_auth,
        ),
        raising=False,
    )
    monkeypatch.setattr(template_runner, "bootstrap_nova_session", fake_bootstrap, raising=False)
    monkeypatch.setattr(template_runner, "act_with_retry", fake_act, raising=False)
    monkeypatch.setattr(template_runner, "OnboardOSCallbacks", FakeCallbacks, raising=False)
    monkeypatch.setattr(template_runner, "nova_act_api_key", lambda: "test-key", raising=False)
    monkeypatch.setattr(template_runner, "ui_takeover_completed", lambda response: bool(response), raising=False)


def test_template_runner_advances_stage_progress(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = slack_template()
    run = run_store.create(employee, [template.slug], service_templates=[template])
    install_fake_nova(monkeypatch, expected_start_url=template.start_url)

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is True
    assert updated is not None
    assert updated.agents[0].status == "complete"
    assert any(entry.message == "Open page: https://slack.com/admin" for entry in updated.audit_log)
    assert updated.agents[0].completed_steps == ["Open Slack admin", "Enter invitee email", "Verify invitation"]


def test_approval_stage_creates_blocker(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = approval_template()
    run = run_store.create(employee, [template.slug], service_templates=[template])
    install_fake_nova(monkeypatch, expected_start_url=template.start_url)

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is False
    assert updated is not None
    assert updated.blockers
    assert updated.blockers[0].step_label == "Approve access"


def test_open_page_uses_target_and_falls_back_to_start_url(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-open-page",
        name="Admin Console",
        slug="slack",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        stages=[
            TemplateStage(order=1, type="open_page", title="Open admin page", target="Workspace admin"),
            TemplateStage(order=2, type="open_page", title="Open fallback page"),
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])
    install_fake_nova(monkeypatch, expected_start_url=template.start_url)

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is True
    assert updated is not None
    assert any(entry.message == "Open page: Workspace admin" for entry in updated.audit_log)
    assert any(entry.message == "Open page: https://example.com/admin" for entry in updated.audit_log)
    assert updated.agents[0].current_step == "Provisioned"


def test_fill_fields_click_action_and_verify_use_semantic_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-semantic-runner",
        name="GitHub Access",
        slug="github",
        start_url="https://github.com/orgs/acme/people",
        is_builtin=False,
        is_editable=True,
        stages=[
            TemplateStage(
                order=1,
                type="fill_fields",
                title="Enter invitee email",
                target="Invite form",
                field_mappings={"employee_email": "invitee_email"},
            ),
            TemplateStage(order=2, type="click_action", title="Submit invite", target="Invite member button"),
            TemplateStage(order=3, type="verify", title="Verify invite", target="Members table", verification_rule="Invitation appears"),
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])
    install_fake_nova(monkeypatch, expected_start_url=template.start_url)

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is True
    assert updated is not None
    assert any(entry.message == "Fill fields: employee_email → invitee_email in Invite form" for entry in updated.audit_log)
    assert any(entry.message == "Click action: Invite member button" for entry in updated.audit_log)
    assert any(entry.message == "Verify: Invitation appears on Members table" for entry in updated.audit_log)
    assert updated.agents[0].completed_steps == ["Enter invitee email", "Submit invite", "Verify invite"]


def test_approval_blocker_description_prefers_instructions_then_target_then_service_name(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()

    template_with_instructions = ServiceTemplate(
        id="approval-instructions",
        name="Approval Service",
        slug="slack",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        stages=[TemplateStage(order=1, type="approval", title="Approve access", target="Workspace invite", instructions="Manager sign-off required")],
    )
    run_with_instructions = run_store.create(employee, [template_with_instructions.slug], service_templates=[template_with_instructions])
    install_fake_nova(monkeypatch, expected_start_url=template_with_instructions.start_url)
    result_with_instructions = run_template_service(run_with_instructions.id, employee, template_with_instructions)
    updated_with_instructions = run_store.get(run_with_instructions.id)

    assert result_with_instructions["success"] is False
    assert updated_with_instructions is not None
    assert updated_with_instructions.blockers[0].description == "Manager sign-off required"

    reset_run_store()
    template_with_target = ServiceTemplate(
        id="approval-target",
        name="Approval Service",
        slug="slack",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        stages=[TemplateStage(order=1, type="approval", title="Approve access", target="Workspace invite")],
    )
    run_with_target = run_store.create(employee, [template_with_target.slug], service_templates=[template_with_target])
    install_fake_nova(monkeypatch, expected_start_url=template_with_target.start_url)
    result_with_target = run_template_service(run_with_target.id, employee, template_with_target)
    updated_with_target = run_store.get(run_with_target.id)

    assert result_with_target["success"] is False
    assert updated_with_target is not None
    assert updated_with_target.blockers[0].description == "Approval required for Workspace invite"

    reset_run_store()
    template_without_target = approval_template()
    run_without_target = run_store.create(employee, [template_without_target.slug], service_templates=[template_without_target])
    install_fake_nova(monkeypatch, expected_start_url=template_without_target.start_url)
    result_without_target = run_template_service(run_without_target.id, employee, template_without_target)
    updated_without_target = run_store.get(run_without_target.id)

    assert result_without_target["success"] is False
    assert updated_without_target is not None
    assert updated_without_target.blockers[0].description == "Approval required for Approval Service"


def test_template_runner_prefers_connected_service_instruction_prompt(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture().model_copy(update={"connected_service_ids": ["connection-1"]})
    template = ServiceTemplate(
        id="builtin-slack",
        name="Slack",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        stages=[TemplateStage(order=1, type="open_page", title="Open Slack admin")],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])
    install_fake_nova(monkeypatch, expected_start_url=template.start_url)

    monkeypatch.setattr(
        template_runner,
        "build_connection_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_connection": lambda self, connection_id: ServiceConnection(
                    id="connection-1",
                    template_id="builtin-slack",
                    name="Slack Admin",
                    base_url="https://slack.com/admin",
                    status="ready",
                    browser_profile_id=None,
                    instruction_prompt="Invite the employee to Slack and verify they appear in the workspace directory.",
                )
            },
        )(),
        raising=False,
    )

    prompts: list[str] = []
    monkeypatch.setattr(
        template_runner,
        "act_with_retry",
        lambda nova, prompt, schema=None: prompts.append(prompt) or True,
        raising=False,
    )

    result = run_template_service(run.id, employee, template)

    assert result["success"] is True
    assert prompts
    assert "Invite the employee to Slack and verify they appear in the workspace directory." in prompts[0]


def test_template_runner_executes_stages_with_nova_prompts_and_resolved_field_values(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-nova-runner",
        name="WorkOS",
        slug="work-os",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        fields=[
            TemplateField(key="employee_email", label="Employee email", source_type="employee", source_key="email"),
        ],
        stages=[
            TemplateStage(order=1, type="open_page", title="Open admin area", target="Members page"),
            TemplateStage(
                order=2,
                type="fill_fields",
                title="Enter employee email",
                target="Invite form",
                field_mappings={"employee_email": "invitee_email"},
                instructions="Fill the invite form with the employee email",
            ),
            TemplateStage(order=3, type="click_action", title="Send invite", target="Invite member button"),
            TemplateStage(
                order=4,
                type="verify",
                title="Confirm invite",
                target="Invite results panel",
                verification_rule="Invitation appears in the pending invites list",
            ),
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    captured_prompts: list[tuple[str, dict | None]] = []

    install_fake_nova(
        monkeypatch,
        captured_prompts=captured_prompts,
        expected_start_url=template.start_url,
    )

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is True
    assert updated is not None
    assert updated.agents[0].status == "complete"
    assert len(captured_prompts) == 4
    assert any("WorkOS" in prompt and "Members page" in prompt for prompt, _schema in captured_prompts)
    assert any("ada@example.com" in prompt and "invitee_email" in prompt for prompt, _schema in captured_prompts)
    assert any(schema == {"type": "boolean"} for _prompt, schema in captured_prompts)


def test_template_runner_fails_when_verify_stage_is_not_confirmed(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-verify-fail",
        name="WorkOS",
        slug="work-os",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
        stages=[
            TemplateStage(
                order=1,
                type="verify",
                title="Confirm invite",
                target="Invite results panel",
                verification_rule="Invitation appears in the pending invites list",
            )
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    install_fake_nova(
        monkeypatch,
        verify_response=False,
        expected_start_url=template.start_url,
    )

    result = run_template_service(run.id, employee, template)

    updated = run_store.get(run.id)
    assert result["success"] is False
    assert updated is not None
    assert updated.agents[0].status == "failed"
    assert updated.agents[0].error == "Verification failed"


def test_template_runner_resolves_github_org_placeholder_in_start_url(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="builtin-github",
        name="GitHub",
        slug="github",
        start_url="https://github.com/orgs/YOUR_ORG/people",
        is_builtin=True,
        is_editable=False,
        stages=[TemplateStage(order=1, type="open_page", title="Open GitHub people")],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    install_fake_nova(
        monkeypatch,
        expected_start_url="https://github.com/orgs/acme-inc/people",
    )
    monkeypatch.setattr(settings, "GITHUB_ORG", "acme-inc")

    result = run_template_service(run.id, employee, template)

    assert result["success"] is True


def test_open_page_prompt_instructs_navigation_not_click(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-open-page-prompt",
        name="WorkOS",
        slug="work-os",
        start_url="https://workos.com/",
        is_builtin=False,
        is_editable=True,
        stages=[
            TemplateStage(
                order=1,
                type="open_page",
                title="Open sign-in page",
                target="Sign in page",
                instructions="Navigate to the sign-in page for WorkOS.",
            )
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    captured_prompts: list[tuple[str, dict | None]] = []
    install_fake_nova(
        monkeypatch,
        captured_prompts=captured_prompts,
        expected_start_url=template.start_url,
    )

    result = run_template_service(run.id, employee, template)

    assert result["success"] is True
    prompt = captured_prompts[0][0]
    assert "Open or navigate to the page or area 'Sign in page'." in prompt
    assert "Do not treat URLs as click targets." in prompt


def test_template_runner_maps_screenshot_timeout_to_clear_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_run_store()
    employee = employee_fixture()
    template = ServiceTemplate(
        id="custom-timeout-failure",
        name="WorkOS",
        slug="work-os",
        start_url="https://workos.com/",
        is_builtin=False,
        is_editable=True,
        stages=[
            TemplateStage(order=1, type="open_page", title="Open sign-in page", target="Sign in page"),
        ],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    class ScreenshotTimeoutError(Exception):
        pass

    install_fake_nova(monkeypatch, expected_start_url=template.start_url)
    monkeypatch.setattr(
        template_runner,
        "act_with_retry",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            ScreenshotTimeoutError("TimeoutError: Page.screenshot: Timeout 30000ms exceeded. waiting for fonts to load")
        ),
        raising=False,
    )

    result = run_template_service(run.id, employee, template)
    updated = run_store.get(run.id)

    assert result["success"] is False
    assert updated is not None
    assert updated.agents[0].status == "failed"
    assert updated.agents[0].error == "Nova Act page capture timed out while waiting for fonts to load"


def test_template_runner_uses_ready_service_connection_profile(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    reset_run_store()
    employee = employee_fixture().model_copy(update={"connected_service_ids": ["connection-1"]})
    template = ServiceTemplate(
        id="custom-workos",
        name="WorkOS",
        slug="work-os",
        start_url="https://workos.com/",
        is_builtin=False,
        is_editable=True,
        stages=[TemplateStage(order=1, type="open_page", title="Open admin page")],
    )
    run = run_store.create(employee, [template.slug], service_templates=[template])

    database = SQLiteDatabase(tmp_path / "service_templates.db")
    TemplateRepository(database).replace_templates(builtin_templates() + [template])
    connection_repo = ServiceConnectionRepository(database)
    profile = connection_repo.save_browser_profile(
        StoredBrowserProfile(provider="filesystem", profile_path=str(tmp_path / "profiles" / "workos"), status="ready")
    )
    connection_repo.create_connection(
        ServiceConnection(
            id="connection-1",
            template_id=template.id,
            name="WorkOS Admin",
            base_url=template.start_url,
            instruction_prompt="Open WorkOS, invite the employee, and verify they can access the app.",
            status="ready",
            browser_profile_id=profile.id,
            last_verified_at=profile.updated_at,
        )
    )

    captured_user_data_dirs: list[str | None] = []

    def fake_bootstrap(*_args, **kwargs):
        captured_user_data_dirs.append(kwargs["user_data_dir"])
        return SimpleNamespace(ok=True, nova=SimpleNamespace(), close=lambda: None)

    monkeypatch.setattr(template_runner, "NOVA_ACT_AVAILABLE", True, raising=False)
    monkeypatch.setattr(template_runner, "has_nova_act_credentials", lambda: True, raising=False)
    monkeypatch.setattr(template_runner, "bootstrap_nova_session", fake_bootstrap, raising=False)
    monkeypatch.setattr(template_runner, "act_with_retry", lambda *_args, **_kwargs: "ok", raising=False)
    monkeypatch.setattr(template_runner, "OnboardOSCallbacks", lambda *_args, **_kwargs: SimpleNamespace(ui_takeover=lambda _prompt: True), raising=False)
    monkeypatch.setattr(template_runner, "nova_act_api_key", lambda: "test-key", raising=False)
    monkeypatch.setattr(template_runner, "ui_takeover_completed", lambda response: bool(response), raising=False)
    monkeypatch.setattr(settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))

    result = run_template_service(run.id, employee, template)

    assert result["success"] is True
    assert captured_user_data_dirs == [str(tmp_path / "profiles" / "workos")]
