from __future__ import annotations

from datetime import datetime

from app.db.sqlite import SQLiteDatabase
from app.models.connected_service import ConnectedService, ConnectedServiceAuthSession, utc_now
from app.models.service_connection import BrowserProfile

_UNSET = object()


class ConnectedServiceRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database
        self.database.initialize()

    def create_service(self, service: ConnectedService) -> ConnectedService:
        with self.database.connect() as db:
            db.execute(
                """
                INSERT INTO connected_services (
                    id,
                    name,
                    base_url,
                    instruction_prompt,
                    status,
                    browser_profile_id,
                    last_verified_at,
                    last_error,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service.id,
                    service.name,
                    service.base_url,
                    service.instruction_prompt,
                    service.status,
                    service.browser_profile_id,
                    self._dump_datetime(service.last_verified_at),
                    service.last_error,
                    service.created_at.isoformat(),
                    service.updated_at.isoformat(),
                ),
            )
            db.commit()
        return service.model_copy(deep=True)

    def update_service(
        self,
        service_id: str,
        *,
        instruction_prompt: str | object = _UNSET,
        status: str | object = _UNSET,
        browser_profile_id: str | None | object = _UNSET,
        last_verified_at: datetime | None | object = _UNSET,
        last_error: str | None | object = _UNSET,
    ) -> ConnectedService:
        existing = self.get_service(service_id)
        if existing is None:
            raise KeyError(service_id)

        updated = existing.model_copy(
            update={
                "instruction_prompt": existing.instruction_prompt if instruction_prompt is _UNSET else instruction_prompt,
                "status": existing.status if status is _UNSET else status,
                "browser_profile_id": existing.browser_profile_id if browser_profile_id is _UNSET else browser_profile_id,
                "last_verified_at": existing.last_verified_at if last_verified_at is _UNSET else last_verified_at,
                "last_error": existing.last_error if last_error is _UNSET else last_error,
                "updated_at": utc_now(),
            }
        )

        with self.database.connect() as db:
            db.execute(
                """
                UPDATE connected_services
                SET instruction_prompt = ?,
                    status = ?,
                    browser_profile_id = ?,
                    last_verified_at = ?,
                    last_error = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    updated.instruction_prompt,
                    updated.status,
                    updated.browser_profile_id,
                    self._dump_datetime(updated.last_verified_at),
                    updated.last_error,
                    updated.updated_at.isoformat(),
                    updated.id,
                ),
            )
            db.commit()
        return updated

    def get_service(self, service_id: str) -> ConnectedService | None:
        with self.database.connect() as db:
            row = db.execute("SELECT * FROM connected_services WHERE id = ?", (service_id,)).fetchone()
        if row is None:
            return None
        return ConnectedService.model_validate(dict(row))

    def list_services(self) -> list[ConnectedService]:
        with self.database.connect() as db:
            rows = db.execute("SELECT * FROM connected_services ORDER BY created_at DESC").fetchall()
        return [ConnectedService.model_validate(dict(row)) for row in rows]

    def delete_service(self, service_id: str) -> None:
        with self.database.connect() as db:
            deleted = db.execute("DELETE FROM connected_services WHERE id = ?", (service_id,))
            db.commit()
        if deleted.rowcount == 0:
            raise KeyError(service_id)

    def create_auth_session(self, session: ConnectedServiceAuthSession) -> ConnectedServiceAuthSession:
        with self.database.connect() as db:
            db.execute(
                """
                INSERT INTO connected_service_auth_sessions (
                    id,
                    service_id,
                    start_url,
                    profile_path,
                    status,
                    last_error,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session.id,
                    session.service_id,
                    session.start_url,
                    session.profile_path,
                    session.status,
                    session.last_error,
                    session.created_at.isoformat(),
                    session.updated_at.isoformat(),
                ),
            )
            db.commit()
        return session.model_copy(deep=True)

    def get_auth_session(self, session_id: str) -> ConnectedServiceAuthSession | None:
        with self.database.connect() as db:
            row = db.execute("SELECT * FROM connected_service_auth_sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            return None
        return ConnectedServiceAuthSession.model_validate(dict(row))

    def get_active_auth_session(self, service_id: str) -> ConnectedServiceAuthSession | None:
        with self.database.connect() as db:
            row = db.execute(
                """
                SELECT * FROM connected_service_auth_sessions
                WHERE service_id = ? AND status IN ('pending', 'awaiting_admin')
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (service_id,),
            ).fetchone()
        if row is None:
            return None
        return ConnectedServiceAuthSession.model_validate(dict(row))

    def update_auth_session(
        self,
        session_id: str,
        *,
        status: str | object = _UNSET,
        profile_path: str | None | object = _UNSET,
        last_error: str | None | object = _UNSET,
    ) -> ConnectedServiceAuthSession:
        existing = self.get_auth_session(session_id)
        if existing is None:
            raise KeyError(session_id)

        updated = existing.model_copy(
            update={
                "status": existing.status if status is _UNSET else status,
                "profile_path": existing.profile_path if profile_path is _UNSET else profile_path,
                "last_error": existing.last_error if last_error is _UNSET else last_error,
                "updated_at": utc_now(),
            }
        )

        with self.database.connect() as db:
            db.execute(
                """
                UPDATE connected_service_auth_sessions
                SET profile_path = ?,
                    status = ?,
                    last_error = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    updated.profile_path,
                    updated.status,
                    updated.last_error,
                    updated.updated_at.isoformat(),
                    updated.id,
                ),
            )
            db.commit()
        return updated

    def save_browser_profile(self, profile: BrowserProfile) -> BrowserProfile:
        with self.database.connect() as db:
            db.execute(
                """
                INSERT INTO browser_profiles (
                    id,
                    provider,
                    profile_path,
                    remote_profile_id,
                    status,
                    last_verified_at,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    provider = excluded.provider,
                    profile_path = excluded.profile_path,
                    remote_profile_id = excluded.remote_profile_id,
                    status = excluded.status,
                    last_verified_at = excluded.last_verified_at,
                    created_at = excluded.created_at,
                    updated_at = excluded.updated_at
                """,
                (
                    profile.id,
                    profile.provider,
                    profile.profile_path,
                    profile.remote_profile_id,
                    profile.status,
                    self._dump_datetime(profile.last_verified_at),
                    profile.created_at.isoformat(),
                    profile.updated_at.isoformat(),
                ),
            )
            db.commit()
        return profile.model_copy(deep=True)

    def get_browser_profile(self, profile_id: str) -> BrowserProfile | None:
        with self.database.connect() as db:
            row = db.execute("SELECT * FROM browser_profiles WHERE id = ?", (profile_id,)).fetchone()
        if row is None:
            return None
        return BrowserProfile.model_validate(dict(row))

    @staticmethod
    def _dump_datetime(value: datetime | None) -> str | None:
        return value.isoformat() if value is not None else None
