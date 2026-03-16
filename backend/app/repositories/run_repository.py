from __future__ import annotations

from collections.abc import Iterable

from app.db.sqlite import SQLiteDatabase
from app.models.agent import AgentStatus
from app.models.run import AuditEntry, Blocker, OnboardingRun, RunConnectedService
from app.models.template import ServiceTemplate


class RunRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database
        self.database.initialize()

    def save_run(self, run: OnboardingRun) -> None:
        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO onboarding_runs (
                    id,
                    status,
                    employee_json,
                    completion_summary_json,
                    welcome_handoff_json,
                    connected_services_json,
                    service_templates_json,
                    restart_of_run_id,
                    archived_at,
                    completed_at,
                    created_at,
                    updated_at,
                    duration_seconds
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = excluded.status,
                    employee_json = excluded.employee_json,
                    completion_summary_json = excluded.completion_summary_json,
                    welcome_handoff_json = excluded.welcome_handoff_json,
                    connected_services_json = excluded.connected_services_json,
                    service_templates_json = excluded.service_templates_json,
                    restart_of_run_id = excluded.restart_of_run_id,
                    archived_at = excluded.archived_at,
                    completed_at = excluded.completed_at,
                    created_at = excluded.created_at,
                    updated_at = excluded.updated_at,
                    duration_seconds = excluded.duration_seconds
                """,
                (
                    run.id,
                    run.status,
                    run.employee.model_dump_json(),
                    run.completion_summary.model_dump_json() if run.completion_summary else None,
                    run.welcome_handoff.model_dump_json() if run.welcome_handoff else None,
                    self._dump_list(run.connected_services),
                    self._dump_list(run.service_templates),
                    run.restart_of_run_id,
                    self._dump_datetime(run.archived_at),
                    self._dump_datetime(run.completed_at),
                    self._dump_datetime(run.created_at),
                    self._dump_datetime(self._updated_at_for_run(run)),
                    run.duration_seconds,
                ),
            )

            connection.execute("DELETE FROM run_agents WHERE run_id = ?", (run.id,))
            connection.execute("DELETE FROM run_blockers WHERE run_id = ?", (run.id,))
            connection.execute("DELETE FROM audit_entries WHERE run_id = ?", (run.id,))
            connection.execute("DELETE FROM run_connected_services WHERE run_id = ?", (run.id,))
            connection.execute("DELETE FROM run_service_templates WHERE run_id = ?", (run.id,))

            connection.executemany(
                """
                INSERT INTO run_agents (
                    id,
                    run_id,
                    sort_order,
                    tool,
                    name,
                    icon,
                    status,
                    progress,
                    current_step,
                    error,
                    completed_steps_json,
                    duration_seconds,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f"{run.id}:{agent.id}",
                        run.id,
                        index,
                        agent.tool,
                        agent.name,
                        agent.icon,
                        agent.status,
                        agent.progress,
                        agent.current_step,
                        agent.error,
                        self._dump_list(agent.completed_steps),
                        agent.duration_seconds,
                        self._dump_datetime(agent.updated_at),
                    )
                    for index, agent in enumerate(run.agents, start=1)
                ],
            )

            connection.executemany(
                """
                INSERT INTO run_blockers (
                    id,
                    run_id,
                    sort_order,
                    agent_name,
                    blocker_type,
                    description,
                    screenshot_url,
                    step,
                    step_label,
                    resolved,
                    resolution,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        blocker.id,
                        run.id,
                        index,
                        blocker.agent_name,
                        blocker.blocker_type,
                        blocker.description,
                        blocker.screenshot_url,
                        blocker.step,
                        blocker.step_label,
                        int(blocker.resolved),
                        blocker.resolution,
                        self._dump_datetime(blocker.created_at),
                    )
                    for index, blocker in enumerate(run.blockers, start=1)
                ],
            )

            connection.executemany(
                """
                INSERT INTO audit_entries (
                    id,
                    run_id,
                    sort_order,
                    agent_tool,
                    icon,
                    message,
                    level,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        entry.id,
                        run.id,
                        index,
                        entry.agent,
                        entry.icon,
                        entry.message,
                        entry.level,
                        self._dump_datetime(entry.timestamp),
                    )
                    for index, entry in enumerate(run.audit_log, start=1)
                ],
            )

            connection.executemany(
                """
                INSERT INTO run_connected_services (
                    id,
                    run_id,
                    sort_order,
                    service_id,
                    service_json
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        f"{run.id}:{service.id}",
                        run.id,
                        index,
                        service.id,
                        service.model_dump_json(),
                    )
                    for index, service in enumerate(run.connected_services, start=1)
                ],
            )

            connection.executemany(
                """
                INSERT INTO run_service_templates (
                    id,
                    run_id,
                    sort_order,
                    template_id,
                    template_json
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        f"{run.id}:{template.id}",
                        run.id,
                        index,
                        template.id,
                        template.model_dump_json(),
                    )
                    for index, template in enumerate(run.service_templates, start=1)
                ],
            )
            connection.commit()

    def get_run(self, run_id: str) -> OnboardingRun | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    status,
                    employee_json,
                    completion_summary_json,
                    welcome_handoff_json,
                    connected_services_json,
                    restart_of_run_id,
                    archived_at,
                    completed_at,
                    created_at,
                    duration_seconds
                FROM onboarding_runs
                WHERE id = ?
                """,
                (run_id,),
            ).fetchone()
            if row is None:
                return None

            agents = [
                AgentStatus.model_validate(
                        {
                        "id": agent_row["id"].split(":", 1)[1] if ":" in agent_row["id"] else agent_row["id"],
                        "tool": agent_row["tool"],
                        "name": agent_row["name"],
                        "icon": agent_row["icon"],
                        "status": agent_row["status"],
                        "progress": agent_row["progress"],
                        "current_step": agent_row["current_step"],
                        "error": agent_row["error"],
                        "completed_steps": self._load_json(agent_row["completed_steps_json"]),
                        "duration_seconds": agent_row["duration_seconds"],
                        "updated_at": agent_row["updated_at"],
                    }
                )
                for agent_row in connection.execute(
                    "SELECT * FROM run_agents WHERE run_id = ? ORDER BY sort_order ASC",
                    (run_id,),
                ).fetchall()
            ]

            blockers = [
                Blocker.model_validate(
                    {
                        "id": blocker_row["id"],
                        "agent_name": blocker_row["agent_name"],
                        "blocker_type": blocker_row["blocker_type"],
                        "description": blocker_row["description"],
                        "screenshot_url": blocker_row["screenshot_url"],
                        "step": blocker_row["step"],
                        "step_label": blocker_row["step_label"],
                        "resolved": bool(blocker_row["resolved"]),
                        "resolution": blocker_row["resolution"],
                        "created_at": blocker_row["created_at"],
                    }
                )
                for blocker_row in connection.execute(
                    "SELECT * FROM run_blockers WHERE run_id = ? ORDER BY sort_order ASC",
                    (run_id,),
                ).fetchall()
            ]

            audit_log = [
                AuditEntry.model_validate(
                    {
                        "id": audit_row["id"],
                        "agent": audit_row["agent_tool"],
                        "icon": audit_row["icon"],
                        "message": audit_row["message"],
                        "level": audit_row["level"],
                        "timestamp": audit_row["created_at"],
                    }
                )
                for audit_row in connection.execute(
                    "SELECT * FROM audit_entries WHERE run_id = ? ORDER BY sort_order ASC",
                    (run_id,),
                ).fetchall()
            ]

            connected_services = [
                RunConnectedService.model_validate_json(service_row["service_json"])
                for service_row in connection.execute(
                    "SELECT service_json FROM run_connected_services WHERE run_id = ? ORDER BY sort_order ASC",
                    (run_id,),
                ).fetchall()
            ]

            if not connected_services:
                connected_services = [
                    RunConnectedService.model_validate(service)
                    for service in self._load_json(row["connected_services_json"]) or []
                ]

            service_templates = [
                ServiceTemplate.model_validate_json(template_row["template_json"])
                for template_row in connection.execute(
                    "SELECT template_json FROM run_service_templates WHERE run_id = ? ORDER BY sort_order ASC",
                    (run_id,),
                ).fetchall()
            ]

        return OnboardingRun.model_validate(
            {
                "id": row["id"],
                "employee": self._load_json(row["employee_json"]),
                "status": row["status"],
                "restart_of_run_id": row["restart_of_run_id"],
                "connected_services": connected_services,
                "service_templates": service_templates,
                "agents": agents,
                "blockers": blockers,
                "audit_log": audit_log,
                "created_at": row["created_at"],
                "archived_at": row["archived_at"],
                "completed_at": row["completed_at"],
                "duration_seconds": row["duration_seconds"],
                "completion_summary": self._load_json(row["completion_summary_json"]),
                "welcome_handoff": self._load_json(row["welcome_handoff_json"]),
            }
        )

    def list_runs(self) -> list[OnboardingRun]:
        with self.database.connect() as connection:
            run_ids = [
                row["id"]
                for row in connection.execute(
                    "SELECT id FROM onboarding_runs ORDER BY created_at DESC"
                ).fetchall()
            ]
        return [run for run_id in run_ids if (run := self.get_run(run_id)) is not None]

    def clear_all(self) -> None:
        with self.database.connect() as connection:
            connection.execute("DELETE FROM onboarding_runs")
            connection.commit()

    @staticmethod
    def _updated_at_for_run(run: OnboardingRun):
        timestamps = [run.created_at]
        if run.completed_at is not None:
            timestamps.append(run.completed_at)
        timestamps.extend(agent.updated_at for agent in run.agents)
        timestamps.extend(blocker.created_at for blocker in run.blockers)
        timestamps.extend(entry.timestamp for entry in run.audit_log)
        return max(timestamps)

    @staticmethod
    def _dump_datetime(value) -> str | None:
        return value.isoformat() if value is not None else None

    @staticmethod
    def _dump_list(values: Iterable) -> str:
        from json import dumps

        payload = [
            value.model_dump(mode="json") if hasattr(value, "model_dump") else value
            for value in values
        ]
        return dumps(payload)

    @staticmethod
    def _load_json(value: str | None):
        from json import loads

        if value is None:
            return None
        return loads(value)
