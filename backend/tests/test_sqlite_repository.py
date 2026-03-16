from __future__ import annotations

import sqlite3

from app.core.state import RunStore
from app.models.employee import EmployeeCreate
from app.models.run import AuditEntry
from app.models.template import ServiceTemplate
from app.db.sqlite import SQLiteDatabase
from app.repositories.run_repository import RunRepository


def test_sqlite_database_initializes_required_tables(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")

    database.initialize()

    with sqlite3.connect(database.path) as connection:
        table_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert {
        "audit_entries",
        "browser_profiles",
        "onboarding_runs",
        "run_agents",
        "run_blockers",
        "run_service_templates",
        "service_connections",
        "service_template_fields",
        "service_template_stages",
        "service_templates",
    }.issubset(table_names)


def test_run_store_persists_runs_across_instances(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    database.initialize()
    repository = RunRepository(database)

    first_store = RunStore(repository=repository)
    employee = EmployeeCreate(
        full_name="Ada Lovelace",
        email="ada@example.com",
        role="software_engineer",
        department="Engineering",
        start_date="2026-03-17",
        manager_name="Grace Hopper",
        service_template_ids=["builtin-slack"],
    )
    template = ServiceTemplate(
        id="builtin-slack",
        name="Slack Workspace Onboarding",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
    )

    run = first_store.create(employee, ["slack"], service_templates=[template])
    first_store.add_audit(run.id, AuditEntry(icon="✅", message="Invited employee", agent="slack"))
    blocker = first_store.create_blocker(
        run.id,
        agent_name="Slack Workspace Onboarding",
        blocker_type="approval",
        description="Approve invite",
        step=2,
        step_label="Manager review",
    )
    first_store.resolve_blocker(run.id, blocker.id, "approved")
    first_store.update_agent(run.id, "slack", status="complete", progress=100, completed_step="Invite employee")
    first_store.set_status(run.id, "complete", duration_seconds=12.5)

    second_store = RunStore(repository=repository)
    persisted = second_store.get(run.id)

    assert persisted is not None
    assert persisted.status == "complete"
    assert persisted.duration_seconds == 12.5
    assert persisted.agents[0].status == "complete"
    assert persisted.agents[0].completed_steps == ["Invite employee"]
    assert persisted.blockers[0].resolved is True
    assert persisted.blockers[0].resolution == "approved"
    assert persisted.audit_log[-1].message == "Invited employee"
