# Connected Services Replacement Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the user-facing template/stage/service-connection model with a simpler Connected Services product model centered on URL + authenticated session + reusable Nova prompt.

**Architecture:** Add a new `connected_services` domain object and migrate onboarding plus execution onto it in phases. Keep the old template/service-connection code only as temporary compatibility scaffolding while the new API, UI, and run payload take over.

**Tech Stack:** FastAPI, Pydantic, SQLite, React, TanStack Query/Router, Vitest, pytest.

---

### Task 1: Add connected service backend models and schema

**Files:**
- Create: `backend/app/models/connected_service.py`
- Modify: `backend/app/db/schema.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing tests**
- Add model/repository expectations for a connected service with prompt + status.
- Add schema-level tests that repository initialization supports connected services.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py`
Expected: FAIL because the model/repository/table do not exist yet.

**Step 3: Write minimal implementation**
- Add `ConnectedService` model and status type.
- Add `connected_services` schema table.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/models/connected_service.py backend/app/db/schema.py backend/tests/test_connected_services.py
git commit -m "feat: add connected service backend model"
```

### Task 2: Add connected service repository and manager

**Files:**
- Create: `backend/app/repositories/connected_service_repository.py`
- Create: `backend/app/services/connected_service_manager.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing tests**
- Test create/list/update connected service records.
- Test status transitions for auth-required, ready, reauth-required.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k 'repository or manager'`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Implement repository CRUD.
- Implement manager helpers for lifecycle transitions.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py -k 'repository or manager'`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/repositories/connected_service_repository.py backend/app/services/connected_service_manager.py backend/tests/test_connected_services.py
git commit -m "feat: add connected service repository and manager"
```

### Task 3: Add connected service API

**Files:**
- Create: `backend/app/api/connected_services.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_connected_services_api.py`

**Step 1: Write the failing tests**
- Test list/create/update prompt/start-auth/complete-auth for connected services.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services_api.py`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Add router and request/response models.
- Mount router in app startup.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services_api.py`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/api/connected_services.py backend/app/main.py backend/tests/test_connected_services_api.py
git commit -m "feat: add connected service api"
```

### Task 4: Migrate auth capture flow to connected services

**Files:**
- Modify: `backend/app/services/service_connection_manager.py` or replace with connected-service auth manager
- Modify: `backend/app/api/connected_services.py`
- Test: `backend/tests/test_connected_services_api.py`
- Test: `backend/tests/test_connected_services.py`

**Step 1: Write the failing tests**
- Connected service auth start returns auth session metadata.
- Connected service complete-auth marks service ready and saves profile reference.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py tests/test_connected_services_api.py -k auth`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Reuse the current Nova auth bootstrap/auth-session handling behind connected-service IDs.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_services.py tests/test_connected_services_api.py -k auth`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/services backend/app/api/connected_services.py backend/tests/test_connected_services.py backend/tests/test_connected_services_api.py
git commit -m "feat: add connected service auth capture"
```

### Task 5: Replace onboarding payload with connected service IDs

**Files:**
- Modify: `backend/app/models/employee.py`
- Modify: `backend/app/api/onboarding.py`
- Modify: `backend/app/models/run.py`
- Test: `backend/tests/test_runtime_preflight.py`
- Test: `backend/tests/test_run_lifecycle_api.py`

**Step 1: Write the failing tests**
- Onboarding accepts `connected_service_ids`.
- Run creation rejects missing/not-ready connected services.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_run_lifecycle_api.py`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Swap onboarding validation from template/connection pairs to connected services.
- Snapshot connected service metadata onto runs.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_runtime_preflight.py tests/test_run_lifecycle_api.py`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/models/employee.py backend/app/api/onboarding.py backend/app/models/run.py backend/tests/test_runtime_preflight.py backend/tests/test_run_lifecycle_api.py
git commit -m "feat: onboard with connected services"
```

### Task 6: Replace `/connections` UI with Connected Services UI

**Files:**
- Modify: `frontend/src/routes/connections.tsx`
- Modify: `frontend/src/components/connections/ServiceConnectionSetup.tsx`
- Modify: `frontend/src/components/connections/ServiceConnectionList.tsx`
- Test: `frontend/src/routes/-connections.test.tsx`

**Step 1: Write the failing tests**
- Add tests for simple fields: name, URL, instruction prompt.
- Add tests for prompt editing/auth-ready display.

**Step 2: Run tests to verify they fail**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Rename the UX to Connected Services.
- Replace template vocabulary with prompt-first connected service creation/editing.

**Step 4: Run tests to verify they pass**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-connections.test.tsx`
Expected: PASS.

**Step 5: Commit**
```bash
git add frontend/src/routes/connections.tsx frontend/src/components/connections frontend/src/routes/-connections.test.tsx
git commit -m "feat: simplify connections into connected services"
```

### Task 7: Replace onboarding selection with connected services

**Files:**
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/ServiceTemplateSelector.tsx` or replace with connected-service selector
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Modify: `frontend/src/api/types.ts`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Test: `frontend/src/components/onboarding/ServiceTemplateSelector.test.tsx`

**Step 1: Write the failing tests**
- Connected services render directly in onboarding.
- Ready status and prompt preview show up.
- Submit sends `connected_service_ids`.

**Step 2: Run tests to verify they fail**
Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/components/onboarding/ServiceTemplateSelector.test.tsx`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Replace template selection with connected service selection.
- Remove template-specific copy/links from the main onboarding flow.

**Step 4: Run tests to verify they pass**
Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/components/onboarding/ServiceTemplateSelector.test.tsx`
Expected: PASS.

**Step 5: Commit**
```bash
git add frontend/src/components/onboarding frontend/src/api/types.ts frontend/src/components/onboarding/IntakeForm.test.tsx frontend/src/components/onboarding/ServiceTemplateSelector.test.tsx
git commit -m "feat: onboard with connected services"
```

### Task 8: Route Nova execution through connected service prompts

**Files:**
- Modify: `backend/app/agents/template_runner.py` or replace with connected-service executor
- Modify: `backend/app/agents/orchestrator.py`
- Test: `backend/tests/test_template_runner.py` or new `backend/tests/test_connected_service_runner.py`

**Step 1: Write the failing tests**
- Connected service execution builds a prompt from service prompt + employee data.
- Success/failure uses connected service snapshot data.

**Step 2: Run tests to verify they fail**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_service_runner.py`
Expected: FAIL.

**Step 3: Write minimal implementation**
- Build prompt-led Nova execution from connected service records.
- Keep domain guardrails and auth reuse.

**Step 4: Run tests to verify they pass**
Run: `cd backend && ../.venv/bin/pytest -q tests/test_connected_service_runner.py`
Expected: PASS.

**Step 5: Commit**
```bash
git add backend/app/agents backend/tests/test_connected_service_runner.py
git commit -m "feat: run onboarding with connected service prompts"
```

### Task 9: Remove old template/stage flow from the main product path

**Files:**
- Modify: `frontend/src/routes/services.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `README.md`
- Modify: `ONBOARDOS_TECHNICAL_DOCS.md`
- Test: relevant frontend route tests

**Step 1: Write the failing tests**
- Verify onboarding no longer depends on template UI.
- Verify connected services are the primary flow.

**Step 2: Run tests to verify they fail**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-onboard.test.tsx src/routes/-index.test.tsx`
Expected: FAIL if old copy/UI still dominates.

**Step 3: Write minimal implementation**
- Remove template-first language from the primary UX.
- Update docs to describe the connected-services model.

**Step 4: Run tests to verify they pass**
Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-onboard.test.tsx src/routes/-index.test.tsx`
Expected: PASS.

**Step 5: Commit**
```bash
git add frontend/src/routes README.md ONBOARDOS_TECHNICAL_DOCS.md
git commit -m "docs: shift product story to connected services"
```

### Task 10: Full verification

**Files:**
- No new files

**Step 1: Run backend tests**
Run: `cd backend && ../.venv/bin/pytest -q`
Expected: all passing.

**Step 2: Run frontend tests**
Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: all passing.

**Step 3: Run frontend type-check**
Run: `cd frontend && npm run type-check`
Expected: pass.

**Step 4: Run frontend build**
Run: `cd frontend && npm run build`
Expected: pass.

**Step 5: Commit**
```bash
git add .
git commit -m "refactor: replace templates with connected services"
```
