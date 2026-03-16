from __future__ import annotations

import sqlite3
from pathlib import Path

from app.core.config import settings
from app.db.schema import SCHEMA_STATEMENTS


class SQLiteDatabase:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            for statement in SCHEMA_STATEMENTS:
                connection.execute(statement)
            self._rebuild_legacy_run_blockers(connection)
            self._rebuild_legacy_audit_entries(connection)
            self._ensure_columns(connection)
            connection.commit()

    def _ensure_columns(self, connection: sqlite3.Connection) -> None:
        self._ensure_column(connection, "onboarding_runs", "completed_at", "TEXT")
        self._ensure_column(connection, "onboarding_runs", "connected_services_json", "TEXT NOT NULL DEFAULT '[]'")
        self._ensure_column(connection, "run_agents", "sort_order", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "run_agents", "duration_seconds", "REAL")
        self._ensure_column(connection, "run_blockers", "sort_order", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "run_blockers", "agent_name", "TEXT NOT NULL DEFAULT ''")
        self._ensure_column(connection, "run_blockers", "blocker_type", "TEXT NOT NULL DEFAULT 'approval'")
        self._ensure_column(connection, "run_blockers", "screenshot_url", "TEXT")
        self._ensure_column(connection, "run_blockers", "step", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "run_blockers", "step_label", "TEXT NOT NULL DEFAULT ''")
        self._ensure_column(connection, "run_blockers", "resolved", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "audit_entries", "sort_order", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "audit_entries", "agent_tool", "TEXT")
        self._ensure_column(connection, "audit_entries", "icon", "TEXT NOT NULL DEFAULT 'ℹ️'")
        self._ensure_column(connection, "audit_entries", "message", "TEXT NOT NULL DEFAULT ''")
        self._ensure_column(connection, "audit_entries", "level", "TEXT NOT NULL DEFAULT 'info'")
        self._ensure_column(connection, "service_templates", "description", "TEXT")
        self._ensure_column(connection, "service_templates", "status", "TEXT NOT NULL DEFAULT 'active'")
        self._ensure_column(connection, "run_service_templates", "sort_order", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "run_connected_services", "sort_order", "INTEGER NOT NULL DEFAULT 0")
        self._ensure_column(connection, "service_connections", "instruction_prompt", "TEXT NOT NULL DEFAULT ''")

    def _rebuild_legacy_run_blockers(self, connection: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(run_blockers)").fetchall()
        }
        legacy_columns = {"agent_tool", "title", "status", "resolved_at"}
        if not columns.intersection(legacy_columns):
            return

        sort_order_source = "sort_order" if "sort_order" in columns else "0"
        agent_name_source = (
            "agent_name"
            if "agent_name" in columns
            else ("agent_tool" if "agent_tool" in columns else "''")
        )
        blocker_type_source = "blocker_type" if "blocker_type" in columns else "'approval'"
        description_source = "description" if "description" in columns else "''"
        screenshot_source = "screenshot_url" if "screenshot_url" in columns else "NULL"
        step_source = "step" if "step" in columns else "0"
        step_label_source = (
            "step_label" if "step_label" in columns else ("title" if "title" in columns else "''")
        )
        resolved_source = (
            "resolved"
            if "resolved" in columns
            else ("CASE WHEN resolved_at IS NOT NULL THEN 1 ELSE 0 END" if "resolved_at" in columns else "0")
        )
        resolution_source = "resolution" if "resolution" in columns else "NULL"
        created_at_source = "created_at" if "created_at" in columns else "CURRENT_TIMESTAMP"

        connection.execute("ALTER TABLE run_blockers RENAME TO run_blockers_legacy")
        connection.execute(
            """
            CREATE TABLE run_blockers (
                id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                sort_order INTEGER NOT NULL,
                agent_name TEXT NOT NULL,
                blocker_type TEXT NOT NULL,
                description TEXT NOT NULL,
                screenshot_url TEXT,
                step INTEGER NOT NULL,
                step_label TEXT NOT NULL,
                resolved INTEGER NOT NULL DEFAULT 0,
                resolution TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            f"""
            INSERT INTO run_blockers (
                id, run_id, sort_order, agent_name, blocker_type, description,
                screenshot_url, step, step_label, resolved, resolution, created_at
            )
            SELECT
                id,
                run_id,
                {sort_order_source},
                {agent_name_source},
                {blocker_type_source},
                {description_source},
                {screenshot_source},
                {step_source},
                {step_label_source},
                {resolved_source},
                {resolution_source},
                {created_at_source}
            FROM run_blockers_legacy
            """
        )
        connection.execute("DROP TABLE run_blockers_legacy")

    def _rebuild_legacy_audit_entries(self, connection: sqlite3.Connection) -> None:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(audit_entries)").fetchall()
        }
        legacy_columns = {"agent_name", "blocker_type", "description", "screenshot_url", "step", "step_label", "resolved", "resolution"}
        if not columns.intersection(legacy_columns):
            return

        message_source = "message" if "message" in columns else ("description" if "description" in columns else "''")
        level_source = "level" if "level" in columns else "'info'"
        icon_source = "icon" if "icon" in columns else "'ℹ️'"
        agent_tool_source = "agent_tool" if "agent_tool" in columns else "NULL"
        sort_order_source = "sort_order" if "sort_order" in columns else "0"
        created_at_source = "created_at" if "created_at" in columns else "CURRENT_TIMESTAMP"

        connection.execute("ALTER TABLE audit_entries RENAME TO audit_entries_legacy")
        connection.execute(
            """
            CREATE TABLE audit_entries (
                id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                sort_order INTEGER NOT NULL,
                agent_tool TEXT,
                icon TEXT NOT NULL,
                message TEXT NOT NULL,
                level TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            f"""
            INSERT INTO audit_entries (id, run_id, sort_order, agent_tool, icon, message, level, created_at)
            SELECT
                id,
                run_id,
                {sort_order_source},
                {agent_tool_source},
                {icon_source},
                {message_source},
                {level_source},
                {created_at_source}
            FROM audit_entries_legacy
            """
        )
        connection.execute("DROP TABLE audit_entries_legacy")

    @staticmethod
    def _ensure_column(
        connection: sqlite3.Connection,
        table_name: str,
        column_name: str,
        column_definition: str,
    ) -> None:
        existing_columns = {
            row["name"]
            for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
        }
        if column_name in existing_columns:
            return
        connection.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
        )


database = SQLiteDatabase(settings.DATABASE_PATH)
