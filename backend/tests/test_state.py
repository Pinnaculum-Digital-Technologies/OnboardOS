from app.core.state import RunStore
from app.models.employee import EmployeeCreate
from app.models.run import CompletionSummary, WelcomeHandoff, utc_now
from app.models.template import ServiceTemplate
import pytest


def test_create_run_and_resolve_blocker() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["github"],
    )

    run = store.create(employee, ["gsuite", "slack"])
    blocker = store.create_blocker(
        run.id,
        agent_name="Slack",
        blocker_type="approval",
        description="Approve the invite",
        step=1,
        step_label="Awaiting approval",
    )
    event = store.resolve_blocker(run.id, blocker.id, "proceed")

    assert event is not None
    resolved = store.get_blocker(run.id, blocker.id)
    assert resolved is not None
    assert resolved.resolved is True
    assert resolved.resolution == "proceed"
def test_set_completion_artifacts_reuses_run_status_notification_and_preserves_copy_safety() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["github"],
    )
    events: list[tuple[str, str, dict | None]] = []
    store.set_notifier(lambda run_id, event, payload: events.append((run_id, event, payload)))

    run = store.create(employee, ["gsuite", "slack"])
    store.set_status(run.id, "complete", duration_seconds=12.5)
    store.set_completion_artifacts(
        run.id,
        completion_summary=CompletionSummary(
            terminal_status="complete",
            finished_at=utc_now(),
            total_tools=2,
            successful_tools=2,
            failed_tools=0,
            duration_seconds=12.5,
        ),
        welcome_handoff=WelcomeHandoff(
            status="mocked",
            reason=None,
            message_preview="Hi Ada, welcome to the team.",
        ),
    )

    stored = store.get(run.id)
    assert stored is not None
    assert stored.completion_summary is not None
    assert stored.welcome_handoff is not None

    stored.completion_summary.total_tools = 99
    stored.welcome_handoff.message_preview = "changed"

    reread = store.get(run.id)
    assert reread is not None
    assert reread.completion_summary is not None
    assert reread.welcome_handoff is not None
    assert reread.completion_summary.total_tools == 2
    assert reread.welcome_handoff.message_preview == "Hi Ada, welcome to the team."
    assert events[-1] == (run.id, "run_status", {"status": "complete"})


def test_update_agent_refreshes_updated_at() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["github"],
    )

    run = store.create(employee, ["gsuite"])
    before = store.get(run.id)
    assert before is not None

    store.update_agent(run.id, "gsuite", progress=15, current_step="Bootstrapping browser")

    after = store.get(run.id)
    assert after is not None
    assert after.agents[0].updated_at >= before.agents[0].updated_at


def test_archive_run_hides_run_from_list_but_keeps_detail_access() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["gsuite"],
    )

    run = store.create(employee, ["gsuite"])
    store.set_status(run.id, "failed")

    archived = store.archive(run.id)

    assert archived.archived_at is not None
    assert all(item.id != run.id for item in store.list_all())
    detail = store.get(run.id)
    assert detail is not None
    assert detail.archived_at is not None


def test_restart_run_clones_employee_and_tools_for_terminal_run() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["github"],
    )

    run = store.create(employee, ["gsuite", "slack"])
    store.set_status(run.id, "failed")

    restarted = store.restart(run.id)

    assert restarted.id != run.id
    assert restarted.employee == run.employee
    assert [agent.tool for agent in restarted.agents] == ["gsuite", "slack"]
    assert restarted.restart_of_run_id == run.id


def test_create_run_preserves_service_template_snapshots() -> None:
    store = RunStore()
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
    )

    run = store.create(employee, ["slack"], service_templates=[template])
    stored = store.get(run.id)

    assert stored is not None
    assert stored.service_templates[0].slug == "slack"
    assert stored.agents[0].name == "Slack Workspace Onboarding"


def test_restart_run_rejects_non_terminal_status() -> None:
    store = RunStore()
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        tools_requested=["gsuite"],
    )

    run = store.create(employee, ["gsuite"])

    with pytest.raises(ValueError, match="Only terminal runs can be restarted"):
        store.restart(run.id)
