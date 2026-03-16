from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from app.db.sqlite import database
from app.models.agent import AgentStatus
from app.models.employee import EmployeeCreate
from app.models.run import CompletionSummary, AuditEntry, Blocker, OnboardingRun, RunConnectedService, RunStatus, WelcomeHandoff, utc_now
from app.models.template import ServiceTemplate
from app.repositories.run_repository import RunRepository


TOOL_CONFIG: dict[str, dict[str, str]] = {
    "gsuite": {"name": "Google Workspace", "icon": "🔵"},
    "slack": {"name": "Slack", "icon": "🟣"},
    "github": {"name": "GitHub", "icon": "⚫"},
}

Notifier = Callable[[str, str, dict[str, Any] | None], None]


class _RunCache(dict[str, OnboardingRun]):
    def __init__(self, clear_hook: Callable[[], None] | None = None) -> None:
        super().__init__()
        self._clear_hook = clear_hook

    def clear(self) -> None:
        super().clear()
        if self._clear_hook is not None:
            self._clear_hook()


class RunStore:
    def __init__(self, repository: RunRepository | None = None) -> None:
        self._repository = repository
        self._runs: dict[str, OnboardingRun] = _RunCache(clear_hook=self._clear_persisted_runs)
        self._hitl_events: dict[str, threading.Event] = {}
        self._lock = threading.RLock()
        self._notifier: Notifier | None = None

    def set_notifier(self, notifier: Notifier | None) -> None:
        self._notifier = notifier

    def _notify(self, run_id: str, event: str, payload: dict[str, Any] | None = None) -> None:
        if self._notifier is not None:
            self._notifier(run_id, event, payload)

    def create(
        self,
        employee: EmployeeCreate,
        tools: list[str],
        *,
        connected_services: list[RunConnectedService] | None = None,
        service_templates: list[ServiceTemplate] | None = None,
    ) -> OnboardingRun:
        template_map = {template.slug: template for template in service_templates or []}
        connected_service_map = {service.id: service for service in connected_services or []}
        agents = [
            AgentStatus(
                id=f"{tool}-{index}",
                tool=tool,
                name=(
                    template_map[tool].name
                    if tool in template_map
                    else (
                        connected_service_map[tool].name
                        if tool in connected_service_map
                        else TOOL_CONFIG[tool]["name"]
                    )
                ),
                icon=(
                    template_map[tool].icon
                    if tool in template_map and template_map[tool].icon
                    else (
                        connected_service_map[tool].icon
                        if tool in connected_service_map and connected_service_map[tool].icon
                        else (TOOL_CONFIG[tool]["icon"] if tool in TOOL_CONFIG else "🧩")
                    )
                ),
            )
            for index, tool in enumerate(tools, start=1)
        ]
        run = OnboardingRun(
            employee=employee,
            agents=agents,
            connected_services=connected_services or [],
            service_templates=service_templates or [],
        )
        with self._lock:
            self._save_run(run)
        self._notify(run.id, "run_created", {"runId": run.id})
        return run.model_copy(deep=True)

    def list_all(self) -> list[OnboardingRun]:
        with self._lock:
            runs = [run.model_copy(deep=True) for run in self._list_runs() if run.archived_at is None]
        return sorted(runs, key=lambda run: run.created_at, reverse=True)

    def get(self, run_id: str) -> OnboardingRun | None:
        with self._lock:
            run = self._get_run(run_id)
            return run.model_copy(deep=True) if run else None

    def add_audit(self, run_id: str, entry: AuditEntry) -> None:
        with self._lock:
            run = self._require_run(run_id)
            run.audit_log.append(entry)
            self._save_run(run)
        self._notify(run_id, "audit_log", {"entryId": entry.id})

    def set_status(
        self,
        run_id: str,
        status: RunStatus,
        *,
        duration_seconds: float | None = None,
    ) -> None:
        with self._lock:
            run = self._require_run(run_id)
            run.status = status
            if status in {"complete", "complete_with_errors", "failed"}:
                run.completed_at = utc_now()
                run.duration_seconds = duration_seconds
            self._save_run(run)
        self._notify(run_id, "run_status", {"status": status})

    def set_completion_artifacts(
        self,
        run_id: str,
        *,
        completion_summary: CompletionSummary,
        welcome_handoff: WelcomeHandoff,
    ) -> None:
        with self._lock:
            run = self._require_run(run_id)
            run.completion_summary = completion_summary
            run.welcome_handoff = welcome_handoff
            status = run.status
            self._save_run(run)
        # Reuse the existing run-status event so websocket subscribers refresh
        # without requiring a new frontend event type.
        self._notify(run_id, "run_status", {"status": status})

    def update_agent(
        self,
        run_id: str,
        tool: str,
        *,
        status: str | None = None,
        progress: int | None = None,
        current_step: str | None = None,
        completed_step: str | None = None,
        error: str | None = None,
        duration_seconds: float | None = None,
    ) -> None:
        with self._lock:
            run = self._require_run(run_id)
            agent = next(item for item in run.agents if item.tool == tool)
            if status is not None:
                agent.status = status  # type: ignore[assignment]
                if status == "blocked":
                    run.status = "blocked"
                elif status == "running" and run.status == "blocked":
                    run.status = "running"
            if progress is not None:
                agent.progress = progress
            if current_step is not None:
                agent.current_step = current_step
            if completed_step and completed_step not in agent.completed_steps:
                agent.completed_steps.append(completed_step)
            if error is not None:
                agent.error = error
            if duration_seconds is not None:
                agent.duration_seconds = duration_seconds
            agent.updated_at = utc_now()
            self._save_run(run)
        self._notify(run_id, "agent_update", {"tool": tool})

    def create_blocker(
        self,
        run_id: str,
        *,
        agent_name: str,
        blocker_type: str,
        description: str,
        step: int,
        step_label: str,
        screenshot_url: str | None = None,
    ) -> Blocker:
        blocker = Blocker(
            agent_name=agent_name,
            blocker_type=blocker_type,  # type: ignore[arg-type]
            description=description,
            step=step,
            step_label=step_label,
            screenshot_url=screenshot_url,
        )
        event = threading.Event()
        with self._lock:
            run = self._require_run(run_id)
            run.blockers.append(blocker)
            self._hitl_events[blocker.id] = event
            run.status = "blocked"
            self._save_run(run)
        self._notify(run_id, "blocker_created", {"blockerId": blocker.id})
        return blocker.model_copy(deep=True)

    def resolve_blocker(self, run_id: str, blocker_id: str, resolution: str) -> threading.Event | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                run = self._get_run(run_id)
            if run is None:
                return None
            blocker = next((item for item in run.blockers if item.id == blocker_id), None)
            if blocker is None:
                return None
            blocker.resolved = True
            blocker.resolution = resolution
            event = self._hitl_events.pop(blocker_id, None)

            any_unresolved = any(not item.resolved for item in run.blockers)
            if not any_unresolved and run.status == "blocked":
                run.status = "running"
            self._save_run(run)
        self._notify(run_id, "blocker_resolved", {"blockerId": blocker_id, "resolution": resolution})
        return event

    def get_blocker(self, run_id: str, blocker_id: str) -> Blocker | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                run = self._get_run(run_id)
            if run is None:
                return None
            blocker = next((item for item in run.blockers if item.id == blocker_id), None)
            return blocker.model_copy(deep=True) if blocker else None

    def get_hitl_event(self, blocker_id: str) -> threading.Event | None:
        with self._lock:
            return self._hitl_events.get(blocker_id)

    def archive(self, run_id: str) -> OnboardingRun:
        with self._lock:
            run = self._get_run(run_id)
            if run is None:
                raise ValueError("Run not found")
            if run.status in {"pending", "running"}:
                raise ValueError("Active runs cannot be archived")
            if run.archived_at is None:
                run.archived_at = utc_now()
                entry = AuditEntry(icon="🗂", message="Run archived by operator")
                run.audit_log.append(entry)
                self._save_run(run)
            else:
                entry = None
            archived = run.model_copy(deep=True)
        if entry is not None:
            self._notify(run_id, "audit_log", {"entryId": entry.id})
        self._notify(run_id, "run_status", {"status": archived.status})
        return archived

    def restart(self, run_id: str) -> OnboardingRun:
        with self._lock:
            source = self._get_run(run_id)
            if source is None:
                raise ValueError("Run not found")
            if source.status not in {"complete", "complete_with_errors", "failed"}:
                raise ValueError("Only terminal runs can be restarted")
            employee = source.employee.model_copy(deep=True)
            tools = [agent.tool for agent in source.agents]

        restarted = self.create(
            employee,
            tools,
            connected_services=source.connected_services,
            service_templates=source.service_templates,
        )

        old_entry = AuditEntry(icon="🔁", message=f"Run restarted as {restarted.id}")
        new_entry = AuditEntry(icon="🔁", message=f"Restarted from {run_id}")
        with self._lock:
            source = self._require_run(run_id)
            source.audit_log.append(old_entry)
            self._save_run(source)
            new_run = self._require_run(restarted.id)
            new_run.restart_of_run_id = run_id
            new_run.audit_log.append(new_entry)
            self._save_run(new_run)
            restarted_copy = new_run.model_copy(deep=True)
        self._notify(run_id, "audit_log", {"entryId": old_entry.id})
        self._notify(restarted.id, "audit_log", {"entryId": new_entry.id})
        return restarted_copy


    def _list_runs(self) -> list[OnboardingRun]:
        if self._repository is None:
            return list(self._runs.values())
        runs = self._repository.list_runs()
        self._runs = _RunCache(clear_hook=self._clear_persisted_runs)
        self._runs.update({run.id: run for run in runs})
        return runs

    def _get_run(self, run_id: str) -> OnboardingRun | None:
        run = self._runs.get(run_id)
        if run is not None:
            return run
        if self._repository is None:
            return None
        run = self._repository.get_run(run_id)
        if run is not None:
            self._runs[run.id] = run
        return run

    def _require_run(self, run_id: str) -> OnboardingRun:
        run = self._get_run(run_id)
        if run is None:
            raise KeyError(run_id)
        return run

    def _save_run(self, run: OnboardingRun) -> None:
        self._runs[run.id] = run
        if self._repository is not None:
            self._repository.save_run(run)

    def _clear_persisted_runs(self) -> None:
        if self._repository is not None:
            self._repository.clear_all()


run_store = RunStore(repository=RunRepository(database))
