from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from pathlib import Path

from app.agents.nova_runtime import NovaBootstrapResult, bootstrap_nova_session, nova_act_api_key
from app.core.config import settings
from app.db.sqlite import SQLiteDatabase
from app.models.service_connection import BrowserProfile, ConnectionAuthSession, ServiceConnection, utc_now
from app.repositories.service_connection_repository import ServiceConnectionRepository
from app.services.template_store import TemplateStore
from app.repositories.template_repository import TemplateRepository


@dataclass
class ActiveAuthBootstrap:
    thread: threading.Thread
    ready_event: threading.Event
    close_event: threading.Event
    result: NovaBootstrapResult | None = None


@dataclass(frozen=True)
class AuthBootstrapAttempt:
    result: NovaBootstrapResult
    start_url: str
    note: str | None = None


_active_auth_bootstraps: dict[str, ActiveAuthBootstrap] = {}


class ServiceConnectionManager:
    def __init__(
        self,
        repository: ServiceConnectionRepository,
        template_store: TemplateStore,
    ) -> None:
        self.repository = repository
        self.template_store = template_store

    def create_draft_connection(
        self,
        *,
        template_id: str,
        name: str,
        base_url: str,
        instruction_prompt: str,
    ) -> ServiceConnection:
        if self.template_store.get_template(template_id) is None:
            raise KeyError(template_id)
        return self.repository.create_connection(
            ServiceConnection(
                template_id=template_id,
                name=name,
                base_url=base_url,
                instruction_prompt=instruction_prompt,
                status="draft",
            )
        )

    def start_authentication(self, connection_id: str) -> tuple[ServiceConnection, ConnectionAuthSession]:
        active_session = self.repository.get_active_auth_session(connection_id)
        if active_session is not None:
            connection = self.repository.update_connection(connection_id, status="auth_required", last_error=None)
            return connection, active_session

        connection = self.repository.get_connection(connection_id)
        if connection is None:
            raise KeyError(connection_id)

        profile_path = self._auth_profile_path(connection)
        os.makedirs(profile_path, exist_ok=True)
        bootstrap_attempt = self._start_auth_bootstrap(connection, profile_path)
        bootstrap = bootstrap_attempt.result
        if not bootstrap.ok:
            failed_connection = self.repository.update_connection(
                connection_id,
                status="failed",
                last_error=bootstrap.error or "Authentication bootstrap failed",
            )
            failed_session = self.repository.create_auth_session(
                ConnectionAuthSession(
                    connection_id=connection.id,
                    start_url=bootstrap_attempt.start_url,
                    profile_path=profile_path,
                    status="failed",
                    last_error=bootstrap.error,
                )
            )
            return failed_connection, failed_session

        session = self.repository.create_auth_session(
            ConnectionAuthSession(
                connection_id=connection.id,
                start_url=bootstrap_attempt.start_url,
                profile_path=profile_path,
                status="awaiting_admin",
                last_error=bootstrap_attempt.note,
            )
        )
        updated_connection = self.repository.update_connection(connection_id, status="auth_required", last_error=None)
        return updated_connection, session

    def complete_authentication(
        self,
        connection_id: str,
        *,
        profile_path: str | None = None,
        remote_profile_id: str | None = None,
    ) -> tuple[ServiceConnection, BrowserProfile]:
        active_session = self.repository.get_active_auth_session(connection_id)
        if active_session is None and profile_path is None:
            raise KeyError(connection_id)

        resolved_profile_path = profile_path or (active_session.profile_path if active_session is not None else None)
        if resolved_profile_path is not None:
            os.makedirs(resolved_profile_path, exist_ok=True)
        profile = self.repository.save_browser_profile(
            BrowserProfile(
                provider="filesystem" if resolved_profile_path else "agentcore",
                profile_path=resolved_profile_path,
                remote_profile_id=remote_profile_id,
                status="ready",
                last_verified_at=utc_now(),
            )
        )
        connection = self.repository.update_connection(
            connection_id,
            status="ready",
            browser_profile_id=profile.id,
            last_verified_at=profile.last_verified_at,
            last_error=None,
        )
        if active_session is not None:
            self.repository.update_auth_session(active_session.id, status="captured", profile_path=resolved_profile_path, last_error=None)
            active_bootstrap = _active_auth_bootstraps.pop(connection_id, None)
            if active_bootstrap is not None:
                active_bootstrap.close_event.set()
                active_bootstrap.thread.join(timeout=5)
        return connection, profile

    def mark_reauth_required(self, connection_id: str, *, last_error: str | None = None) -> ServiceConnection:
        return self.repository.update_connection(
            connection_id,
            status="reauth_required",
            last_error=last_error,
        )

    def get_connection(self, connection_id: str) -> ServiceConnection | None:
        return self.repository.get_connection(connection_id)

    def get_browser_profile(self, profile_id: str) -> BrowserProfile | None:
        return self.repository.get_browser_profile(profile_id)

    def list_connections(self) -> list[ServiceConnection]:
        return self.repository.list_connections()

    def _auth_profile_path(self, connection: ServiceConnection) -> str:
        root = Path(settings.SESSIONS_DIR) / "service-connections" / connection.id
        return str(root / "auth-profile")

    def _start_auth_bootstrap(self, connection: ServiceConnection, profile_path: str) -> AuthBootstrapAttempt:
        primary_attempt = self._bootstrap_for_url(connection, profile_path, connection.base_url)
        if primary_attempt.result.ok or connection.base_url == "about:blank":
            return primary_attempt

        fallback_attempt = self._bootstrap_for_url(connection, profile_path, "about:blank")
        if fallback_attempt.result.ok:
            return AuthBootstrapAttempt(
                result=fallback_attempt.result,
                start_url="about:blank",
                note=(
                    "The service page did not stay open automatically. "
                    "Use the opened browser window to navigate to the service URL and sign in."
                ),
            )

        return primary_attempt

    def _bootstrap_for_url(self, connection: ServiceConnection, profile_path: str, starting_page: str) -> AuthBootstrapAttempt:
        ready_event = threading.Event()
        close_event = threading.Event()
        placeholder_thread = threading.current_thread()
        active = ActiveAuthBootstrap(
            thread=placeholder_thread,
            ready_event=ready_event,
            close_event=close_event,
        )

        def _runner() -> None:
            result = bootstrap_nova_session(
                run_id=f"service-connection:{connection.id}",
                tool=f"service-connection:{connection.id}",
                label=connection.name,
                starting_page=starting_page,
                user_data_dir=profile_path,
                clone_user_data_dir=False,
                headless=False,
                nova_act_api_key=nova_act_api_key(),
            )
            active.result = result
            ready_event.set()
            if not result.ok or result.close is None:
                return
            close_event.wait()
            result.close()

        thread = threading.Thread(
            target=_runner,
            name=f"service-connection-auth-{connection.id}",
            daemon=True,
        )
        active.thread = thread
        _active_auth_bootstraps[connection.id] = active
        thread.start()
        ready_event.wait(timeout=settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS + 5)
        if active.result is None:
            _active_auth_bootstraps.pop(connection.id, None)
            return AuthBootstrapAttempt(
                result=NovaBootstrapResult(ok=False, error=f"{connection.name} browser startup timed out"),
                start_url=starting_page,
            )
        if not active.result.ok:
            _active_auth_bootstraps.pop(connection.id, None)
        return AuthBootstrapAttempt(result=active.result, start_url=starting_page)


def build_connection_manager() -> ServiceConnectionManager:
    template_path = Path(settings.SERVICE_TEMPLATES_PATH)
    database = SQLiteDatabase(template_path.with_suffix(".db"))
    template_store = TemplateStore(
        template_path,
        repository=TemplateRepository(database),
    )
    return ServiceConnectionManager(
        repository=ServiceConnectionRepository(database),
        template_store=template_store,
    )
