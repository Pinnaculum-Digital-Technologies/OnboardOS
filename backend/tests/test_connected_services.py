from __future__ import annotations

from types import SimpleNamespace

from app.db.sqlite import SQLiteDatabase
from app.models.connected_service import ConnectedService
from app.repositories.connected_service_repository import ConnectedServiceRepository
from app.services.connected_service_manager import ConnectedServiceManager, SessionVerificationResult


def test_connected_service_schema_initializes(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    database.initialize()

    with database.connect() as db:
        table_names = {
            row["name"]
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

    assert "connected_services" in table_names


def test_connected_service_model_defaults() -> None:
    service = ConnectedService(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    assert service.status == "draft"
    assert service.browser_profile_id is None


def test_connected_service_repository_persists_service(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = ConnectedServiceRepository(database)

    created = repository.create_service(
        ConnectedService(
            name="WorkOS",
            base_url="https://dashboard.workos.com/",
            instruction_prompt="Invite the employee and verify access.",
        )
    )

    reloaded = repository.get_service(created.id)

    assert reloaded is not None
    assert reloaded.name == "WorkOS"
    assert reloaded.instruction_prompt == "Invite the employee and verify access."


def test_connected_service_manager_marks_service_ready_with_profile(tmp_path, monkeypatch) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = ConnectedServiceRepository(database)
    manager = ConnectedServiceManager(
        repository=repository,
        browser_manager=type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: SimpleNamespace(
                    service_id=service_id,
                    profile_path=profile_path,
                    ws_url="ws://persistent-browser",
                    debug_port=9222,
                ),
                "close_browser": lambda self, service_id: None,
            },
        )(),
    )

    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    monkeypatch.setattr(manager, "_verify_saved_session", lambda *_args, **_kwargs: SessionVerificationResult(ok=True))

    ready, profile = manager.complete_authentication(created.id, profile_path=str(tmp_path / "profiles" / "workos"))

    assert ready.status == "ready"
    assert ready.browser_profile_id == profile.id
    assert ready.last_verified_at is not None


def test_connected_service_manager_can_mark_reauth_required(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = ConnectedServiceRepository(database)
    manager = ConnectedServiceManager(
        repository=repository,
        browser_manager=type("BrowserManager", (), {"close_browser": lambda self, service_id: None})(),
    )

    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    updated = manager.mark_reauth_required(created.id, last_error="Session expired")

    assert updated.status == "reauth_required"
    assert updated.last_error == "Session expired"


def test_connected_service_manager_start_auth_uses_persistent_browser(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = ConnectedServiceRepository(database)
    browser_calls: list[tuple[str, str, str, bool, bool]] = []
    manager = ConnectedServiceManager(
        repository=repository,
        browser_manager=type(
            "BrowserManager",
            (),
            {
                "ensure_browser": lambda self, service_id, profile_path, start_url, *, force_restart, headless: (
                    browser_calls.append((service_id, profile_path, start_url, force_restart, headless))
                    or SimpleNamespace(
                        service_id=service_id,
                        profile_path=profile_path,
                        ws_url="ws://persistent-browser",
                        debug_port=9222,
                    )
                ),
                "close_browser": lambda self, service_id: None,
            },
        )(),
    )

    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    service, session = manager.start_authentication(created.id, force_restart=True)

    assert service.status == "auth_required"
    assert session.start_url == "https://dashboard.workos.com/"
    assert session.last_error is None
    assert browser_calls == [
        (
            created.id,
            session.profile_path,
            "https://dashboard.workos.com/",
            True,
            False,
        )
    ]


def test_connected_service_manager_complete_auth_verifies_against_persistent_browser(tmp_path, monkeypatch) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = ConnectedServiceRepository(database)

    browser_calls: list[tuple[str, str, str, bool, bool]] = []

    class FakeBrowserManager:
        def ensure_browser(self, service_id: str, profile_path: str, start_url: str, *, force_restart: bool, headless: bool):
            browser_calls.append((service_id, profile_path, start_url, force_restart, headless))
            return SimpleNamespace(
                service_id=service_id,
                profile_path=profile_path,
                ws_url="ws://persistent-browser",
                debug_port=9222,
            )

        def close_browser(self, service_id: str) -> None:
            return None

    manager = ConnectedServiceManager(repository=repository, browser_manager=FakeBrowserManager())

    captured_bootstrap_kwargs: list[dict] = []

    class Result:
        ok = True
        nova = SimpleNamespace(page=SimpleNamespace(url="https://dashboard.workos.com/environment", title=lambda: "WorkOS"))
        error = None

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr(
        "app.services.connected_service_manager.bootstrap_nova_session",
        lambda *args, **kwargs: captured_bootstrap_kwargs.append(kwargs) or Result(),
    )

    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    _service, session = manager.start_authentication(created.id, force_restart=True)
    ready, _profile = manager.complete_authentication(created.id)

    assert ready.status == "ready"
    assert session.profile_path is not None
    assert browser_calls[0] == (created.id, session.profile_path, "https://dashboard.workos.com/", True, False)
    assert browser_calls[1] == (created.id, session.profile_path, "https://dashboard.workos.com/", False, False)
    assert captured_bootstrap_kwargs[0]["cdp_endpoint_url"] == "ws://persistent-browser"
    assert captured_bootstrap_kwargs[0]["cdp_use_existing_page"] is True
