import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.services.completion import finalize_run_completion

@pytest.fixture
def terminal_run():
    run_store._runs.clear()
    run_store._hitl_events.clear()
    employee = EmployeeCreate(
        full_name="Api User",
        email="api@example.com",
        role="sales",
        department="Sales",
        start_date="2026-03-20",
        manager_name="Api Boss",
        phone_number="+15550101",
    )
    
    run = run_store.create(employee, ["gsuite", "slack"])
    run_store.update_agent(run.id, "gsuite", status="complete")
    run_store.update_agent(run.id, "slack", status="complete")
    run_store.set_status(run.id, "complete", duration_seconds=10.0)

    current = run_store.get(run.id)
    from app.core.config import settings
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(settings, "APP_ENV", "development")
        summary, handoff = finalize_run_completion(current)

    run_store.set_completion_artifacts(run.id, completion_summary=summary, welcome_handoff=handoff)
    return run.id

@pytest.mark.anyio
async def test_completion_artifacts_in_list_api(terminal_run):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/runs")
        assert response.status_code == 200
        data = response.json()
        
        run_data = next((r for r in data if r["id"] == terminal_run), None)
        assert run_data is not None
        assert run_data["completion_summary"] is not None
        assert run_data["completion_summary"]["terminal_status"] == "complete"
        assert run_data["welcome_handoff"] is not None
        assert run_data["welcome_handoff"]["status"] == "mocked"
        assert run_data["agents"][0]["updated_at"]

@pytest.mark.anyio
async def test_completion_artifacts_in_detail_api(terminal_run):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/runs/{terminal_run}")
        assert response.status_code == 200
        data = response.json()
        
        assert data["completion_summary"] is not None
        assert data["completion_summary"]["terminal_status"] == "complete"
        assert data["welcome_handoff"] is not None
        assert data["welcome_handoff"]["status"] == "mocked"
        assert data["agents"][0]["updated_at"]


@pytest.mark.anyio
async def test_completion_artifacts_match_between_list_and_detail_api(terminal_run):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        list_response = await client.get("/api/runs")
        detail_response = await client.get(f"/api/runs/{terminal_run}")

    assert list_response.status_code == 200
    assert detail_response.status_code == 200

    list_run = next(run for run in list_response.json() if run["id"] == terminal_run)
    detail_run = detail_response.json()

    assert list_run["completion_summary"] == detail_run["completion_summary"]
    assert list_run["welcome_handoff"] == detail_run["welcome_handoff"]
    assert list_run["agents"] == detail_run["agents"]
