# Nova-Only Runtime Enforcement Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make OnboardOS launch only fully live Nova Act runs, remove mock/manual escape hatches, and surface runtime/network stalls with explicit backend diagnostics and frontend toasts.

**Architecture:** Narrow the runtime and onboarding contracts to Nova-only execution, reject non-live-ready tool selections before run creation, remove mock agent branches, add `updated_at` freshness tracking plus Nova diagnostic audit events, and surface failures through the existing Sonner toast system.

**Tech Stack:** FastAPI, Pydantic, in-memory run store, React, TanStack Query, TanStack Router, Sonner, Vitest, Pytest

---

### Task 1: Narrow the runtime and onboarding contracts

**Files:**
- Modify: `backend/app/core/config.py`
- Modify: `backend/app/models/runtime.py`
- Modify: `backend/app/models/employee.py`
- Modify: `backend/app/models/run.py`
- Modify: `frontend/src/api/types.ts`
- Test: `backend/tests/test_type_contracts.py`

**Step 1: Write the failing test**

Add assertions that:

```python
assert 'export type AgentExecutionMode = "nova_act"' in content
assert 'export type RuntimeToolMode = "not_ready" | "saved_session" | "live_auth"' in content
assert 'export type ToolId = "gsuite" | "slack" | "github"' in content
assert "custom_service:" not in employee_block
assert "updated_at:" in onboarding_run_block
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest tests/test_type_contracts.py -q`
Expected: FAIL because the frontend and backend contracts still expose `mock`, `custom`, and no `updated_at`.

**Step 3: Write minimal implementation**

- Change `AGENT_EXECUTION_MODE` default/type to Nova-only.
- Narrow `AgentExecutionMode`.
- Replace `RuntimeToolMode.mock_only` with `not_ready`.
- Remove `custom` from `ToolId`.
- Remove `custom_service` from `EmployeeCreate`.
- Add `updated_at` to `OnboardingRun`.
- Mirror all of those changes in `frontend/src/api/types.ts`.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest tests/test_type_contracts.py -q`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 2: Enforce live-readiness before creating a run

**Files:**
- Modify: `backend/app/services/runtime_config.py`
- Modify: `backend/app/api/onboarding.py`
- Modify: `backend/app/agents/orchestrator.py`
- Test: `backend/tests/test_onboarding_api.py` or create `backend/tests/test_runtime_preflight.py`

**Step 1: Write the failing test**

Add API-level tests like:

```python
async def test_create_run_rejects_when_nova_api_key_missing(...):
    response = await client.post("/api/onboard", json=payload)
    assert response.status_code == 422
    assert "NOVA_ACT_API_KEY" in response.json()["detail"]

async def test_create_run_rejects_custom_tool(...):
    response = await client.post("/api/onboard", json=payload)
    assert response.status_code == 422
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest tests/test_runtime_preflight.py -q`
Expected: FAIL because onboarding still creates the run.

**Step 3: Write minimal implementation**

- Add a helper that validates each resolved tool with the live-readiness logic.
- Return `422` from `POST /api/onboard` when any selected tool is not ready.
- Remove `custom` from orchestration defaults and validation paths.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest tests/test_runtime_preflight.py -q`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 3: Remove mock/manual agent execution and add Nova diagnostics

**Files:**
- Modify: `backend/app/agents/nova_runtime.py`
- Modify: `backend/app/agents/gsuite_agent.py`
- Modify: `backend/app/agents/slack_agent.py`
- Modify: `backend/app/agents/github_agent.py`
- Modify: `backend/app/services/audit.py`
- Delete: `backend/app/agents/custom_agent.py`
- Test: `backend/tests/test_orchestrator.py`
- Test: `backend/tests/test_completion_properties.py`
- Test: create `backend/tests/test_live_agent_failures.py`

**Step 1: Write the failing test**

Add tests that prove:

```python
def test_real_agent_runtime_error_is_reported_without_mock_fallback(...):
    result = run_gsuite_agent(run_id, employee)
    assert result["success"] is False
    assert "falling back to mock execution" not in audit_messages

def test_nova_diagnostic_events_are_logged(...):
    assert "Nova session starting" in messages
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest tests/test_live_agent_failures.py -q`
Expected: FAIL because the mock branches and sparse diagnostics still exist.

**Step 3: Write minimal implementation**

- Remove `_run_mock_*` branches and the `custom` agent import/map entry.
- Make the live agents fail explicitly when Nova prerequisites are missing.
- Add audit/server-log instrumentation around `NovaAct(...)`, `act_with_retry(...)`, retries, and classified exceptions.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest tests/test_live_agent_failures.py tests/test_orchestrator.py -q`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 4: Track run freshness with `updated_at`

**Files:**
- Modify: `backend/app/core/state.py`
- Modify: `backend/app/models/run.py`
- Test: `backend/tests/test_state.py`

**Step 1: Write the failing test**

Add a state test like:

```python
def test_updated_at_changes_on_agent_and_audit_mutations():
    initial = run_store.get(run.id).updated_at
    run_store.update_agent(...)
    after_agent = run_store.get(run.id).updated_at
    assert after_agent > initial
```

Repeat for audit, blocker, status, and completion-artifact mutations.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest tests/test_state.py -q`
Expected: FAIL because `updated_at` is not being maintained.

**Step 3: Write minimal implementation**

- Update `RunStore` mutators to refresh `updated_at` whenever run-visible state changes.
- Ensure `get()` and `list_all()` still return deep copies with the new field.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest tests/test_state.py -q`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 5: Make the runtime and intake UI Nova-only

**Files:**
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.tsx`
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.test.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/lib/planning.ts`

**Step 1: Write the failing test**

Add frontend tests that assert:

```tsx
expect(screen.queryByText("Mock only")).toBeNull()
expect(screen.queryByLabelText(/Add custom service/i)).toBeNull()
expect(screen.getByText(/Nova-backed services only/i)).toBeTruthy()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/runtime/RuntimeConfigCard.test.tsx src/components/onboarding/IntakeForm.test.tsx`
Expected: FAIL because the selector and custom-service controls still exist.

**Step 3: Write minimal implementation**

- Remove the execution-mode selector from the runtime card.
- Change copy from mock fallback language to readiness language.
- Remove the manual custom-service intake block.
- Update the plan preview text so it no longer suggests non-Nova/manual work is launchable.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/runtime/RuntimeConfigCard.test.tsx src/components/onboarding/IntakeForm.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 6: Surface API failures and stalled runs with toasts

**Files:**
- Modify: `frontend/src/api/client.ts`
- Modify: `frontend/src/hooks/useOnboardingRun.ts`
- Modify: `frontend/src/hooks/useRuntimeConfig.ts`
- Modify: `frontend/src/hooks/useRunWebSocket.ts`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Test: create `frontend/src/routes/-dashboard-runtime-errors.test.tsx`

**Step 1: Write the failing test**

Add tests that prove:

```tsx
it("shows a toast when the run refresh fails", async () => { ... })
it("shows a warning when an active run stops updating", async () => { ... })
```

Mock `updated_at` timestamps so the run appears stalled.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-runtime-errors.test.tsx`
Expected: FAIL because no toast/stall handling exists.

**Step 3: Write minimal implementation**

- Add axios error normalization for timeout/HTTP failures.
- Add mutation/query error toasts for onboarding and runtime config.
- Add websocket error/close warning handling.
- Add dashboard stall detection keyed off `updated_at` and active statuses, with one toast per stall episode.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-runtime-errors.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 7: Verify the full Nova-only flow

**Files:**
- No production changes expected

**Step 1: Run backend suite**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS

**Step 2: Run frontend targeted tests**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/runtime/RuntimeConfigCard.test.tsx src/components/onboarding/IntakeForm.test.tsx src/routes/-dashboard-runtime-errors.test.tsx src/components/dashboard/AgentCard.test.tsx`
Expected: PASS

**Step 3: Run frontend type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 4: Run frontend build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 5: Manual smoke test**

- Open `/onboard`
- Verify only Nova-backed services are launchable
- Verify invalid runtime setup blocks run creation with a toast
- Start a live-ready run
- Confirm dashboard toasts if polling fails or the run stalls

**Step 6: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.
