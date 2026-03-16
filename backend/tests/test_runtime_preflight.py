import pytest
from httpx import ASGITransport, AsyncClient

from app.api import onboarding, templates
from app.main import app
from app.models.connected_service import ConnectedService
from app.models.service_connection import ServiceConnection
from app.services.service_connection_manager import build_connection_manager
from app.services import runtime_config


@pytest.mark.anyio
async def test_create_run_rejects_when_nova_api_key_missing(monkeypatch) -> None:
    monkeypatch.setattr(runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_API_KEY", None)
    monkeypatch.setattr(runtime_config.settings, "GITHUB_ORG", "acme-inc")
    monkeypatch.setattr(runtime_config, "has_nova_act_credentials", lambda: False)

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "tools_requested": ["slack"],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "NOVA_ACT_API_KEY" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_run_rejects_tools_that_are_not_live_ready(monkeypatch) -> None:
    monkeypatch.setattr(runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(runtime_config.settings, "NOVA_ACT_API_KEY", "live-key")
    monkeypatch.setattr(runtime_config.settings, "GITHUB_ORG", "YOUR_ORG")
    monkeypatch.setattr(runtime_config, "has_nova_act_credentials", lambda: True)

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "software_engineer",
        "department": "Engineering",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "tools_requested": ["github"],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "GitHub" in response.json()["detail"]
    assert "GITHUB_ORG" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_run_rejects_unknown_service_template(monkeypatch) -> None:
    monkeypatch.setattr(runtime_config, "validate_tools_live_ready", lambda tools: [])

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "service_template_ids": ["missing-template"],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "service template" in response.json()["detail"].lower()


@pytest.mark.anyio
async def test_create_run_rejects_service_templates_with_blocking_readiness(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(runtime_config, "validate_tools_live_ready", lambda tools: [])
    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    blocked = templates.template_store.create_template(
        {
            "name": "CRM",
            "slug": "crm",
            "start_url": "https://crm.example.com/admin",
            "fields": [],
            "stages": [],
        }
    )

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "service_template_ids": [blocked.id],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "not ready" in response.json()["detail"].lower()
    assert "No stages configured" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_run_allows_custom_service_templates_without_builtin_tool_preflight(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    monkeypatch.setattr(onboarding, "launch_onboarding_run", lambda *args, **kwargs: None)

    custom_template = templates.template_store.create_template(
        {
            "name": "WorkOS",
            "slug": "work-os",
            "start_url": "https://app.workos.example.com/admin",
            "fields": [],
            "stages": [
                {
                    "order": 1,
                    "type": "open_page",
                    "title": "Open WorkOS admin",
                    "target": "WorkOS admin console",
                }
            ],
        }
    )

    validated_tools: list[str] = []

    def capture_preflight(tools: list[str]) -> list[str]:
        validated_tools.extend(tools)
        return []

    monkeypatch.setattr(onboarding.runtime_config, "validate_tools_live_ready", capture_preflight)
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(
        onboarding,
        "build_connection_manager",
        lambda: type(
            "Manager",
            (),
            {
                "get_connection": lambda self, connection_id: ServiceConnection(
                    id="connection-workos",
                    template_id=custom_template.id,
                    name="WorkOS Admin",
                    base_url=custom_template.start_url,
                    instruction_prompt="Open WorkOS, invite the employee, and verify access.",
                    status="ready",
                )
                if connection_id == "connection-workos"
                else None
            },
        )(),
    )

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "service_template_ids": [custom_template.id],
        "connected_service_ids": ["connection-workos"],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    assert validated_tools == []


@pytest.mark.anyio
async def test_create_run_rejects_template_backed_launch_without_ready_connection(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    monkeypatch.setattr(onboarding.runtime_config, "validate_tools_live_ready", lambda tools: [])
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)

    custom_template = templates.template_store.create_template(
        {
            "name": "WorkOS",
            "slug": "work-os",
            "start_url": "https://app.workos.example.com/admin",
            "fields": [],
            "stages": [{"order": 1, "type": "open_page", "title": "Open WorkOS admin"}],
        }
    )

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "service_template_ids": [custom_template.id],
        "connected_service_ids": [],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "service connection" in response.json()["detail"].lower()


@pytest.mark.anyio
async def test_create_run_allows_template_backed_launch_with_ready_connection(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    monkeypatch.setattr(onboarding.runtime_config, "validate_tools_live_ready", lambda tools: [])
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)
    monkeypatch.setattr(onboarding, "launch_onboarding_run", lambda *args, **kwargs: None)

    custom_template = templates.template_store.create_template(
        {
            "name": "WorkOS",
            "slug": "work-os",
            "start_url": "https://app.workos.example.com/admin",
            "fields": [],
            "stages": [{"order": 1, "type": "open_page", "title": "Open WorkOS admin"}],
        }
    )
    connection_manager = build_connection_manager()
    connection = connection_manager.create_draft_connection(
        template_id=custom_template.id,
        name="WorkOS Admin",
        base_url=custom_template.start_url,
        instruction_prompt="Open WorkOS admin, invite the employee, and verify access.",
    )
    ready_connection, _profile = connection_manager.complete_authentication(
        connection.id,
        profile_path=str(tmp_path / "profiles" / "workos"),
    )

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "service_template_ids": [custom_template.id],
        "connected_service_ids": [ready_connection.id],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 201
    assert response.json()["employee"]["connected_service_ids"] == [ready_connection.id]


@pytest.mark.anyio
async def test_create_run_rejects_connected_service_launch_without_ready_service(monkeypatch) -> None:
    monkeypatch.setattr(onboarding.runtime_config, "NOVA_ACT_AVAILABLE", True)
    monkeypatch.setattr(onboarding.runtime_config, "has_nova_act_credentials", lambda: True)

    payload = {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "role": "sales",
        "department": "Sales",
        "start_date": "2026-03-20",
        "manager_name": "Grace Hopper",
        "phone_number": "+15550100",
        "connected_service_ids": ["service-workos"],
    }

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
                    status="draft",
                )
                if service_id == "service-workos"
                else None
            },
        )(),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/onboard", json=payload)

    assert response.status_code == 422
    assert "ready connected service" in response.json()["detail"].lower()
