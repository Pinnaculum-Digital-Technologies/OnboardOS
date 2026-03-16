# Running Visibility And Custom Service Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the active agent visually obvious in the dashboard and add a v1 custom-service onboarding path that pauses into human review.

**Architecture:** Keep the existing FastAPI + React structure. Reuse the current agent card, HITL blocker, and audit-log systems instead of adding a second manual workflow. Represent one custom service as a `custom` tool with attached metadata and a manual-review runner.

**Tech Stack:** FastAPI, Pydantic, React, Vite, TanStack Query, TanStack Router, Vitest, Pytest

---

**Execution note:** This workspace is not a git repository. Replace commit steps with named checkpoints in your notes.

### Task 1: Make Active Work Obvious In The Dashboard

**Files:**
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/lib/status.ts`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/index.css`
- Create: `frontend/src/components/dashboard/AgentCard.test.tsx`

**Step 1: Write the failing frontend test**

Create `frontend/src/components/dashboard/AgentCard.test.tsx` covering:

- a `running` agent exposes an explicit active marker such as `Active now`
- a `blocked` agent does not use the same active marker
- a `complete` agent does not pulse

Prefer testing explicit DOM signals such as `data-agent-visual-state`, `data-agent-active`, or visible status text instead of raw color values.

**Step 2: Run test to verify it fails**

Run: `./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx`

Expected: FAIL because the current card does not expose a strong active-state signal.

**Step 3: Write minimal implementation**

Implement:

- an explicit active-state attribute or class on the card shell
- a visible active label for `running`
- pulse styling in `frontend/src/index.css`
- stronger current-task treatment for `running`
- dashboard summary copy that reduces reliance on the average-only `Overall progress` stat

Keep the card structure intact.

**Step 4: Run targeted tests**

Run: `./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx`

Expected: PASS

**Step 5: Run frontend verification**

Run: `./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/components/dashboard/CompletionPanel.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx`

Expected: PASS

Run: `npm run type-check`

Expected: PASS

**Step 6: Checkpoint**

Record: `Task 1 complete - active agent cards are visually obvious`

### Task 2: Add Custom Service To The Shared Contract

**Files:**
- Modify: `backend/app/models/employee.py`
- Modify: `frontend/src/api/types.ts`
- Modify: `backend/tests/test_type_contracts.py`

**Step 1: Write the failing backend contract test**

Extend `backend/tests/test_type_contracts.py` to assert:

- `ToolId` includes `custom`
- `EmployeeCreate` includes nullable `custom_service`
- `custom_service` includes `service_name`, `admin_url`, and `setup_notes`

**Step 2: Run test to verify it fails**

Run: `../.venv/bin/pytest tests/test_type_contracts.py -q`

Expected: FAIL because the current schemas do not include custom-service fields.

**Step 3: Write minimal implementation**

Add:

- `CustomServiceInput` model to `backend/app/models/employee.py`
- `custom` to `ToolId`
- `custom_service: CustomServiceInput | None` to `EmployeeCreate`
- matching frontend types in `frontend/src/api/types.ts`

Keep the contract single-custom-service only.

**Step 4: Run targeted verification**

Run: `../.venv/bin/pytest tests/test_type_contracts.py -q`

Expected: PASS

Run: `npm run type-check`

Expected: PASS

**Step 5: Checkpoint**

Record: `Task 2 complete - frontend/backend contract supports one custom service`

### Task 3: Add Custom Service To Intake And Plan Preview

**Files:**
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/ToolSelector.tsx`
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Modify: `frontend/src/lib/planning.ts`
- Modify: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing frontend test**

Extend `frontend/src/components/onboarding/IntakeForm.test.tsx` to cover:

- enabling custom service reveals the extra fields
- entering a custom service includes it in the preview
- disabling custom service removes it from the plan

**Step 2: Run test to verify it fails**

Run: `./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`

Expected: FAIL because the current form supports only the fixed tool catalog.

**Step 3: Write minimal implementation**

Implement:

- a toggle or card for `custom` service
- form fields for service name, admin URL, and setup notes
- plan-preview rendering that shows the custom service name instead of a generic label when provided

Do not add support for multiple custom services.

**Step 4: Run targeted verification**

Run: `./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`

Expected: PASS

Run: `npm run type-check`

Expected: PASS

**Step 5: Checkpoint**

Record: `Task 3 complete - HR can add one custom service from intake`

Status: completed on 2026-03-10
Notes: added a dedicated custom-service toggle, service metadata fields, preview naming that uses the entered service name, and accessible labels for the intake form.
Verification:
- `./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`
- `npm run type-check`

### Task 4: Create The Custom-Service Agent Runner

**Files:**
- Create: `backend/app/agents/custom_agent.py`
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/app/core/state.py`
- Modify: `backend/tests/test_orchestrator.py`
- Modify: `backend/tests/test_state.py`

**Step 1: Write the failing backend test**

Add backend tests asserting:

- selecting `custom` creates a custom agent with the supplied service name
- the custom runner creates a blocker using the supplied service details
- approval resumes and completes the agent

Use the current HITL/store APIs instead of inventing a new path.

**Step 2: Run test to verify it fails**

Run: `../.venv/bin/pytest tests/test_orchestrator.py tests/test_state.py -q`

Expected: FAIL because there is no custom runner or custom tool metadata.

**Step 3: Write minimal implementation**

Implement `backend/app/agents/custom_agent.py` so it:

- begins the agent
- logs a manual-setup audit event
- creates a `ui_takeover`-style blocker with service name, URL, and notes
- waits for resolution
- completes on approval
- fails on skip

Wire the runner into `AGENT_MAP` and any required tool metadata.

**Step 4: Run targeted verification**

Run: `../.venv/bin/pytest tests/test_orchestrator.py tests/test_state.py -q`

Expected: PASS

**Step 5: Checkpoint**

Record: `Task 4 complete - custom service uses the existing blocker workflow`

Status: completed on 2026-03-10
Notes: added a dedicated custom agent runner, reused the existing HITL blocker contract for manual setup, and taught the run store to name custom agents from the submitted service metadata.
Verification:
- `../.venv/bin/pytest tests/test_orchestrator.py tests/test_state.py -q`

### Task 5: Show Custom Service Cleanly In The Dashboard

**Files:**
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/lib/status.ts`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Create: `frontend/src/routes/-dashboard-custom-service.test.tsx`

**Step 1: Write the failing frontend test**

Create `frontend/src/routes/-dashboard-custom-service.test.tsx` covering:

- a custom service card renders the custom service name
- blocker text exposes the setup notes or manual-setup instruction
- the dashboard still shows the running or waiting state correctly

**Step 2: Run test to verify it fails**

Run: `./node_modules/.bin/vitest run src/routes/-dashboard-custom-service.test.tsx`

Expected: FAIL because the dashboard is currently optimized for the fixed built-in tools only.

**Step 3: Write minimal implementation**

Ensure the dashboard uses the agent’s runtime `name` field and blocker content rather than assuming the fixed tool catalog everywhere.

**Step 4: Run targeted verification**

Run: `./node_modules/.bin/vitest run src/routes/-dashboard-custom-service.test.tsx src/components/dashboard/AgentCard.test.tsx`

Expected: PASS

**Step 5: Checkpoint**

Record: `Task 5 complete - custom service is visible and understandable during review`

Status: completed on 2026-03-10
Notes: the existing dashboard composition already rendered the custom-service card title, blocker instructions, and waiting state correctly once the backend supplied the custom agent name. Added a route-level regression test to lock that behavior.
Verification:
- `./node_modules/.bin/vitest run src/routes/-dashboard-custom-service.test.tsx`

### Task 6: Final Verification

**Files:**
- Modify if needed: `docs/demo-script.md`
- Modify if needed: `docs/submission-notes.md`

**Step 1: Run backend verification**

Run: `../.venv/bin/pytest -q`

Expected: PASS

**Step 2: Run frontend verification**

Run: `./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/components/onboarding/IntakeForm.test.tsx src/routes/-dashboard-custom-service.test.tsx src/components/dashboard/CompletionPanel.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx`

Expected: PASS

Run: `npm run type-check`

Expected: PASS

Run: `npm run build`

Expected: PASS

**Step 3: Manual smoke check**

Run the app locally and verify:

- a running built-in card is visually obvious
- one custom service can be added from intake
- the custom service enters review and can be approved
- the run finishes with the expected outcome

**Step 4: Checkpoint**

Record:

- whether the running-state visualization reads clearly
- whether the custom-service v1 flow is demoable
- any remaining constraints for adding a second custom service later

Status: completed on 2026-03-10
Verification:
- `../.venv/bin/pytest -q`
- `./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/components/onboarding/IntakeForm.test.tsx src/routes/-dashboard-custom-service.test.tsx src/components/dashboard/CompletionPanel.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx`
- `npm run type-check`
- `npm run build`

Manual smoke:
- running-state visualization reads clearly; the active tool card uses the new visual treatment and the dashboard summary shifts to current focus or waiting state as expected
- custom-service v1 is demoable end to end; a custom-only Notion run launched from intake, entered manual review on the dashboard, resumed on approval, and finished with completion plus welcome handoff

Remaining constraints for a second custom service later:
- the contract supports exactly one `custom_service` object and one `custom` tool slot today
- dashboard metadata outside the agent card still treats planned tools as fixed catalog labels in some places
- the orchestrator and run store assume one agent per tool id, so supporting two custom services would require instance-based identifiers rather than a single shared `custom` id

## Recommended Execution Order

1. Task 1
2. Task 2
3. Task 3
4. Task 4
5. Task 5
6. Task 6
