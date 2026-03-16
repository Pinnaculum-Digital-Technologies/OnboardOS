# Run Archive And Restart Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add production-safe workflow lifecycle actions so operators can archive old runs and restart terminal runs as fresh onboarding workflows.

**Architecture:** Keep the current in-memory run store and onboarding API shape. Extend the run model with archival and restart lineage metadata, add archive/restart store and API operations, and expose shared lifecycle actions in history and dashboard that mutate through the existing React Query cache flow.

**Tech Stack:** FastAPI, Pydantic, Python, React, TanStack Router, TanStack Query, Sonner, Vitest, Pytest

---

### Task 1: Extend the run contract for archival and restart lineage

**Files:**
- Modify: `backend/app/models/run.py`
- Modify: `frontend/src/api/types.ts`
- Modify: `backend/tests/test_type_contracts.py`

**Step 1: Write the failing test**

Extend the backend type-contract test to expect:

```python
run_block = _interface_block(content, "OnboardingRun")
assert "archived_at: string | null" in run_block
assert "restart_of_run_id: string | null" in run_block
```

**Step 2: Run test to verify it fails**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_type_contracts.py -q
```

Expected: FAIL because the run contract does not include the new fields yet.

**Step 3: Write minimal implementation**

- Add `archived_at: datetime | None = None` to `OnboardingRun` in `backend/app/models/run.py`
- Add `restart_of_run_id: str | None = None` to `OnboardingRun` in `backend/app/models/run.py`
- Mirror both fields in `frontend/src/api/types.ts`

**Step 4: Run test to verify it passes**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_type_contracts.py -q
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 2: Add archive and restart behavior to the run store

**Files:**
- Modify: `backend/app/core/state.py`
- Modify: `backend/tests/test_state.py`

**Step 1: Write the failing tests**

Add store tests that lock the behavior:

```python
def test_archive_run_hides_run_from_list_but_keeps_detail_access() -> None:
    run = run_store.create(employee_fixture(), ["gsuite"])
    run_store.set_status(run.id, "failed")

    archived = run_store.archive(run.id)

    assert archived.archived_at is not None
    assert all(item.id != run.id for item in run_store.list_all())
    assert run_store.get(run.id) is not None
```

```python
def test_restart_run_clones_employee_and_tools_for_terminal_run() -> None:
    run = run_store.create(employee_fixture(), ["gsuite", "slack"])
    run_store.set_status(run.id, "failed")

    restarted = run_store.restart(run.id)

    assert restarted.id != run.id
    assert restarted.employee == run.employee
    assert [agent.tool for agent in restarted.agents] == ["gsuite", "slack"]
    assert restarted.restart_of_run_id == run.id
```

```python
def test_restart_run_rejects_non_terminal_status() -> None:
    run = run_store.create(employee_fixture(), ["gsuite"])

    with pytest.raises(ValueError, match="Only terminal runs can be restarted"):
        run_store.restart(run.id)
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_state.py -q
```

Expected: FAIL because the store does not yet implement archive or restart.

**Step 3: Write minimal implementation**

- Add `archive(run_id: str) -> OnboardingRun` to `RunStore`
- Add `restart(run_id: str) -> OnboardingRun` to `RunStore`
- Filter archived runs out of `list_all()`
- Keep `get(run_id)` returning archived runs
- Add audit entries inside the store operations for archive and lineage events
- Reject invalid statuses with `ValueError`

**Step 4: Run tests to verify they pass**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_state.py -q
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 3: Add archive and restart API endpoints

**Files:**
- Modify: `backend/app/api/onboarding.py`
- Create: `backend/tests/test_run_lifecycle_api.py`

**Step 1: Write the failing tests**

Create API tests that lock endpoint semantics:

```python
@pytest.mark.anyio
async def test_archive_endpoint_returns_204_and_removes_run_from_list() -> None:
    ...
    response = await client.post(f"/api/runs/{run_id}/archive")
    assert response.status_code == 204
```

```python
@pytest.mark.anyio
async def test_restart_endpoint_returns_new_run_and_preserves_lineage() -> None:
    ...
    response = await client.post(f"/api/runs/{run_id}/restart")
    assert response.status_code == 200
    assert response.json()["restart_of_run_id"] == run_id
```

```python
@pytest.mark.anyio
async def test_restart_endpoint_rejects_running_run() -> None:
    ...
    assert response.status_code == 400
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_run_lifecycle_api.py -q
```

Expected: FAIL because the endpoints do not exist yet.

**Step 3: Write minimal implementation**

- Add `POST /runs/{run_id}/archive` in `backend/app/api/onboarding.py`
- Add `POST /runs/{run_id}/restart` in `backend/app/api/onboarding.py`
- Map `ValueError` from the store to `HTTPException(status_code=400, ...)`
- For restart, call `start_onboarding_run` through `BackgroundTasks` with the cloned employee snapshot and tool list

**Step 4: Run tests to verify they pass**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_run_lifecycle_api.py -q
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 4: Add frontend API methods and shared lifecycle action hooks

**Files:**
- Modify: `frontend/src/api/onboarding.ts`
- Modify: `frontend/src/hooks/useOnboardingRun.ts`
- Create: `frontend/src/components/dashboard/RunLifecycleActions.tsx`
- Create: `frontend/src/components/dashboard/RunLifecycleActions.test.tsx`

**Step 1: Write the failing test**

Create a component test that locks the action contract:

```tsx
expect(screen.getByRole("button", { name: /restart run/i })).toBeTruthy()
expect(screen.getByRole("button", { name: /archive run/i })).toBeTruthy()
expect(screen.queryByRole("button", { name: /restart run/i })).toBeNull()  // for running runs
```

Add mutation expectations using mocked hooks:

```tsx
fireEvent.click(screen.getByRole("button", { name: /archive run/i }))
expect(mockArchive).toHaveBeenCalled()
```

**Step 2: Run test to verify it fails**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/RunLifecycleActions.test.tsx
```

Expected: FAIL because no lifecycle action component or API methods exist yet.

**Step 3: Write minimal implementation**

- Add `archiveRun(runId: string)` and `restartRun(runId: string)` to `frontend/src/api/onboarding.ts`
- Add `useArchiveRun()` and `useRestartRun()` to `frontend/src/hooks/useOnboardingRun.ts`
- Invalidate `["runs", "list"]` and relevant run queries on success
- Create `RunLifecycleActions.tsx` that:
  - shows allowed actions by status
  - confirms before firing
  - emits toast feedback

**Step 4: Run test to verify it passes**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/RunLifecycleActions.test.tsx
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 5: Add history and dashboard lifecycle actions

**Files:**
- Modify: `frontend/src/routes/history.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Create: `frontend/src/routes/-history-lifecycle.test.tsx`
- Create: `frontend/src/routes/-dashboard-run-actions.test.tsx`

**Step 1: Write the failing tests**

Create route tests that lock the operator flow:

```tsx
expect(screen.getByRole("button", { name: /restart run/i })).toBeTruthy()
expect(screen.getByRole("button", { name: /archive run/i })).toBeTruthy()
```

For restart:

```tsx
fireEvent.click(screen.getByRole("button", { name: /restart run/i }))
expect(mockNavigate).toHaveBeenCalledWith({ to: "/dashboard/$runId", params: { runId: "new-run-id" } })
```

For archive on dashboard:

```tsx
fireEvent.click(screen.getByRole("button", { name: /archive run/i }))
expect(mockNavigate).toHaveBeenCalledWith({ to: "/history" })
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-history-lifecycle.test.tsx src/routes/-dashboard-run-actions.test.tsx
```

Expected: FAIL because the routes do not render or wire these actions yet.

**Step 3: Write minimal implementation**

- Render `RunLifecycleActions` in `history.tsx` for each eligible run row
- Render `RunLifecycleActions` in the dashboard header for the current run
- On restart success, navigate to the returned run id
- On archive success:
  - invalidate history
  - redirect from dashboard to `/history`

**Step 4: Run tests to verify they pass**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-history-lifecycle.test.tsx src/routes/-dashboard-run-actions.test.tsx
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 6: Full verification

**Files:**
- No production changes expected

**Step 1: Run backend verification**

Run:

```bash
cd backend && ../.venv/bin/pytest -q
```

Expected: PASS

**Step 2: Run frontend verification**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/RunLifecycleActions.test.tsx src/routes/-history-lifecycle.test.tsx src/routes/-dashboard-run-actions.test.tsx src/routes/-history.test.tsx src/routes/-dashboard-priority.test.tsx src/routes/-dashboard-agent-focus.test.tsx
```

Expected: PASS

**Step 3: Run frontend type-check**

Run:

```bash
cd frontend && npm run type-check
```

Expected: PASS

**Step 4: Run frontend build**

Run:

```bash
cd frontend && npm run build
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.
