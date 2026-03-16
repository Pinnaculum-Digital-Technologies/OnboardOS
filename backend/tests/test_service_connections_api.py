from __future__ import annotations

from httpx import ASGITransport, AsyncClient
import pytest

from app.main import app


@pytest.mark.anyio
async def test_service_connection_api_supports_setup_lifecycle(tmp_path, monkeypatch) -> None:
    from app.api import service_connections
    from app.services import service_connection_manager
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    monkeypatch.setattr(service_connections.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    service_connections.connection_manager = service_connections.build_connection_manager()

    class Result:
        ok = True
        nova = object()
        error = None

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr(service_connection_manager, "bootstrap_nova_session", lambda *args, **kwargs: Result())

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/service-connections",
            json={
                "template_id": "builtin-slack",
                "name": "Acme Slack Admin",
                "base_url": "https://slack.com/admin",
                "instruction_prompt": "Invite the employee to Slack and verify they appear in the workspace directory.",
            },
        )
        assert create_response.status_code == 201
        connection = create_response.json()
        assert connection["status"] == "draft"
        assert connection["instruction_prompt"] == "Invite the employee to Slack and verify they appear in the workspace directory."

        auth_response = await client.post(f"/api/service-connections/{connection['id']}/start-auth")
        assert auth_response.status_code == 200
        auth_payload = auth_response.json()
        assert auth_payload["connection"]["status"] == "auth_required"
        assert auth_payload["auth_session"]["connection_id"] == connection["id"]
        assert auth_payload["auth_session"]["status"] == "awaiting_admin"
        assert auth_payload["auth_session"]["profile_path"]

        ready_response = await client.post(
            f"/api/service-connections/{connection['id']}/complete-auth",
            json={},
        )
        assert ready_response.status_code == 200
        ready_payload = ready_response.json()
        assert ready_payload["connection"]["status"] == "ready"
        assert ready_payload["browser_profile"]["profile_path"] == auth_payload["auth_session"]["profile_path"]

        reauth_response = await client.post(f"/api/service-connections/{connection['id']}/reauth-required", json={"last_error": "Session expired"})
        assert reauth_response.status_code == 200
        assert reauth_response.json()["status"] == "reauth_required"


@pytest.mark.anyio
async def test_service_connection_start_auth_returns_502_when_bootstrap_fails(tmp_path, monkeypatch) -> None:
    from app.api import service_connections
    from app.services import service_connection_manager
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()
    monkeypatch.setattr(service_connections.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    service_connections.connection_manager = service_connections.build_connection_manager()

    class Result:
        ok = False
        nova = None
        error = "WorkOS browser startup failed"

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr(service_connection_manager, "bootstrap_nova_session", lambda *args, **kwargs: Result())

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/service-connections",
            json={
                "template_id": "builtin-slack",
                "name": "Acme WorkOS Admin",
                "base_url": "https://dashboard.workos.com/",
                "instruction_prompt": "Sign in and prepare the admin session for reuse.",
            },
        )
        assert create_response.status_code == 201
        connection = create_response.json()

        auth_response = await client.post(f"/api/service-connections/{connection['id']}/start-auth")
        assert auth_response.status_code == 502
        assert auth_response.json()["detail"] == "WorkOS browser startup failed"
