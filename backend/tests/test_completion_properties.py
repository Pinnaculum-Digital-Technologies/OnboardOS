from __future__ import annotations

import anyio
import httpx
from hypothesis import given, settings
from hypothesis import strategies as st
from unittest import mock

from app.core.state import RunStore, run_store
from app.main import app
from app.models.employee import EmployeeCreate
from app.models.run import CompletionSummary, WelcomeHandoff, utc_now
from app.services.completion import finalize_run_completion


TOOLS = ["gsuite", "slack", "github"]
FINAL_AGENT_STATUSES = st.lists(st.sampled_from(["complete", "failed"]), min_size=1, max_size=len(TOOLS))
NON_TERMINAL_RUN_STATUSES = st.sampled_from(["pending", "running", "blocked"])
TOOL_COUNTS = st.integers(min_value=1, max_value=len(TOOLS))


def _employee() -> EmployeeCreate:
    return EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        phone_number="+1 555 0100",
        tools_requested=["github"],
    )


def _terminal_status(agent_statuses: list[str]) -> str:
    successful_tools = sum(status == "complete" for status in agent_statuses)
    if successful_tools == len(agent_statuses):
        return "complete"
    if successful_tools == 0:
        return "failed"
    return "complete_with_errors"


def _seed_terminal_run(store: RunStore, agent_statuses: list[str]) -> str:
    tools = TOOLS[: len(agent_statuses)]
    run = store.create(_employee(), tools)

    for tool, status in zip(tools, agent_statuses, strict=True):
        store.update_agent(run.id, tool, status=status, progress=100 if status == "complete" else 0)

    terminal_status = _terminal_status(agent_statuses)
    successful_tools = sum(status == "complete" for status in agent_statuses)
    failed_tools = len(agent_statuses) - successful_tools
    duration_seconds = float(len(agent_statuses) * 5)

    store.set_status(run.id, terminal_status, duration_seconds=duration_seconds)
    store.set_completion_artifacts(
        run.id,
        completion_summary=CompletionSummary(
            terminal_status=terminal_status,  # type: ignore[arg-type]
            finished_at=utc_now(),
            total_tools=len(agent_statuses),
            successful_tools=successful_tools,
            failed_tools=failed_tools,
            duration_seconds=duration_seconds,
        ),
        welcome_handoff=WelcomeHandoff(
            status="mocked" if terminal_status == "complete" else "skipped",
            reason=None if terminal_status == "complete" else "run_not_fully_complete",
            message_preview="Hi Ada, welcome to the team.",
        ),
    )
    return run.id


def _reset_global_run_store() -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    run_store.set_notifier(None)


async def _fetch_run_projection(run_id: str) -> tuple[httpx.Response, httpx.Response]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return (
            await client.get("/api/runs"),
            await client.get(f"/api/runs/{run_id}"),
        )


@given(FINAL_AGENT_STATUSES)
@settings(max_examples=100, deadline=None)
def test_property_terminal_summary_consistency(agent_statuses: list[str]) -> None:
    store = RunStore()
    run_id = _seed_terminal_run(store, agent_statuses)

    stored = store.get(run_id)
    assert stored is not None
    assert stored.completion_summary is not None

    successful_tools = sum(status == "complete" for status in agent_statuses)
    failed_tools = len(agent_statuses) - successful_tools

    assert stored.completion_summary.terminal_status == _terminal_status(agent_statuses)
    assert stored.completion_summary.total_tools == len(agent_statuses)
    assert stored.completion_summary.successful_tools == successful_tools
    assert stored.completion_summary.failed_tools == failed_tools


@given(NON_TERMINAL_RUN_STATUSES, TOOL_COUNTS)
@settings(max_examples=100, deadline=None)
def test_property_non_terminal_runs_do_not_expose_completion_summary(
    run_status: str,
    tool_count: int,
) -> None:
    store = RunStore()
    run = store.create(_employee(), TOOLS[:tool_count])
    store.set_status(run.id, run_status)  # type: ignore[arg-type]

    stored = store.get(run.id)
    assert stored is not None
    assert stored.completion_summary is None


@given(FINAL_AGENT_STATUSES)
@settings(max_examples=75, deadline=None)
def test_property_api_projection_parity_for_completion_artifacts(agent_statuses: list[str]) -> None:
    _reset_global_run_store()
    run_id = _seed_terminal_run(run_store, agent_statuses)

    list_response, detail_response = anyio.run(_fetch_run_projection, run_id)

    assert list_response.status_code == 200
    assert detail_response.status_code == 200

    list_run = next(item for item in list_response.json() if item["id"] == run_id)
    detail_run = detail_response.json()

    assert list_run["completion_summary"] == detail_run["completion_summary"]
    assert list_run["welcome_handoff"] == detail_run["welcome_handoff"]

    _reset_global_run_store()

TERMINAL_STATUSES = st.sampled_from(["complete", "failed", "complete_with_errors"])
PHONE_NUMBERS = st.sampled_from([None, "+1 555 0100"])
ENV_PROD = st.booleans()

@given(TERMINAL_STATUSES, PHONE_NUMBERS, ENV_PROD)
@settings(max_examples=100, deadline=None)
def test_property_welcome_handoff_determinism(terminal_status: str, phone: str | None, is_prod: bool) -> None:
    store = run_store
    _reset_global_run_store()
    emp = _employee()
    emp.phone_number = phone
    run = store.create(emp, ["github"])
    store.set_status(run.id, terminal_status)  # type: ignore[arg-type]

    current_run = store.get(run.id)
    from app.core.config import settings
    with mock.patch.object(settings, "APP_ENV", "production" if is_prod else "development"):
        _, handoff = finalize_run_completion(current_run)

    assert bool(handoff.message_preview) is True

    if terminal_status in ("failed", "complete_with_errors"):
        assert handoff.status == "skipped"
        assert handoff.reason == "run_not_fully_complete"
    elif not phone:
        assert handoff.status == "skipped"
        assert handoff.reason == "missing_phone_number"
    elif is_prod:
        assert handoff.status == "queued"
        assert handoff.reason is None
    else:
        assert handoff.status == "mocked"
        assert handoff.reason is None

    _reset_global_run_store()


@given(TERMINAL_STATUSES, PHONE_NUMBERS, ENV_PROD)
@settings(max_examples=75, deadline=None)
def test_property_handoff_audit_traceability(terminal_status: str, phone: str | None, is_prod: bool) -> None:
    store = run_store
    _reset_global_run_store()

    emp = _employee()
    emp.phone_number = phone
    run = store.create(emp, ["github"])
    store.set_status(run.id, terminal_status)  # type: ignore[arg-type]

    current_run = store.get(run.id)
    from app.core.config import settings
    with mock.patch.object(settings, "APP_ENV", "production" if is_prod else "development"):
        _, handoff = finalize_run_completion(current_run)

    updated_run = store.get(run.id)
    handoff_logs = [log for log in updated_run.audit_log if "Welcome handoff" in log.message]
    
    # We should have exactly 1 handoff audit log created
    assert len(handoff_logs) == 1
    log = handoff_logs[0]

    assert handoff.status in log.message
    if handoff.reason:
        assert handoff.reason in log.message

    if handoff.status in ("mocked", "queued"):
        assert log.level == "success"
        assert log.icon == "phone"
    elif handoff.status == "skipped":
        assert log.level == "info"
        assert log.icon == "phone-off"
    elif handoff.status == "failed":
        assert log.level == "error"
        assert log.icon == "phone-error"
        
    _reset_global_run_store()
