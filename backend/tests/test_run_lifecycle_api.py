import pytest
from httpx import ASGITransport, AsyncClient

from app.api import onboarding
from app.core.state import run_store
from app.main import app
from app.models.connected_service import ConnectedService
from app.models.employee import EmployeeCreate
from app.models.service_connection import ServiceConnection
from app.models.template import ServiceTemplate, TemplateStage


@pytest.fixture(autouse=True)
def clear_store():
    run_store._runs.clear()
    run_store._hitl_events.clear()
    yield
    run_store._runs.clear()
    run_store._hitl_events.clear()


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


@pytest.mark.anyio
async def test_archive_endpoint_returns_204_and_removes_run_from_list() -> None:
    run = run_store.create(employee_fixture(), ["gsuite"])
    run_store.set_status(run.id, "failed")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/api/runs/{run.id}/archive")
        list_response = await client.get("/api/runs")
        detail_response = await client.get(f"/api/runs/{run.id}")

    assert response.status_code == 204
    assert all(item["id"] != run.id for item in list_response.json())
    assert detail_response.status_code == 200
    assert detail_response.json()["archived_at"] is not None


@pytest.mark.anyio
async def test_create_endpoint_launches_run_without_waiting(monkeypatch) -> None:
    started: list[tuple[str, object, list[str]]] = []
    employee = employee_fixture()
    employee.tools_requested = ["gsuite"]
    payload = employee.model_dump(mode="json")

    monkeypatch.setattr(
        onboarding,
        "launch_onboarding_run",
        lambda run_id, employee, tools: started.append((run_id, employee, tools)),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert [agent["tool"] for agent in body["agents"]] == ["gsuite"]
    assert started == [(body["id"], employee, ["gsuite"])]


@pytest.mark.anyio
async def test_create_endpoint_accepts_service_template_ids(monkeypatch) -> None:
    started: list[tuple[str, object, list[str]]] = []
    employee = employee_fixture()
    employee.service_template_ids = ["builtin-slack"]
    employee.connected_service_ids = ["connection-slack"]
    payload = employee.model_dump(mode="json")
    builtin_template = ServiceTemplate(
        id="builtin-slack",
        name="Slack",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        stages=[TemplateStage(order=1, type="open_page", title="Open Slack admin")],
    )

    monkeypatch.setattr(onboarding.runtime_config, "validate_tools_live_ready", lambda tools: [])
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        onboarding.templates_api.template_store,
        "list_templates",
        lambda: [builtin_template],
    )
    monkeypatch.setattr(
        onboarding,
        "launch_onboarding_run",
        lambda run_id, employee, tools: started.append((run_id, employee, tools)),
    )
    monkeypatch.setattr(
        onboarding,
        "build_connection_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_connection": lambda self, connection_id: ServiceConnection(
                    id="connection-slack",
                    template_id="builtin-slack",
                    name="Slack Admin",
                    base_url="https://slack.com/admin",
                    instruction_prompt="Invite the employee to Slack and verify access.",
                    status="ready",
                )
                if connection_id == "connection-slack"
                else None
            },
        )(),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["employee"]["connected_service_ids"] == ["connection-slack"]
    assert body["connected_services"][0]["slug"] == "slack"
    assert [agent["tool"] for agent in body["agents"]] == ["slack"]
    assert started == [(body["id"], employee, ["slack"])]


@pytest.mark.anyio
async def test_create_endpoint_accepts_ready_service_connections_without_template_ids(monkeypatch) -> None:
    started: list[tuple[str, object, list[str]]] = []
    employee = employee_fixture()
    employee.connected_service_ids = ["connection-slack"]
    payload = employee.model_dump(mode="json")
    builtin_template = ServiceTemplate(
        id="builtin-slack",
        name="Slack",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        stages=[TemplateStage(order=1, type="open_page", title="Open Slack admin")],
    )

    monkeypatch.setattr(onboarding.runtime_config, "validate_tools_live_ready", lambda tools: [])
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        onboarding.templates_api.template_store,
        "list_templates",
        lambda: [builtin_template],
    )
    monkeypatch.setattr(
        onboarding,
        "launch_onboarding_run",
        lambda run_id, employee, tools: started.append((run_id, employee, tools)),
    )
    monkeypatch.setattr(
        onboarding,
        "build_connection_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_connection": lambda self, connection_id: ServiceConnection(
                    id="connection-slack",
                    template_id="builtin-slack",
                    name="Slack Admin",
                    base_url="https://slack.com/admin",
                    status="ready",
                    instruction_prompt="Invite the employee and verify access.",
                )
                if connection_id == "connection-slack"
                else None
            },
        )(),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["employee"]["connected_service_ids"] == ["connection-slack"]
    assert body["connected_services"][0]["slug"] == "slack"
    assert [agent["tool"] for agent in body["agents"]] == ["slack"]
    assert started == [(body["id"], employee.model_copy(update={"service_template_ids": ["builtin-slack"]}), ["slack"])]


@pytest.mark.anyio
async def test_create_endpoint_accepts_connected_service_ids_only(monkeypatch) -> None:
    started: list[tuple[str, object, list[str]]] = []
    employee = employee_fixture()
    employee.connected_service_ids = ["service-workos"]
    payload = employee.model_dump(mode="json")

    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        onboarding,
        "launch_onboarding_run",
        lambda run_id, employee, tools: started.append((run_id, employee, tools)),
    )
    monkeypatch.setattr(
        onboarding,
        "build_connected_service_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_service": lambda self, service_id: ConnectedService(
                    id="service-workos",
                    name="WorkOS",
                    base_url="https://dashboard.workos.com/",
                    instruction_prompt="Invite the employee and verify access.",
                    status="ready",
                    browser_profile_id="profile-workos",
                )
                if service_id == "service-workos"
                else None
            },
        )(),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["employee"]["connected_service_ids"] == ["service-workos"]
    assert body["connected_services"][0]["id"] == "service-workos"
    assert body["connected_services"][0]["instruction_prompt"] == "Invite the employee and verify access."
    assert [agent["tool"] for agent in body["agents"]] == ["service-workos"]
    assert started == [(body["id"], employee, ["service-workos"])]


@pytest.mark.anyio
async def test_restart_endpoint_returns_new_run_and_preserves_lineage(monkeypatch) -> None:
    run = run_store.create(employee_fixture(), ["gsuite", "slack"])
    run_store.set_status(run.id, "failed")
    started: list[tuple[str, object, list[str]]] = []

    monkeypatch.setattr(
        onboarding,
        "launch_onboarding_run",
        lambda run_id, employee, tools: started.append((run_id, employee, tools)),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/api/runs/{run.id}/restart")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] != run.id
    assert payload["restart_of_run_id"] == run.id
    assert [agent["tool"] for agent in payload["agents"]] == ["gsuite", "slack"]
    assert started == [(payload["id"], employee_fixture(), ["gsuite", "slack"])]


@pytest.mark.anyio
async def test_restart_endpoint_rejects_running_run() -> None:
    run = run_store.create(employee_fixture(), ["gsuite"])
    run_store.set_status(run.id, "running")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/api/runs/{run.id}/restart")

    assert response.status_code == 400
    assert response.json()["detail"] == "Only terminal runs can be restarted"
