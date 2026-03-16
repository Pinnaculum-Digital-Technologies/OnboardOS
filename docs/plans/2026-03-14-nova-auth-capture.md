# Nova Auth Capture Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a real Nova-backed admin authentication flow for service connections that captures reusable filesystem browser profiles without asking users for passwords or profile paths.

**Architecture:** Introduce durable connection auth sessions in SQLite, use Nova browser bootstrap to start admin login flows, and finalize captured filesystem-backed browser profiles into ready service connections. Replace the manual frontend setup with a guided create → authenticate → finish workflow.

**Tech Stack:** FastAPI, Pydantic, SQLite, React, TanStack Query, Vitest, Nova Act runtime

---

### Task 1: Add auth-session models and persistence

**Files:**
- Modify: `backend/app/models/service_connection.py`
- Modify: `backend/app/db/sqlite.py`
- Modify: `backend/app/repositories/service_connection_repository.py`
- Test: `backend/tests/test_service_connections.py`

**Step 1: Write the failing test**
- Add a repository/service-level test that creates an auth session, fetches it back, and verifies status + profile directory persistence.

**Step 2: Run test to verify it fails**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py -k auth_session`
Expected: FAIL because auth-session model/repository behavior does not exist.

**Step 3: Write minimal implementation**
- Add `ConnectionAuthSession` model and status type.
- Add `connection_auth_sessions` schema init/migration.
- Add repository create/get/update/list-active helpers.

**Step 4: Run test to verify it passes**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py -k auth_session`
Expected: PASS

### Task 2: Add manager-level auth lifecycle

**Files:**
- Modify: `backend/app/services/service_connection_manager.py`
- Test: `backend/tests/test_service_connections.py`

**Step 1: Write the failing test**
- Add tests for:
  - starting auth creates/updates a session and marks the connection `auth_required`
  - completing auth creates a browser profile and marks the connection `ready`
  - starting auth twice with an active session is rejected or returns the active session

**Step 2: Run test to verify it fails**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py -k 'start_authentication or complete_authentication'`
Expected: FAIL

**Step 3: Write minimal implementation**
- Extend manager methods to create auth sessions, reserve profile directories, and finalize profiles.
- Keep filesystem profile creation small and deterministic.

**Step 4: Run test to verify it passes**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py -k 'start_authentication or complete_authentication'`
Expected: PASS

### Task 3: Upgrade service-connection APIs

**Files:**
- Modify: `backend/app/api/service_connections.py`
- Test: `backend/tests/test_service_connections_api.py`

**Step 1: Write the failing test**
- Add API tests that verify:
  - `start-auth` returns auth session metadata
  - `complete-auth` finalizes a ready connection without manual profile-path UX assumptions

**Step 2: Run test to verify it fails**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections_api.py -k auth`
Expected: FAIL

**Step 3: Write minimal implementation**
- Expand response models to include auth-session metadata.
- Wire endpoints to the new manager behavior.

**Step 4: Run test to verify it passes**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections_api.py -k auth`
Expected: PASS

### Task 4: Wire Nova bootstrap into auth setup

**Files:**
- Modify: `backend/app/agents/nova_runtime.py`
- Modify: `backend/app/services/service_connection_manager.py`
- Test: `backend/tests/test_nova_runtime.py`
- Test: `backend/tests/test_service_connections.py`

**Step 1: Write the failing test**
- Add a focused test that verifies auth setup uses a deterministic filesystem profile directory and non-headless bootstrap options.

**Step 2: Run test to verify it fails**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_nova_runtime.py tests/test_service_connections.py -k auth`
Expected: FAIL

**Step 3: Write minimal implementation**
- Add helper(s) for connection auth profile paths.
- Use `bootstrap_nova_session(...)` for auth setup bootstrap.
- Keep actual auth verification lightweight for v1.

**Step 4: Run test to verify it passes**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_nova_runtime.py tests/test_service_connections.py -k auth`
Expected: PASS

### Task 5: Refactor frontend connection setup UX

**Files:**
- Modify: `frontend/src/api/types.ts`
- Modify: `frontend/src/api/serviceConnections.ts`
- Modify: `frontend/src/hooks/useServiceConnections.ts`
- Modify: `frontend/src/components/connections/ServiceConnectionList.tsx`
- Modify: `frontend/src/components/connections/ServiceConnectionSetup.tsx`
- Modify: `frontend/src/routes/connections.tsx`
- Test: `frontend/src/routes/-connections.test.tsx`

**Step 1: Write the failing test**
- Update route tests to expect the new flow:
  - authenticate CTA
  - finish setup CTA
  - no manual profile-path requirement in normal flow

**Step 2: Run test to verify it fails**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx --pool=threads --maxWorkers=1`
Expected: FAIL

**Step 3: Write minimal implementation**
- Add auth-session response types.
- Update API hooks.
- Replace manual profile-path entry with guided auth copy and actions.

**Step 4: Run test to verify it passes**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx --pool=threads --maxWorkers=1`
Expected: PASS

### Task 6: Verify onboarding compatibility

**Files:**
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx` (only if needed)
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Test: `backend/tests/test_runtime_preflight.py`

**Step 1: Write/adjust failing test**
- Confirm onboarding still blocks missing ready connections and accepts newly authenticated ready connections.

**Step 2: Run test to verify behavior**
Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx --pool=threads --maxWorkers=1`
Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py`
Expected: FAIL only if the auth-session changes broke onboarding assumptions.

**Step 3: Write minimal implementation**
- Make the smallest compatibility updates needed.

**Step 4: Run test to verify it passes**
Repeat the two commands above.
Expected: PASS

### Task 7: Full verification

**Files:**
- No code changes unless a verified regression appears

**Step 1: Run backend suite**
Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS

**Step 2: Run frontend checks**
Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run frontend build**
Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run frontend tests**
Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS
