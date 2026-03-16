from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.db.sqlite import SQLiteDatabase
from app.agents.nova_runtime import NovaBootstrapResult, bootstrap_nova_session, nova_act_api_key
from app.models.connected_service import ConnectedService, ConnectedServiceAuthSession, utc_now
from app.models.service_connection import BrowserProfile
from app.repositories.connected_service_repository import ConnectedServiceRepository
from app.services.persistent_service_browser_manager import (
    PersistentServiceBrowserManager,
    build_persistent_service_browser_manager,
)
from app.services.session_verification import saved_session_reauth_message


@dataclass(frozen=True)
class SessionVerificationResult:
    ok: bool
    error: str | None = None
    reauth_required: bool = False


class ConnectedServiceVerificationError(RuntimeError):
    def __init__(self, message: str, *, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class ConnectedServiceManager:
    def __init__(
        self,
        repository: ConnectedServiceRepository,
        browser_manager: PersistentServiceBrowserManager | None = None,
    ) -> None:
        self.repository = repository
        self.browser_manager = browser_manager or build_persistent_service_browser_manager()

    def create_service(
        self,
        *,
        name: str,
        base_url: str,
        instruction_prompt: str,
    ) -> ConnectedService:
        return self.repository.create_service(
            ConnectedService(
                name=name,
                base_url=base_url,
                instruction_prompt=instruction_prompt,
            )
        )

    def start_authentication(
        self,
        service_id: str,
        *,
        force_restart: bool = False,
    ) -> tuple[ConnectedService, ConnectedServiceAuthSession]:
        active_session = self.repository.get_active_auth_session(service_id)
        if active_session is not None and not force_restart:
            service = self.repository.update_service(service_id, status="auth_required", last_error=None)
            return service, active_session
        if active_session is not None and force_restart:
            self.repository.update_auth_session(
                active_session.id,
                status="expired",
                last_error="Superseded by a new authentication attempt.",
            )
            self.browser_manager.close_browser(service_id)

        service = self.repository.get_service(service_id)
        if service is None:
            raise KeyError(service_id)

        profile_path = self._auth_profile_path(service)
        os.makedirs(profile_path, exist_ok=True)
        try:
            browser = self.browser_manager.ensure_browser(
                service.id,
                profile_path,
                service.base_url,
                force_restart=force_restart,
                headless=False,
            )
        except Exception as exc:
            failed_service = self.repository.update_service(
                service_id,
                status="failed",
                last_error=str(exc) or "Authentication bootstrap failed",
            )
            failed_session = self.repository.create_auth_session(
                ConnectedServiceAuthSession(
                    service_id=service.id,
                    start_url=service.base_url,
                    profile_path=profile_path,
                    status="failed",
                    last_error=str(exc),
                )
            )
            return failed_service, failed_session

        session = self.repository.create_auth_session(
            ConnectedServiceAuthSession(
                service_id=service.id,
                start_url=service.base_url,
                profile_path=browser.profile_path,
                status="awaiting_admin",
                last_error=None,
            )
        )
        updated_service = self.repository.update_service(service_id, status="auth_required", last_error=None)
        return updated_service, session

    def complete_authentication(
        self,
        service_id: str,
        *,
        profile_path: str | None = None,
        remote_profile_id: str | None = None,
    ) -> tuple[ConnectedService, BrowserProfile]:
        service = self.repository.get_service(service_id)
        if service is None:
            raise KeyError(service_id)

        active_session = self.repository.get_active_auth_session(service_id)
        if active_session is None and profile_path is None:
            if service.browser_profile_id is not None:
                existing_profile = self.repository.get_browser_profile(service.browser_profile_id)
                if existing_profile is not None:
                    return service, existing_profile
            raise KeyError(service_id)

        resolved_profile_path = profile_path or (active_session.profile_path if active_session is not None else None)
        if resolved_profile_path is not None:
            os.makedirs(resolved_profile_path, exist_ok=True)

        browser = self.browser_manager.ensure_browser(
            service.id,
            resolved_profile_path or self._auth_profile_path(service),
            service.base_url,
            force_restart=False,
            headless=False,
        )
        verification = self._verify_saved_session(service, browser.ws_url)
        if not verification.ok:
            if active_session is not None:
                self.repository.update_auth_session(
                    active_session.id,
                    status="failed",
                    profile_path=resolved_profile_path,
                    last_error=verification.error,
                )
            updated_service = self.repository.update_service(
                service_id,
                status="reauth_required" if verification.reauth_required else "failed",
                last_error=verification.error,
            )
            raise ConnectedServiceVerificationError(
                verification.error or f"{updated_service.name} session verification failed",
                status_code=409 if verification.reauth_required else 502,
            )

        profile = self.repository.save_browser_profile(
            BrowserProfile(
                provider="filesystem" if resolved_profile_path else "agentcore",
                profile_path=browser.profile_path,
                remote_profile_id=remote_profile_id,
                status="ready",
                last_verified_at=utc_now(),
            )
        )
        updated = self.repository.update_service(
            service_id,
            status="ready",
            browser_profile_id=profile.id,
            last_verified_at=profile.last_verified_at,
            last_error=None,
        )
        if active_session is not None:
            self.repository.update_auth_session(
                active_session.id,
                status="captured",
                profile_path=resolved_profile_path,
                last_error=None,
            )
        return updated, profile

    def mark_reauth_required(self, service_id: str, *, last_error: str | None = None) -> ConnectedService:
        return self.repository.update_service(service_id, status="reauth_required", last_error=last_error)

    def delete_service(self, service_id: str) -> None:
        if self.repository.get_service(service_id) is None:
            raise KeyError(service_id)
        self.browser_manager.close_browser(service_id)
        self.repository.delete_service(service_id)

    def get_service(self, service_id: str) -> ConnectedService | None:
        return self.repository.get_service(service_id)

    def get_browser_profile(self, profile_id: str) -> BrowserProfile | None:
        return self.repository.get_browser_profile(profile_id)

    def list_services(self) -> list[ConnectedService]:
        return self.repository.list_services()

    def _auth_profile_path(self, service: ConnectedService) -> str:
        root = Path(settings.SESSIONS_DIR) / "connected-services" / service.id
        return str(root / "auth-profile")

    def _verify_saved_session(self, service: ConnectedService, cdp_endpoint_url: str) -> SessionVerificationResult:
        if not cdp_endpoint_url:
            return SessionVerificationResult(ok=False, error=f"{service.name} session verification could not attach to the browser")

        ready_event = threading.Event()
        verification_holder: dict[str, SessionVerificationResult | None] = {"result": None}

        def _runner() -> None:
            bootstrap = bootstrap_nova_session(
                run_id=f"connected-service-verify:{service.id}",
                tool=f"connected-service-verify:{service.id}",
                label=service.name,
                starting_page=service.base_url,
                cdp_endpoint_url=cdp_endpoint_url,
                cdp_use_existing_page=True,
                headless=False,
                nova_act_api_key=nova_act_api_key(),
            )
            try:
                if not bootstrap.ok or bootstrap.nova is None or bootstrap.close is None:
                    verification_holder["result"] = SessionVerificationResult(
                        ok=False,
                        error=bootstrap.error or f"{service.name} session verification failed",
                    )
                    return

                reauth_message = saved_session_reauth_message(bootstrap.nova)
                if reauth_message is not None:
                    verification_holder["result"] = SessionVerificationResult(
                        ok=False,
                        error=reauth_message,
                        reauth_required=True,
                    )
                    return

                verification_holder["result"] = SessionVerificationResult(ok=True)
            finally:
                if bootstrap.ok and bootstrap.close is not None:
                    bootstrap.close()
                ready_event.set()

        thread = threading.Thread(
            target=_runner,
            name=f"connected-service-verify-{service.id}",
            daemon=True,
        )
        thread.start()
        ready_event.wait(timeout=settings.NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS + 5)
        if verification_holder["result"] is None:
            return SessionVerificationResult(
                ok=False,
                error=f"{service.name} saved session verification timed out",
            )
        return verification_holder["result"]


def build_connected_service_manager() -> ConnectedServiceManager:
    database = SQLiteDatabase(settings.DATABASE_PATH)
    return ConnectedServiceManager(
        repository=ConnectedServiceRepository(database),
        browser_manager=build_persistent_service_browser_manager(),
    )
