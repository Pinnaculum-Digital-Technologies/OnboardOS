from app.agents import gsuite_agent, nova_runtime, orchestrator
from app.agents.nova_runtime import BrowserProfile
from app.agents.orchestrator import resolve_tool_list, start_onboarding_run
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.models.run import RunConnectedService
from app.models.template import ServiceTemplate, TemplateStage


def test_resolve_tool_list_uses_role_defaults_when_selection_is_empty() -> None:
    tools = resolve_tool_list("software_engineer", [])
    assert tools == ["gsuite", "slack", "github"]


def test_resolve_tool_list_deduplicates_and_filters_unknown_tools() -> None:
    tools = resolve_tool_list("software_engineer", ["github", "custom"])  # type: ignore[list-item]
    assert tools == ["github"]


def test_resolve_tool_list_uses_explicit_selection_when_provided() -> None:
    tools = resolve_tool_list("software_engineer", ["github", "gsuite", "github"])
    assert tools == ["github", "gsuite"]
class FakePageKeyboard:
    def type(self, _text: str) -> None:
        return None


class FakePage:
    def __init__(self) -> None:
        self.keyboard = FakePageKeyboard()


class FakeNovaAct:
    def __init__(self, *args, **kwargs) -> None:
        self.page = FakePage()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def test_live_agent_records_bootstrap_audit_messages(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["gsuite"],
    )

    monkeypatch.setattr(orchestrator, "should_use_real_agent", lambda _tool: True)
    monkeypatch.setattr(gsuite_agent, "should_use_real_agent", lambda _tool: True)
    monkeypatch.setattr(gsuite_agent, "NovaAct", FakeNovaAct)
    monkeypatch.setattr(gsuite_agent, "GuardrailDecision", object())
    monkeypatch.setattr(nova_runtime, "NovaAct", FakeNovaAct)
    monkeypatch.setattr(
        gsuite_agent,
        "browser_profile_for",
        lambda _tool: BrowserProfile(
            user_data_dir=None,
            clone_user_data_dir=False,
            headless=True,
            requires_live_auth=False,
        ),
    )
    monkeypatch.setattr(gsuite_agent, "act_with_retry", lambda _nova, _prompt, schema=None: True if schema else None)

    run = run_store.create(employee, ["gsuite"])
    start_onboarding_run(run.id, employee, ["gsuite"])

    completed = run_store.get(run.id)
    assert completed is not None
    assert completed.status == "complete"
    assert any("Bootstrapping browser" in entry.message for entry in completed.audit_log)


def test_template_backed_run_uses_generic_runner(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        service_template_ids=["builtin-slack"],
    )
    template = ServiceTemplate(
        id="builtin-slack",
        name="Slack Workspace Onboarding",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        stages=[TemplateStage(order=1, type="open_page", title="Open Slack admin")],
    )
    run = run_store.create(employee, ["slack"], service_templates=[template])

    called: list[str] = []
    monkeypatch.setattr(
        orchestrator,
        "run_template_service",
        lambda run_id, employee, service_template: called.append(service_template.slug) or {"success": True, "tool": service_template.slug},
    )

    start_onboarding_run(run.id, employee, ["slack"])

    completed = run_store.get(run.id)
    assert completed is not None
    assert completed.status == "complete"
    assert called == ["slack"]


def test_connected_service_backed_run_uses_connected_service_runner(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        connected_service_ids=["service-workos"],
    )
    connected_service = RunConnectedService(
        id="service-workos",
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
        browser_profile_id="profile-workos",
    )
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    called: list[str] = []
    monkeypatch.setattr(
        orchestrator,
        "run_connected_service",
        lambda run_id, employee, connected_service: called.append(connected_service.id) or {"success": True, "tool": connected_service.id},
    )

    start_onboarding_run(run.id, employee, [connected_service.id])

    completed = run_store.get(run.id)
    assert completed is not None
    assert completed.status == "complete"
    assert called == ["service-workos"]
