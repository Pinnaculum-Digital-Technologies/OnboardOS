from __future__ import annotations

from app.db.sqlite import SQLiteDatabase
from app.models.service_connection import BrowserProfile, ConnectionAuthSession, ServiceConnection
from app.repositories.service_connection_repository import ServiceConnectionRepository
from app.repositories.template_repository import TemplateRepository
from app.services.service_connection_manager import ServiceConnectionManager
from app.services.template_library import builtin_templates
from app.services.template_store import TemplateStore


def test_service_connection_repository_persists_ready_connection_with_profile(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    TemplateRepository(database).replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)

    draft = repository.create_connection(
        ServiceConnection(
            template_id="builtin-slack",
            name="Acme Slack Admin",
            base_url="https://slack.com/admin",
            instruction_prompt="Invite the employee to Slack and verify they appear in the workspace directory.",
        )
    )
    profile = repository.save_browser_profile(
        BrowserProfile(
            provider="filesystem",
            profile_path=str(tmp_path / "profiles" / "slack-admin"),
            status="ready",
        )
    )

    ready = repository.update_connection(
        draft.id,
        status="ready",
        browser_profile_id=profile.id,
        last_verified_at=profile.updated_at,
    )

    reloaded = ServiceConnectionRepository(database).get_connection(ready.id)

    assert reloaded is not None
    assert reloaded.status == "ready"
    assert reloaded.browser_profile_id == profile.id
    assert reloaded.last_verified_at is not None


def test_service_connection_repository_persists_instruction_prompt(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    TemplateRepository(database).replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)

    created = repository.create_connection(
        ServiceConnection(
            template_id="builtin-slack",
            name="Acme Slack Admin",
            base_url="https://slack.com/admin",
            instruction_prompt="Invite the employee to Slack and add them to the Engineering channels.",
        )
    )

    reloaded = repository.get_connection(created.id)

    assert reloaded is not None
    assert reloaded.instruction_prompt == "Invite the employee to Slack and add them to the Engineering channels."


def test_service_connection_repository_persists_auth_session(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    TemplateRepository(database).replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)

    connection = repository.create_connection(
        ServiceConnection(
            template_id="builtin-slack",
            name="Acme Slack Admin",
            base_url="https://slack.com/admin",
            instruction_prompt="Invite the employee to Slack and verify they appear in the workspace directory.",
        )
    )

    session = repository.create_auth_session(
        ConnectionAuthSession(
            connection_id=connection.id,
            start_url=connection.base_url,
            profile_path=str(tmp_path / "profiles" / connection.id),
            status="awaiting_admin",
        )
    )

    reloaded = repository.get_auth_session(session.id)
    active = repository.get_active_auth_session(connection.id)

    assert reloaded is not None
    assert reloaded.connection_id == connection.id
    assert reloaded.profile_path is not None
    assert reloaded.status == "awaiting_admin"
    assert active is not None
    assert active.id == session.id


def test_service_connection_manager_starts_and_completes_authentication(tmp_path, monkeypatch) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    template_repository = TemplateRepository(database)
    template_repository.replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)
    manager = ServiceConnectionManager(
        repository=repository,
        template_store=TemplateStore(tmp_path / "service_templates.json", repository=template_repository),
    )

    class Result:
        ok = True
        nova = object()
        error = None

        @staticmethod
        def close() -> None:
            return None

    monkeypatch.setattr("app.services.service_connection_manager.bootstrap_nova_session", lambda *args, **kwargs: Result())

    connection = manager.create_draft_connection(
        template_id="builtin-slack",
        name="Acme Slack Admin",
        base_url="https://slack.com/admin",
        instruction_prompt="Invite the employee to Slack and verify they appear in the workspace directory.",
    )

    updated_connection, session = manager.start_authentication(connection.id)
    assert updated_connection.status == "auth_required"
    assert session.connection_id == connection.id
    assert session.status == "awaiting_admin"
    assert session.profile_path is not None

    ready_connection, profile = manager.complete_authentication(connection.id)
    assert ready_connection.status == "ready"
    assert ready_connection.browser_profile_id == profile.id
    assert profile.profile_path == session.profile_path
    assert profile.status == "ready"

    captured_session = repository.get_auth_session(session.id)
    assert captured_session is not None
    assert captured_session.status == "captured"


def test_service_connection_manager_bootstraps_nova_for_authentication(tmp_path, monkeypatch) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    template_repository = TemplateRepository(database)
    template_repository.replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)
    manager = ServiceConnectionManager(
        repository=repository,
        template_store=TemplateStore(tmp_path / "service_templates.json", repository=template_repository),
    )

    calls: dict[str, object] = {}

    def fake_bootstrap(*args, **kwargs):
        calls["starting_page"] = kwargs["starting_page"]
        calls["user_data_dir"] = kwargs["user_data_dir"]
        calls["headless"] = kwargs["headless"]

        class Result:
            ok = True
            nova = object()
            error = None

            @staticmethod
            def close() -> None:
                return None

        return Result()

    monkeypatch.setattr("app.services.service_connection_manager.bootstrap_nova_session", fake_bootstrap)
    monkeypatch.setattr("app.services.service_connection_manager.settings.NOVA_ACT_HEADLESS", True)

    connection = manager.create_draft_connection(
        template_id="builtin-slack",
        name="Acme Slack Admin",
        base_url="https://slack.com/admin",
        instruction_prompt="Invite the employee to Slack and verify they appear in the workspace directory.",
    )

    _updated_connection, session = manager.start_authentication(connection.id)

    assert calls["starting_page"] == "https://slack.com/admin"
    assert calls["user_data_dir"] == session.profile_path
    assert calls["headless"] is False


def test_service_connection_manager_falls_back_to_blank_page_when_service_url_bootstrap_times_out(tmp_path, monkeypatch) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    template_repository = TemplateRepository(database)
    template_repository.replace_templates(builtin_templates())
    repository = ServiceConnectionRepository(database)
    manager = ServiceConnectionManager(
        repository=repository,
        template_store=TemplateStore(tmp_path / "service_templates.json", repository=template_repository),
    )

    started_pages: list[str] = []

    def fake_bootstrap(*args, **kwargs):
        started_pages.append(kwargs["starting_page"])

        class Result:
            nova = object()

            def __init__(self, ok: bool, error: str | None = None) -> None:
                self.ok = ok
                self.error = error

            @staticmethod
            def close() -> None:
                return None

        if kwargs["starting_page"] == "https://dashboard.workos.com/":
            return Result(False, "WorkOS browser startup failed: Page.goto timeout")
        return Result(True)

    monkeypatch.setattr("app.services.service_connection_manager.bootstrap_nova_session", fake_bootstrap)

    connection = manager.create_draft_connection(
        template_id="builtin-slack",
        name="Acme WorkOS Admin",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Sign in and prepare the admin session for reuse.",
    )

    updated_connection, session = manager.start_authentication(connection.id)

    assert updated_connection.status == "auth_required"
    assert session.status == "awaiting_admin"
    assert session.start_url == "about:blank"
    assert session.last_error == "The service page did not stay open automatically. Use the opened browser window to navigate to the service URL and sign in."
    assert started_pages == ["https://dashboard.workos.com/", "about:blank"]
