# Connected Service Nova Onboarding Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Refactor OnboardOS into a connected-service-first Nova Act onboarding hub where HR launches onboarding from one employee form and Nova uses admin-added, authenticated services to provision access.

**Architecture:** Introduce a primary connected-service backend contract, snapshot selected services onto runs, and execute onboarding directly from connected-service prompts plus employee context. Keep the current template/service-connection stack only as temporary compatibility scaffolding while the new path becomes the default UI and runtime flow.

**Tech Stack:** FastAPI, Pydantic, SQLite, React, TanStack Router, TanStack Query, Vitest, pytest, Nova Act

---

### Task 1: Add the primary connected-service backend model and schema

**Files:**
- Create: `backend/app/models/connected_service.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/db/schema.py`
- Modify: `backend/app/db/sqlite.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing test**

```python
from app.models.connected_service import ConnectedService
from app.db.sqlite import SQLiteDatabase


def test_connected_service_schema_initializes(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    database.initialize()

    with database.connect() as db:
        table_names = {
            row["name"]
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

    assert "connected_services" in table_names


def test_connected_service_model_defaults() -> None:
    service = ConnectedService(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    assert service.status == "draft"
    assert service.browser_profile_id is None
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k "schema or defaults"`
Expected: FAIL with import errors or `no such table: connected_services`

**Step 3: Write minimal implementation**

```python
class ConnectedService(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    instruction_prompt: str = Field(min_length=1)
    status: ConnectedServiceStatus = "draft"
    browser_profile_id: str | None = None
    last_verified_at: datetime | None = None
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
```

Add `connected_services` and `connected_service_auth_sessions` tables in `backend/app/db/schema.py`, and ensure `backend/app/db/sqlite.py` can initialize them for both new and existing databases.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k "schema or defaults"`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/models/connected_service.py backend/app/models/__init__.py backend/app/db/schema.py backend/app/db/sqlite.py backend/tests/test_connected_services.py
git commit -m "feat: add connected service backend schema"
```

### Task 2: Add connected-service persistence and lifecycle management

**Files:**
- Create: `backend/app/repositories/connected_service_repository.py`
- Create: `backend/app/services/connected_service_manager.py`
- Modify: `backend/app/models/connected_service.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing test**

```python
def test_connected_service_manager_marks_service_ready_with_profile(tmp_path) -> None:
    manager = build_test_manager(tmp_path)
    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    ready, profile = manager.complete_authentication(created.id, profile_path="/tmp/workos")

    assert ready.status == "ready"
    assert ready.browser_profile_id == profile.id


def test_connected_service_manager_can_mark_reauth_required(tmp_path) -> None:
    manager = build_test_manager(tmp_path)
    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    updated = manager.mark_reauth_required(created.id, last_error="Session expired")

    assert updated.status == "reauth_required"
    assert updated.last_error == "Session expired"
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k "manager or ready or reauth"`
Expected: FAIL with missing repository or manager behavior

**Step 3: Write minimal implementation**

```python
class ConnectedServiceRepository:
    def create_service(self, service: ConnectedService) -> ConnectedService: ...
    def update_service(self, service_id: str, **changes) -> ConnectedService: ...
    def list_services(self) -> list[ConnectedService]: ...
    def get_service(self, service_id: str) -> ConnectedService | None: ...
```

```python
class ConnectedServiceManager:
    def create_service(self, *, name: str, base_url: str, instruction_prompt: str) -> ConnectedService: ...
    def complete_authentication(self, service_id: str, *, profile_path: str | None = None, remote_profile_id: str | None = None) -> tuple[ConnectedService, BrowserProfile]: ...
    def mark_reauth_required(self, service_id: str, *, last_error: str | None = None) -> ConnectedService: ...
```

Reuse `browser_profiles` for the session store instead of inventing a second profile system.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k "manager or ready or reauth"`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/repositories/connected_service_repository.py backend/app/services/connected_service_manager.py backend/app/models/connected_service.py backend/tests/test_connected_services.py
git commit -m "feat: add connected service persistence"
```

### Task 3: Add connected-service auth APIs with fresh retry semantics

**Files:**
- Create: `backend/app/api/connected_services.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/services/connected_service_manager.py`
- Test: `backend/tests/test_connected_services_api.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing test**

```python
async def test_start_auth_creates_fresh_session_when_retrying(client) -> None:
    created = await client.post(
        "/api/connected-services",
        json={
            "name": "WorkOS",
            "base_url": "https://dashboard.workos.com/",
            "instruction_prompt": "Invite the employee and verify access.",
        },
    )

    first = await client.post(f"/api/connected-services/{created.json()['id']}/start-auth")
    second = await client.post(f"/api/connected-services/{created.json()['id']}/start-auth")

    assert first.json()["auth_session"]["id"] != second.json()["auth_session"]["id"]
```

```python
def test_auth_fallback_records_recovery_state(tmp_path, monkeypatch) -> None:
    manager = build_test_manager(tmp_path)
    created = manager.create_service(
        name="WorkOS",
        base_url="https://dashboard.workos.com/",
        instruction_prompt="Invite the employee and verify access.",
    )

    service, session = manager.start_authentication(created.id)

    assert service.status == "auth_required"
    assert session.start_url == "about:blank"
    assert session.last_error is not None
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py tests/test_connected_services_api.py -k "auth or retry"`
Expected: FAIL because `/api/connected-services` does not yet own the auth flow and retries reuse stale state

**Step 3: Write minimal implementation**

```python
@router.post("/connected-services/{service_id}/start-auth", response_model=ConnectedServiceAuthResponse)
async def start_connected_service_auth(service_id: str) -> ConnectedServiceAuthResponse:
    service, auth_session = connected_service_manager.start_authentication(service_id, force_restart=True)
    return ConnectedServiceAuthResponse(service=service, auth_session=auth_session)
```

In `start_authentication(...)`, expire or supersede any stale `pending` or `awaiting_admin` auth session before starting a new browser bootstrap. Preserve the `about:blank` fallback only as an explicit recovery state, not as a silent no-op.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py tests/test_connected_services_api.py -k "auth or retry"`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/api/connected_services.py backend/app/main.py backend/app/services/connected_service_manager.py backend/tests/test_connected_services.py backend/tests/test_connected_services_api.py
git commit -m "feat: add connected service auth api"
```

### Task 4: Replace onboarding contracts with connected-service snapshots

**Files:**
- Modify: `backend/app/models/employee.py`
- Modify: `backend/app/models/run.py`
- Modify: `backend/app/repositories/run_repository.py`
- Modify: `backend/app/core/state.py`
- Modify: `backend/app/api/onboarding.py`
- Test: `backend/tests/test_runtime_preflight.py`
- Test: `backend/tests/test_run_lifecycle_api.py`

**Step 1: Write the failing test**

```python
async def test_create_run_accepts_connected_service_ids_only(client, ready_connected_service) -> None:
    response = await client.post(
        "/api/onboard",
        json={
            "full_name": "Ada Lovelace",
            "email": "ada@example.com",
            "role": "software_engineer",
            "department": "Engineering",
            "start_date": "2026-03-20",
            "manager_name": "Grace Hopper",
            "phone_number": None,
            "tools_requested": [],
            "connected_service_ids": [ready_connected_service.id],
        },
    )

    assert response.status_code == 201
    run = response.json()
    assert run["connected_services"][0]["id"] == ready_connected_service.id
    assert run["connected_services"][0]["instruction_prompt"] != ""
```

```python
async def test_create_run_rejects_non_ready_connected_service(client, draft_connected_service) -> None:
    response = await client.post(
        "/api/onboard",
        json={...,"connected_service_ids": [draft_connected_service.id]},
    )

    assert response.status_code == 422
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_run_lifecycle_api.py`
Expected: FAIL because runs still rely on template/service-connection pairing

**Step 3: Write minimal implementation**

```python
class EmployeeCreate(BaseModel):
    connected_service_ids: list[str] = Field(default_factory=list)
```

```python
class RunConnectedServiceSnapshot(BaseModel):
    id: str
    name: str
    base_url: str
    instruction_prompt: str
    browser_profile_id: str | None
    last_verified_at: datetime | None
```

Persist snapshots on the run and make `/api/onboard` validate ready connected services directly instead of resolving template IDs first.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_run_lifecycle_api.py`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/models/employee.py backend/app/models/run.py backend/app/repositories/run_repository.py backend/app/core/state.py backend/app/api/onboarding.py backend/tests/test_runtime_preflight.py backend/tests/test_run_lifecycle_api.py
git commit -m "feat: onboard with connected service snapshots"
```

### Task 5: Route Nova Act execution through connected-service prompts

**Files:**
- Create: `backend/app/agents/connected_service_runner.py`
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/app/agents/nova_runtime.py`
- Test: `backend/tests/test_connected_service_runner.py`
- Test: `backend/tests/test_onboarding_api_completion.py`

**Step 1: Write the failing test**

```python
def test_connected_service_runner_builds_prompt_from_service_and_employee(monkeypatch, ready_run_snapshot) -> None:
    captured_prompts = []

    monkeypatch.setattr(
        "app.agents.connected_service_runner.act_with_retry",
        lambda _nova, prompt, **_: captured_prompts.append(prompt),
    )

    run_connected_service(run_id="run-1", employee=ready_run_snapshot.employee, connected_service=ready_run_snapshot.connected_services[0])

    prompt = captured_prompts[0]
    assert "Use the authenticated admin session already available in the browser." in prompt
    assert "Ada Lovelace" in prompt
    assert "Invite the employee" in prompt
```

```python
def test_connected_service_runner_uses_saved_profile(monkeypatch, ready_run_snapshot) -> None:
    bootstrap_calls = []

    monkeypatch.setattr(
        "app.agents.connected_service_runner.bootstrap_nova_session",
        lambda *args, **kwargs: bootstrap_calls.append(kwargs) or fake_bootstrap(),
    )

    run_connected_service(...)

    assert bootstrap_calls[0]["user_data_dir"] is not None
    assert bootstrap_calls[0]["starting_page"] == ready_run_snapshot.connected_services[0].base_url
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_service_runner.py`
Expected: FAIL because no connected-service runner exists

**Step 3: Write minimal implementation**

```python
def run_connected_service(run_id: str, employee: EmployeeCreate, connected_service: RunConnectedServiceSnapshot) -> dict:
    bootstrap = bootstrap_nova_session(
        run_id,
        connected_service.id,
        connected_service.name,
        starting_page=connected_service.base_url,
        user_data_dir=resolved_profile_path,
        clone_user_data_dir=True,
        state_guardrail=_guardrail_for(connected_service.base_url),
        headless=settings.NOVA_ACT_HEADLESS,
        nova_act_api_key=nova_act_api_key(),
    )
    ...
    act_with_retry(nova, _connected_service_prompt(employee, connected_service))
```

Update the orchestrator to prefer run-level connected service snapshots over template execution.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_service_runner.py tests/test_onboarding_api_completion.py`
Expected: PASS

**Step 5: Commit**

```bash
git add backend/app/agents/connected_service_runner.py backend/app/agents/orchestrator.py backend/app/agents/nova_runtime.py backend/tests/test_connected_service_runner.py backend/tests/test_onboarding_api_completion.py
git commit -m "feat: execute onboarding from connected services"
```

### Task 6: Rebuild the Connected Services workspace around one simple model

**Files:**
- Modify: `frontend/src/api/types.ts`
- Modify: `frontend/src/api/serviceConnections.ts`
- Modify: `frontend/src/hooks/useServiceConnections.ts`
- Modify: `frontend/src/routes/connections.tsx`
- Modify: `frontend/src/components/connections/ServiceConnectionList.tsx`
- Modify: `frontend/src/components/connections/ServiceConnectionSetup.tsx`
- Test: `frontend/src/routes/-connections.test.tsx`

**Step 1: Write the failing test**

```tsx
it("shows retry auth and open service url recovery actions when auth falls back to a blank page", async () => {
  render(<ConnectionsPage />)

  expect(screen.getByRole("button", { name: /Retry auth/i })).toBeTruthy()
  expect(screen.getByRole("link", { name: /Open service URL/i })).toHaveAttribute(
    "href",
    "https://dashboard.workos.com/",
  )
})
```

```tsx
it("scopes finish setup to the selected service only", async () => {
  render(<ConnectionsPage />)

  expect(screen.getByText(/Selected service:/i)).toHaveTextContent("WorkOS")
  expect(screen.queryByText(/Finish setup for Jira/i)).toBeNull()
})
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx`
Expected: FAIL because the page still uses template-backed creation and global auth session state

**Step 3: Write minimal implementation**

```tsx
type ActiveAuthState = {
  serviceId: string
  authSession: ConnectedServiceAuthSession
} | null
```

Render recovery UI when `authSession.start_url === "about:blank"`:

```tsx
<a href={selectedService.base_url} target="_blank" rel="noreferrer">
  Open service URL
</a>
<Button onClick={() => void onRetryAuth(selectedService.id)}>Retry auth</Button>
```

Remove template creation from this page. Creating a connected service should call the connected-service API directly with `name`, `base_url`, and `instruction_prompt`.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx`
Expected: PASS

**Step 5: Commit**

```bash
git add frontend/src/api/types.ts frontend/src/api/serviceConnections.ts frontend/src/hooks/useServiceConnections.ts frontend/src/routes/connections.tsx frontend/src/components/connections/ServiceConnectionList.tsx frontend/src/components/connections/ServiceConnectionSetup.tsx frontend/src/routes/-connections.test.tsx
git commit -m "feat: simplify connected services workspace"
```

### Task 7: Turn onboarding into an employee-and-services launchpad

**Files:**
- Modify: `frontend/src/api/onboarding.ts`
- Modify: `frontend/src/api/types.ts`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Test: `frontend/src/routes/-onboard.test.tsx`

**Step 1: Write the failing test**

```tsx
it("lists only ready connected services in the launchpad", async () => {
  render(<IntakeForm onCreated={vi.fn()} />)

  expect(screen.getByText("WorkOS")).toBeTruthy()
  expect(screen.queryByText("Draft Jira")).toBeNull()
})
```

```tsx
it("shows employee plus selected service summary before launch", async () => {
  render(<IntakeForm onCreated={vi.fn()} />)

  expect(screen.getByText(/Ada Lovelace/)).toBeTruthy()
  expect(screen.getByText(/Ready services selected: 1/)).toBeTruthy()
  expect(screen.getByText(/Invite the employee/)).toBeTruthy()
})
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/routes/-onboard.test.tsx`
Expected: FAIL because the current launchpad still carries template-readiness concepts and mixed service states

**Step 3: Write minimal implementation**

```tsx
const readyServices = services.filter((service) => service.status === "ready")
```

Update the page copy to:
- `Onboard employee`
- `Ready services`
- `Review and launch`

In the review card, show the selected service prompt previews and one primary CTA:

```tsx
<Button type="submit">Start onboarding</Button>
```

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/routes/-onboard.test.tsx`
Expected: PASS

**Step 5: Commit**

```bash
git add frontend/src/api/onboarding.ts frontend/src/api/types.ts frontend/src/components/onboarding/IntakeForm.tsx frontend/src/components/onboarding/PlanPreview.tsx frontend/src/routes/onboard.tsx frontend/src/components/onboarding/IntakeForm.test.tsx frontend/src/routes/-onboard.test.tsx
git commit -m "feat: rebuild onboarding launchpad"
```

### Task 8: Update the dashboard and history to reflect service-first execution

**Files:**
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/routes/history.tsx`
- Modify: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Modify: `frontend/src/components/dashboard/NovaActivityPanel.tsx`
- Test: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Test: `frontend/src/routes/-history.test.tsx`

**Step 1: Write the failing test**

```tsx
it("shows the active connected service name in the dashboard activity panel", () => {
  render(<DashboardRouteComponent />)

  expect(screen.getByText(/Nova is provisioning access in WorkOS/i)).toBeTruthy()
})
```

```tsx
it("shows service-by-service outcomes in history for connected-service runs", () => {
  render(<HistoryRouteComponent />)

  expect(screen.getByText(/WorkOS/)).toBeTruthy()
  expect(screen.getByText(/complete_with_errors/i)).toBeTruthy()
})
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-focus.test.tsx src/routes/-history.test.tsx`
Expected: FAIL because the dashboard still speaks in template/tool-first language

**Step 3: Write minimal implementation**

Update the visible copy to focus on connected service names and service-by-service execution results. Keep the existing status badges and completion panel, but ensure the dashboard summary and activity text use service-first phrasing.

```tsx
<p>Nova is provisioning access in {activeService.name}</p>
```

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-focus.test.tsx src/routes/-history.test.tsx`
Expected: PASS

**Step 5: Commit**

```bash
git add frontend/src/routes/dashboard.$runId.tsx frontend/src/routes/history.tsx frontend/src/components/dashboard/AgentDetailPanel.tsx frontend/src/components/dashboard/NovaActivityPanel.tsx frontend/src/routes/-dashboard-agent-focus.test.tsx frontend/src/routes/-history.test.tsx
git commit -m "feat: show service-first run execution"
```

### Task 9: De-emphasize the old template editor and document the new default path

**Files:**
- Modify: `frontend/src/routes/services.tsx`
- Modify: `README.md`
- Modify: `FRONTEND_GUIDE.md`
- Modify: `BACKEND_GUIDE.md`
- Test: `frontend/src/routes/-services.test.tsx`

**Step 1: Write the failing test**

```tsx
it("positions the services editor as a legacy or advanced path instead of the primary flow", () => {
  render(<ServicesPage />)

  expect(screen.getByText(/Advanced service templates/i)).toBeTruthy()
})
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx`
Expected: FAIL because `/services` is still presented as the primary admin configuration flow

**Step 3: Write minimal implementation**

Update `/services` copy so it is clearly an advanced or legacy path during migration. Update docs so local setup, demo flow, and product story point first to `Connected Services` and `Onboard Employee`.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx`
Expected: PASS

**Step 5: Commit**

```bash
git add frontend/src/routes/services.tsx frontend/src/routes/-services.test.tsx README.md FRONTEND_GUIDE.md BACKEND_GUIDE.md
git commit -m "docs: make connected services the default path"
```

### Task 10: Run full verification for the connected-service-first flow

**Files:**
- Modify: `docs/submission-notes.md`
- Modify: `README.md`

**Step 1: Run backend verification**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS with the new connected-service tests included

**Step 2: Run frontend verification**

Run: `cd frontend && npm run type-check`
Expected: PASS

Run: `cd frontend && npm run build`
Expected: PASS

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx src/components/onboarding/IntakeForm.test.tsx src/routes/-onboard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-history.test.tsx src/routes/-services.test.tsx`
Expected: PASS

**Step 3: Run one live runtime check**

Run: `cd backend && ../.venv/bin/python scripts/check_live_runtime.py`
Expected: PASS with `nova_act_available`, `nova_act_api_key_set`, and `live_agent_ready` all true

**Step 4: Record verification evidence**

Document:
- exact commands run
- whether a real connected service auth capture was exercised
- any remaining known constraints around site-specific login flows

**Step 5: Commit**

```bash
git add README.md docs/submission-notes.md
git commit -m "chore: verify connected service nova onboarding flow"
```

## Notes

- If this workspace is not currently backed by git, execute the code and verification steps exactly as written and skip the commit commands until the work is moved into a git checkout.
- During implementation, prefer new `connected_service` names in backend and frontend code. Keep compatibility aliases only where they reduce migration risk or avoid breaking existing data immediately.
