from __future__ import annotations

from datetime import datetime

from app.db.sqlite import SQLiteDatabase
from app.models.service_connection import BrowserProfile, ConnectionAuthSession, ServiceConnection, utc_now


class ServiceConnectionRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database
        self.database.initialize()

    def create_connection(self, connection: ServiceConnection) -> ServiceConnection:
        with self.database.connect() as db:
            db.execute(
                """
                INSERT INTO service_connections (
                    id,
                    template_id,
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
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    connection.id,
                    connection.template_id,
                    connection.name,
                    connection.base_url,
                    connection.instruction_prompt,
                    connection.status,
                    connection.browser_profile_id,
                    self._dump_datetime(connection.last_verified_at),
                    connection.last_error,
                    connection.created_at.isoformat(),
                    connection.updated_at.isoformat(),
                ),
            )
            db.commit()
        return connection.model_copy(deep=True)

    def update_connection(
        self,
        connection_id: str,
        *,
        instruction_prompt: str | None = None,
        status: str | None = None,
        browser_profile_id: str | None = None,
        last_verified_at: datetime | None = None,
        last_error: str | None = None,
    ) -> ServiceConnection:
        existing = self.get_connection(connection_id)
        if existing is None:
            raise KeyError(connection_id)

        updated = existing.model_copy(
            update={
                "status": status if status is not None else existing.status,
                "instruction_prompt": instruction_prompt if instruction_prompt is not None else existing.instruction_prompt,
                "browser_profile_id": browser_profile_id if browser_profile_id is not None else existing.browser_profile_id,
                "last_verified_at": last_verified_at if last_verified_at is not None else existing.last_verified_at,
                "last_error": last_error if last_error is not None else existing.last_error,
                "updated_at": utc_now(),
            }
        )

        with self.database.connect() as db:
            db.execute(
                """
                UPDATE service_connections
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

    def get_connection(self, connection_id: str) -> ServiceConnection | None:
        with self.database.connect() as db:
            row = db.execute(
                "SELECT * FROM service_connections WHERE id = ?",
                (connection_id,),
            ).fetchone()
        if row is None:
            return None
        return ServiceConnection.model_validate(dict(row))

    def list_connections(self) -> list[ServiceConnection]:
        with self.database.connect() as db:
            rows = db.execute(
                "SELECT * FROM service_connections ORDER BY created_at DESC"
            ).fetchall()
        return [ServiceConnection.model_validate(dict(row)) for row in rows]

    def create_auth_session(self, session: ConnectionAuthSession) -> ConnectionAuthSession:
        with self.database.connect() as db:
            db.execute(
                """
                INSERT INTO connection_auth_sessions (
                    id,
                    connection_id,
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
                    session.connection_id,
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

    def get_auth_session(self, session_id: str) -> ConnectionAuthSession | None:
        with self.database.connect() as db:
            row = db.execute(
                "SELECT * FROM connection_auth_sessions WHERE id = ?",
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        return ConnectionAuthSession.model_validate(dict(row))

    def get_active_auth_session(self, connection_id: str) -> ConnectionAuthSession | None:
        with self.database.connect() as db:
            row = db.execute(
                """
                SELECT * FROM connection_auth_sessions
                WHERE connection_id = ? AND status IN ('pending', 'awaiting_admin')
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (connection_id,),
            ).fetchone()
        if row is None:
            return None
        return ConnectionAuthSession.model_validate(dict(row))

    def update_auth_session(
        self,
        session_id: str,
        *,
        status: str | None = None,
        profile_path: str | None = None,
        last_error: str | None = None,
    ) -> ConnectionAuthSession:
        existing = self.get_auth_session(session_id)
        if existing is None:
            raise KeyError(session_id)

        updated = existing.model_copy(
            update={
                "status": status if status is not None else existing.status,
                "profile_path": profile_path if profile_path is not None else existing.profile_path,
                "last_error": last_error if last_error is not None else existing.last_error,
                "updated_at": utc_now(),
            }
        )

        with self.database.connect() as db:
            db.execute(
                """
                UPDATE connection_auth_sessions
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
            row = db.execute(
                "SELECT * FROM browser_profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
        if row is None:
            return None
        return BrowserProfile.model_validate(dict(row))

    @staticmethod
    def _dump_datetime(value: datetime | None) -> str | None:
        return value.isoformat() if value is not None else None
