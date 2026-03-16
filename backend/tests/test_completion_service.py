import pytest
from unittest import mock

from app.models.employee import EmployeeCreate
from app.services.completion import finalize_run_completion
from app.core.state import run_store

@pytest.fixture
def run_with_tools():
    store = run_store
    store._runs.clear()
    store._hitl_events.clear()
    employee = EmployeeCreate(
        full_name="Alice User",
        email="alice@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Bob Boss",
        phone_number="+15551234",
        tools_requested=["gsuite", "slack", "github"]
    )
    run = store.create(employee, ["gsuite", "slack", "github"])
    return store.get(run.id)

def test_successful_run_handoff_mocked(run_with_tools):
    run_store.set_status(run_with_tools.id, "complete")
    run_store.update_agent(run_with_tools.id, "gsuite", status="complete")
    run_store.update_agent(run_with_tools.id, "slack", status="complete")
    run_store.update_agent(run_with_tools.id, "github", status="complete")
    
    run = run_store.get(run_with_tools.id)
    from app.core.config import settings
    with mock.patch.object(settings, "APP_ENV", "development"):
        summary, handoff = finalize_run_completion(run)
    
    assert summary.successful_tools == 3
    assert handoff.status == "mocked"
    assert handoff.reason is None
    
def test_successful_run_handoff_queued(run_with_tools):
    run_store.set_status(run_with_tools.id, "complete")
    for tool in ["gsuite", "slack", "github"]:
        run_store.update_agent(run_with_tools.id, tool, status="complete")
    
    run = run_store.get(run_with_tools.id)
    from app.core.config import settings
    with mock.patch.object(settings, "APP_ENV", "production"):
        summary, handoff = finalize_run_completion(run)
    
    assert summary.successful_tools == 3
    assert handoff.status == "queued"
    assert handoff.reason is None

def test_missing_phone_terminal_path(run_with_tools):
    run_store.set_status(run_with_tools.id, "complete")
    run = run_store.get(run_with_tools.id)
    run.employee.phone_number = None
    
    summary, handoff = finalize_run_completion(run)
    assert handoff.status == "skipped"
    assert handoff.reason == "missing_phone_number"

def test_partial_terminal_path(run_with_tools):
    run_store.set_status(run_with_tools.id, "complete_with_errors")
    run_store.update_agent(run_with_tools.id, "gsuite", status="complete")
    run_store.update_agent(run_with_tools.id, "slack", status="failed")  # One failed
    
    run = run_store.get(run_with_tools.id)
    summary, handoff = finalize_run_completion(run)
    
    assert summary.terminal_status == "complete_with_errors"
    assert handoff.status == "skipped"
    assert handoff.reason == "run_not_fully_complete"

def test_failed_terminal_path(run_with_tools):
    run_store.set_status(run_with_tools.id, "failed")
    run = run_store.get(run_with_tools.id)
    
    summary, handoff = finalize_run_completion(run)
    assert summary.terminal_status == "failed"
    assert handoff.status == "skipped"
    assert handoff.reason == "run_not_fully_complete"


def test_handoff_failure_falls_back_to_failed_status_with_message_preview(run_with_tools):
    run_store.set_status(run_with_tools.id, "complete")
    for tool in ["gsuite", "slack", "github"]:
        run_store.update_agent(run_with_tools.id, tool, status="complete")

    run = run_store.get(run_with_tools.id)
    with mock.patch("app.services.completion.send_welcome_voice_handoff", side_effect=RuntimeError("boom")):
        summary, handoff = finalize_run_completion(run)

    assert summary.terminal_status == "complete"
    assert handoff.status == "failed"
    assert handoff.reason is None
    assert handoff.message_preview.startswith("Hi Alice")
