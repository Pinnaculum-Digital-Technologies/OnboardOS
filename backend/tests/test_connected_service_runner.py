from __future__ import annotations

import time
from types import SimpleNamespace

from app.agents import connected_service_runner
from app.agents.connected_service_runner import run_connected_service
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.models.run import RunConnectedService
from app.models.service_connection import BrowserProfile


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


def connected_service_fixture() -> RunConnectedService:
    return RunConnectedService(
        id="service-workos",
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee, assign the right access, and verify they appear in the admin directory.",
        browser_profile_id="profile-workos",
    )


def test_connected_service_runner_builds_prompt_from_service_and_employee(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = employee_fixture()
    connected_service = connected_service_fixture()
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    captured_prompts: list[str] = []

    class Result:
        ok = True
        nova = object()
        error = None
        close = staticmethod(lambda: None)

    monkeypatch.setattr("app.agents.connected_service_runner.NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr("app.agents.connected_service_runner.has_nova_act_credentials", lambda: True)
    monkeypatch.setattr("app.agents.connected_service_runner.bootstrap_nova_session", lambda *args, **kwargs: Result())
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_browser_profile": lambda self, profile_id: BrowserProfile(
                    id=profile_id,
                    provider="filesystem",
                    profile_path="/tmp/workos-profile",
                    status="ready",
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_persistent_service_browser_manager",
        lambda: type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.act_with_retry",
        lambda _nova, prompt, **_: captured_prompts.append(prompt),
    )

    result = run_connected_service(run.id, employee, connected_service)

    assert result["success"] is True
    prompt = captured_prompts[0]
    assert "Use the authenticated admin session already available in the browser." in prompt
    assert "Ada Lovelace" in prompt
    assert "Invite the employee, assign the right access" in prompt


def test_connected_service_runner_uses_saved_profile(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = employee_fixture()
    connected_service = connected_service_fixture()
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    bootstrap_calls: list[dict] = []

    class Result:
        ok = True
        nova = object()
        error = None
        close = staticmethod(lambda: None)

    monkeypatch.setattr("app.agents.connected_service_runner.NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr("app.agents.connected_service_runner.has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_browser_profile": lambda self, profile_id: BrowserProfile(
                    id=profile_id,
                    provider="filesystem",
                    profile_path="/tmp/workos-profile",
                    status="ready",
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_persistent_service_browser_manager",
        lambda: type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.bootstrap_nova_session",
        lambda *args, **kwargs: bootstrap_calls.append(kwargs) or Result(),
    )
    monkeypatch.setattr("app.agents.connected_service_runner.act_with_retry", lambda *_args, **_kwargs: None)

    result = run_connected_service(run.id, employee, connected_service)

    assert result["success"] is True
    assert bootstrap_calls[0]["cdp_endpoint_url"] == "ws://persistent-browser"
    assert bootstrap_calls[0]["cdp_use_existing_page"] is False
    assert bootstrap_calls[0]["starting_page"] == "https://dashboard.workos.com/"


def test_connected_service_runner_fails_when_service_session_is_already_in_use(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = employee_fixture()
    connected_service = connected_service_fixture()
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    monkeypatch.setattr("app.agents.connected_service_runner.NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr("app.agents.connected_service_runner.has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_browser_profile": lambda self, profile_id: BrowserProfile(
                    id=profile_id,
                    provider="filesystem",
                    profile_path="/tmp/workos-profile",
                    status="ready",
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_persistent_service_browser_manager",
        lambda: type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                )
            },
        )(),
    )

    lock = connected_service_runner._service_session_lock(connected_service.id)
    assert lock.acquire(blocking=False) is True
    try:
        result = run_connected_service(run.id, employee, connected_service)
    finally:
        lock.release()
        connected_service_runner._SERVICE_SESSION_LOCKS.clear()

    assert result["success"] is False
    assert "already in use" in result["error"].lower()


def test_connected_service_runner_marks_service_reauth_required_when_sign_in_page_is_reopened(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = employee_fixture()
    connected_service = connected_service_fixture()
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    reauth_calls: list[tuple[str, str | None]] = []

    class Result:
        ok = True
        nova = SimpleNamespace(
            page=SimpleNamespace(
                url="https://dashboard.workos.com/signin",
                title=lambda: "Sign in",
            )
        )
        error = None
        close = staticmethod(lambda: None)

    monkeypatch.setattr("app.agents.connected_service_runner.NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr("app.agents.connected_service_runner.has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_browser_profile": lambda self, profile_id: BrowserProfile(
                    id=profile_id,
                    provider="filesystem",
                    profile_path="/tmp/workos-profile",
                    status="ready",
                ),
                "mark_reauth_required": lambda self, service_id, *, last_error=None: reauth_calls.append((service_id, last_error)),
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_persistent_service_browser_manager",
        lambda: type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                )
            },
        )(),
    )
    monkeypatch.setattr("app.agents.connected_service_runner.bootstrap_nova_session", lambda *args, **kwargs: Result())
    monkeypatch.setattr(
        "app.agents.connected_service_runner.act_with_retry",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("act_with_retry should not run on sign-in page")),
    )

    result = run_connected_service(run.id, employee, connected_service)

    assert result["success"] is False
    assert "re-authentication" in result["error"].lower()
    assert reauth_calls == [
        (
            connected_service.id,
            "Saved session reopened on a sign-in page. Re-authentication is required before onboarding can continue.",
        )
    ]


def test_connected_service_runner_fails_when_bootstrap_exceeds_timeout(monkeypatch) -> None:
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = employee_fixture()
    connected_service = connected_service_fixture()
    run = run_store.create(employee, [connected_service.id], connected_services=[connected_service])

    class Result:
        ok = True
        nova = object()
        error = None
        close = staticmethod(lambda: None)

    monkeypatch.setattr("app.agents.connected_service_runner.NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr("app.agents.connected_service_runner.has_nova_act_credentials", lambda: True)
    monkeypatch.setattr("app.agents.connected_service_runner.settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS", 0.02)
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_browser_profile": lambda self, profile_id: BrowserProfile(
                    id=profile_id,
                    provider="filesystem",
                    profile_path="/tmp/workos-profile",
                    status="ready",
                )
            },
        )(),
    )
    monkeypatch.setattr(
        "app.agents.connected_service_runner.build_persistent_service_browser_manager",
        lambda: type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                )
            },
        )(),
    )

    def slow_bootstrap(*_args, **_kwargs):
        time.sleep(0.1)
        return Result()

    monkeypatch.setattr("app.agents.connected_service_runner.bootstrap_nova_session", slow_bootstrap)
    monkeypatch.setattr("app.agents.connected_service_runner.act_with_retry", lambda *_args, **_kwargs: None)

    result = run_connected_service(run.id, employee, connected_service)

    assert result["success"] is False
    assert "bootstrap timed out" in result["error"].lower()

    updated = run_store.get(run.id)
    assert updated is not None
    agent = updated.agents[0]
    assert agent.status == "failed"
    assert agent.current_step == "Failed"
