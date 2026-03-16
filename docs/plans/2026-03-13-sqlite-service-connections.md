# SQLite + Service Connections Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace in-memory run storage with SQLite and introduce durable service connections backed by reusable authenticated browser profile references.

**Architecture:** Add a repository-backed persistence layer for runs, templates, blockers, audits, and service connections. Keep actual authenticated browser profile state outside SQLite while persisting profile metadata and connection readiness inside SQLite. Phase the work so durability lands before the full service-auth setup flow is enforced.

**Tech Stack:** Python, FastAPI, Pydantic, SQLite, pytest, React, TypeScript, TanStack Query/Router.

---

### Task 1: Add SQLite database foundation and repository wiring

**Files:**
- Create: `backend/app/db/schema.py`
- Create: `backend/app/db/sqlite.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/core/config.py`
- Test: `backend/tests/test_sqlite_repository.py`

**Step 1: Write the failing test**

Add a test that creates a temporary SQLite database, initializes the schema, and verifies the repository can open a connection and create the required tables.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_sqlite_repository.py -k initializes`
Expected: FAIL because the SQLite repository layer does not exist yet.

**Step 3: Write minimal implementation**

Create a SQLite helper and schema initializer with app-configurable database path. Wire initialization into backend startup.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_sqlite_repository.py -k initializes`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 2: Persist runs, blockers, and audit entries in SQLite

**Files:**
- Modify: `backend/app/core/state.py`
- Create: `backend/app/repositories/run_repository.py`
- Modify: `backend/app/models/run.py`
- Modify: `backend/app/models/agent.py`
- Test: `backend/tests/test_state.py`
- Test: `backend/tests/test_sqlite_repository.py`

**Step 1: Write the failing test**

Add tests that prove a created run, its agents, blockers, and audit entries survive a fresh store/repository instance pointed at the same SQLite file.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_state.py tests/test_sqlite_repository.py -k persistence`
Expected: FAIL because state is currently in-memory only.

**Step 3: Write minimal implementation**

Refactor `RunStore` to use a repository-backed persistence path for create/get/list/update operations while preserving the current notifier contract.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_state.py tests/test_sqlite_repository.py -k persistence`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 3: Persist service templates in SQLite instead of JSON-only storage

**Files:**
- Modify: `backend/app/services/template_store.py`
- Modify: `backend/app/services/template_library.py`
- Modify: `backend/data/service_templates.json`
- Create: `backend/app/repositories/template_repository.py`
- Test: `backend/tests/test_template_store.py`
- Test: `backend/tests/test_templates_api.py`

**Step 1: Write the failing test**

Add tests that seed built-in templates into SQLite and verify custom template create/update/clone behavior persists across store instances.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py -k sqlite`
Expected: FAIL because templates are still sourced from the JSON-backed in-memory store.

**Step 3: Write minimal implementation**

Move template persistence to a repository-backed store while preserving current API behavior and built-in seed loading on first initialization.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py -k sqlite`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 4: Add browser profile metadata and service connection models

**Files:**
- Modify: `backend/app/models/template.py`
- Create: `backend/app/models/service_connection.py`
- Create: `backend/app/repositories/service_connection_repository.py`
- Test: `backend/tests/test_service_connections.py`

**Step 1: Write the failing test**

Add tests for creating a draft service connection, attaching a browser profile metadata record, and transitioning the connection to `ready`.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py`
Expected: FAIL because service connection and browser profile models do not exist yet.

**Step 3: Write minimal implementation**

Add Pydantic models and a repository for `service_connections` and `browser_profiles`, with durable metadata persistence in SQLite.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections.py`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 5: Add admin service-connection setup APIs

**Files:**
- Create: `backend/app/api/service_connections.py`
- Modify: `backend/app/main.py`
- Create: `backend/app/services/service_connection_manager.py`
- Modify: `backend/app/agents/nova_runtime.py`
- Test: `backend/tests/test_service_connections_api.py`

**Step 1: Write the failing test**

Add API tests for:
- creating a draft service connection
- starting authentication setup
- marking a connection ready after verification
- marking a connection `reauth_required`

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections_api.py`
Expected: FAIL because the API and manager do not exist yet.

**Step 3: Write minimal implementation**

Add service-connection endpoints and a manager layer that coordinates setup state, profile metadata, and readiness transitions. Keep actual browser profile storage abstracted behind metadata references.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_service_connections_api.py`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 6: Require service connections in onboarding execution path

**Files:**
- Modify: `backend/app/api/onboarding.py`
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/app/agents/template_runner.py`
- Modify: `backend/app/models/employee.py`
- Modify: `frontend/src/api/types.ts`
- Test: `backend/tests/test_runtime_preflight.py`
- Test: `backend/tests/test_template_runner.py`

**Step 1: Write the failing test**

Add backend tests proving onboarding cannot launch a template-backed run without a `ready` service connection, and that a run can execute when a valid connection exists.

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_template_runner.py -k connection`
Expected: FAIL because onboarding currently assumes templates alone are sufficient.

**Step 3: Write minimal implementation**

Update the onboarding payload and orchestrator so template-backed execution references a ready service connection and profile metadata rather than just a template slug.

**Step 4: Run test to verify it passes**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_template_runner.py -k connection`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 7: Add frontend service-connection management UX

**Files:**
- Create: `frontend/src/routes/connections.tsx`
- Create: `frontend/src/components/connections/ServiceConnectionList.tsx`
- Create: `frontend/src/components/connections/ServiceConnectionSetup.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/api/types.ts`
- Test: `frontend/src/routes/-connections.test.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing test**

Add frontend tests that assert:
- admins can create a draft service connection
- the connection can be marked `ready`
- onboarding surfaces connection readiness and blocks launch when a selected service has no ready connection

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx src/components/onboarding/IntakeForm.test.tsx -t "connection"`
Expected: FAIL because there is no service-connection UI yet.

**Step 3: Write minimal implementation**

Add a service-connections workspace and surface ready/reauth-required connection state in onboarding. Keep the current smoother onboarding structure while integrating the new connection requirement.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx src/components/onboarding/IntakeForm.test.tsx -t "connection"`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 8: Run full backend and frontend verification

**Files:**
- Verify: `backend/app/core/state.py`
- Verify: `backend/app/services/template_store.py`
- Verify: `backend/app/services/service_connection_manager.py`
- Verify: `backend/app/api/service_connections.py`
- Verify: `frontend/src/routes/connections.tsx`
- Verify: `frontend/src/components/onboarding/IntakeForm.tsx`

**Step 1: Run full backend suite**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS

**Step 2: Run frontend type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run frontend build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run full frontend suite**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.
