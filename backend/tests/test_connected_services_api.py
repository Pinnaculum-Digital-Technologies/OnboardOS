from __future__ import annotations

from httpx import ASGITransport, AsyncClient
import pytest

from app.main import app


def _fake_browser_manager(*, ws_url: str = "ws://persistent-browser", error: Exception | None = None):
    class FakeBrowserManager:
        def ensure_browser(self, service_id: str, profile_path: str, start_url: str, *, force_restart: bool, headless: bool):
            if error is not None:
                raise error
            return type(
                "Browser",
                (),
                {
                    "service_id": service_id,
                    "profile_path": profile_path,
                    "ws_url": ws_url,
                    "debug_port": 9222,
                },
            )()

        def close_browser(self, service_id: str) -> None:
            return None

    return FakeBrowserManager()


@pytest.mark.anyio
async def test_connected_service_api_supports_setup_lifecycle_with_fresh_retry(tmp_path, monkeypatch) -> None:
    from app.api import connected_services
    from app.services import connected_service_manager

    monkeypatch.setattr(connected_service_manager.settings, "DATABASE_PATH", str(tmp_path / "onboardos.db"))
    monkeypatch.setattr(
        connected_service_manager,
        "build_persistent_service_browser_manager",
        lambda: _fake_browser_manager(),
    )
    connected_services.connected_service_manager = connected_services.build_connected_service_manager()

    class Result:
        ok = True
        nova = object()
        error = None

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr(connected_service_manager, "bootstrap_nova_session", lambda *args, **kwargs: Result())

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/connected-services",
            json={
                "name": "WorkOS",
                "base_url": "https://dashboard.workos.com/",
                "instruction_prompt": "Invite the employee and verify access.",
            },
        )
        assert create_response.status_code == 201
        service = create_response.json()
        assert service["status"] == "draft"

        first_auth_response = await client.post(f"/api/connected-services/{service['id']}/start-auth")
        assert first_auth_response.status_code == 200
        first_payload = first_auth_response.json()
        assert first_payload["service"]["status"] == "auth_required"
        assert first_payload["auth_session"]["service_id"] == service["id"]
        assert first_payload["auth_session"]["status"] == "awaiting_admin"

        second_auth_response = await client.post(f"/api/connected-services/{service['id']}/start-auth")
        assert second_auth_response.status_code == 200
        second_payload = second_auth_response.json()
        assert second_payload["auth_session"]["id"] != first_payload["auth_session"]["id"]

        ready_response = await client.post(
            f"/api/connected-services/{service['id']}/complete-auth",
            json={},
        )
        assert ready_response.status_code == 200
        ready_payload = ready_response.json()
        assert ready_payload["service"]["status"] == "ready"
        assert ready_payload["browser_profile"]["profile_path"] == second_payload["auth_session"]["profile_path"]

        repeated_ready_response = await client.post(
            f"/api/connected-services/{service['id']}/complete-auth",
            json={},
        )
        assert repeated_ready_response.status_code == 200
        repeated_ready_payload = repeated_ready_response.json()
        assert repeated_ready_payload["service"]["status"] == "ready"
        assert repeated_ready_payload["browser_profile"]["id"] == ready_payload["browser_profile"]["id"]

        reauth_response = await client.post(
            f"/api/connected-services/{service['id']}/reauth-required",
            json={"last_error": "Session expired"},
        )
        assert reauth_response.status_code == 200
        assert reauth_response.json()["status"] == "reauth_required"


@pytest.mark.anyio
async def test_connected_service_start_auth_returns_502_when_bootstrap_fails(tmp_path, monkeypatch) -> None:
    from app.api import connected_services
    from app.services import connected_service_manager

    monkeypatch.setattr(connected_service_manager.settings, "DATABASE_PATH", str(tmp_path / "onboardos.db"))
    monkeypatch.setattr(
        connected_service_manager,
        "build_persistent_service_browser_manager",
        lambda: _fake_browser_manager(error=RuntimeError("WorkOS browser startup failed")),
    )
    connected_services.connected_service_manager = connected_services.build_connected_service_manager()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/connected-services",
            json={
                "name": "WorkOS",
                "base_url": "https://dashboard.workos.com/",
                "instruction_prompt": "Invite the employee and verify access.",
            },
        )
        assert create_response.status_code == 201
        service = create_response.json()

        auth_response = await client.post(f"/api/connected-services/{service['id']}/start-auth")
        assert auth_response.status_code == 502
        assert auth_response.json()["detail"] == "WorkOS browser startup failed"


@pytest.mark.anyio
async def test_connected_service_complete_auth_requires_verified_reopen(tmp_path, monkeypatch) -> None:
    from app.api import connected_services
    from app.services import connected_service_manager

    monkeypatch.setattr(connected_service_manager.settings, "DATABASE_PATH", str(tmp_path / "onboardos.db"))
    monkeypatch.setattr(
        connected_service_manager,
        "build_persistent_service_browser_manager",
        lambda: _fake_browser_manager(),
    )
    connected_services.connected_service_manager = connected_services.build_connected_service_manager()

    class VerificationPage:
        url = "https://dashboard.workos.com/signin"

        @staticmethod
        def title() -> str:
            return "Sign in"

    class VerificationBootstrapResult:
        ok = True
        nova = type("Nova", (), {"page": VerificationPage()})()
        error = None

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr(
        connected_service_manager,
        "bootstrap_nova_session",
        lambda *args, **kwargs: VerificationBootstrapResult(),
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/connected-services",
            json={
                "name": "WorkOS",
                "base_url": "https://dashboard.workos.com/",
                "instruction_prompt": "Invite the employee and verify access.",
            },
        )
        assert create_response.status_code == 201
        service = create_response.json()

        start_response = await client.post(f"/api/connected-services/{service['id']}/start-auth")
        assert start_response.status_code == 200

        complete_response = await client.post(
            f"/api/connected-services/{service['id']}/complete-auth",
            json={},
        )
        assert complete_response.status_code == 409
        assert complete_response.json()["detail"] == (
            "Saved session reopened on a sign-in page. Re-authentication is required before onboarding can continue."
        )

        list_response = await client.get("/api/connected-services")
        assert list_response.status_code == 200
        [reloaded] = list_response.json()
        assert reloaded["status"] == "reauth_required"
        assert reloaded["last_error"] == (
            "Saved session reopened on a sign-in page. Re-authentication is required before onboarding can continue."
        )


@pytest.mark.anyio
async def test_connected_service_api_deletes_service_from_workspace(tmp_path, monkeypatch) -> None:
    from app.api import connected_services
    from app.services import connected_service_manager

    monkeypatch.setattr(connected_service_manager.settings, "DATABASE_PATH", str(tmp_path / "onboardos.db"))
    connected_services.connected_service_manager = connected_services.build_connected_service_manager()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/connected-services",
            json={
                "name": "WorkOS",
                "base_url": "https://dashboard.workos.com/",
                "instruction_prompt": "Invite the employee and verify access.",
            },
        )
        assert create_response.status_code == 201
        service = create_response.json()

        delete_response = await client.delete(f"/api/connected-services/{service['id']}")
        assert delete_response.status_code == 204

        list_response = await client.get("/api/connected-services")
        assert list_response.status_code == 200
        assert list_response.json() == []
