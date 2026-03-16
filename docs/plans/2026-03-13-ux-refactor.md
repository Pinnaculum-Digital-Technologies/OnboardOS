# UX Refactor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Refactor onboarding and dashboard UX so starting a run feels guided and Nova execution feels clear, trustworthy, and actionable.

**Architecture:** Keep the existing backend contracts and Nova-backed execution model, and restructure the frontend around a clearer operator journey. Focus on a staged onboarding layout, per-service readiness visibility, a dedicated Nova activity surface, and stronger blocked/failed messaging without changing core API shapes.

**Tech Stack:** React, TypeScript, TanStack Router, TanStack Query, Vitest, Testing Library, FastAPI-backed API contracts already in place.

---

### Task 1: Refactor onboarding into guided sections

**Files:**
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Verify context: `frontend/src/routes/onboard.tsx`

**Step 1: Write the failing test**

Add tests that assert the onboarding form renders clear staged sections for:
- `Employee details`
- `Services`
- `Review and launch`

Also assert the launch area is visually separated from the input sections.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx -t "guided sections"`
Expected: FAIL because the current onboarding form does not expose the new staged structure.

**Step 3: Write minimal implementation**

Refactor `IntakeForm.tsx` so the page is grouped into three sections with stronger headings and a dedicated review-and-launch card. Keep the existing form state, submission logic, readiness query, and inline custom-service creation behavior intact.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx -t "guided sections"`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 2: Attach readiness feedback directly to selected services

**Files:**
- Modify: `frontend/src/components/onboarding/ServiceTemplateSelector.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Test: `frontend/src/components/onboarding/ServiceTemplateSelector.test.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing test**

Add tests that assert a selected template can show:
- blocked readiness issues inline
- warning issues inline
- basic service metadata like built-in/custom and stage count

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/ServiceTemplateSelector.test.tsx src/components/onboarding/IntakeForm.test.tsx -t "readiness"`
Expected: FAIL because readiness is currently summarized separately rather than rendered on the selected service cards.

**Step 3: Write minimal implementation**

Update the selector and onboarding flow so readiness data is passed down and rendered directly on the selected service cards. Keep the review summary, but remove the current reliance on the side summary as the only place users can understand what is wrong.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/ServiceTemplateSelector.test.tsx src/components/onboarding/IntakeForm.test.tsx -t "readiness"`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 3: Strengthen inline custom-service creation UX

**Files:**
- Modify: `frontend/src/components/onboarding/InlineServiceTemplateCreator.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing test**

Add tests that assert the inline creator:
- presents itself as a save-and-use flow
- closes after successful creation
- auto-selects the new service
- keeps the onboarding step context intact

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx -t "custom service"`
Expected: FAIL because the current panel still reads like an inline admin tool rather than an integrated onboarding step.

**Step 3: Write minimal implementation**

Refine the copy, structure, and placement of the inline creator so it feels like part of the onboarding flow. Preserve existing creation, validation, and error behavior.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx -t "custom service"`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 4: Add a dedicated Nova activity panel to the dashboard

**Files:**
- Create: `frontend/src/components/dashboard/NovaActivityPanel.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Test: `frontend/src/components/dashboard/NovaActivityPanel.test.tsx`
- Test: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Verify context: `frontend/src/components/dashboard/AgentCard.tsx`

**Step 1: Write the failing test**

Add tests that assert the dashboard shows a dedicated panel with:
- current service
- current Nova action
- latest relevant activity
- human next step when blocked
- failure guidance when failed

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/NovaActivityPanel.test.tsx src/routes/-dashboard-agent-focus.test.tsx`
Expected: FAIL because the panel does not exist yet.

**Step 3: Write minimal implementation**

Create `NovaActivityPanel.tsx` and render it near the top of the dashboard. Use current agent state, blockers, and audit data already available on the run model. Do not change backend contracts.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/NovaActivityPanel.test.tsx src/routes/-dashboard-agent-focus.test.tsx`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 5: Make blocked and failed states more actionable across the dashboard

**Files:**
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Test: `frontend/src/components/dashboard/AgentCard.test.tsx`
- Test: `frontend/src/routes/-dashboard-agent-alerts.test.tsx`
- Test: `frontend/src/routes/-dashboard-priority.test.tsx`

**Step 1: Write the failing test**

Add tests that assert:
- blocked states use clearer review-oriented wording
- failed states show service, failing action, and recovery language
- completed-with-errors states signal follow-up instead of generic completion

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-alerts.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: FAIL because the current dashboard language is more generic.

**Step 3: Write minimal implementation**

Update dashboard copy and component rendering to surface clearer operator-facing states using existing agent status, current step, blockers, and audit messages.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-alerts.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 6: Add trust cues and launch-status clarity without clutter

**Files:**
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`
- Test: `frontend/src/routes/-dashboard-priority.test.tsx`

**Step 1: Write the failing test**

Add tests that assert lightweight trust cues appear in the right places, for example:
- Nova stays inside the selected service
- credentials are injected securely
- human review pauses the run when needed

Also assert launch errors render in a clearer review-and-launch area.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/routes/-dashboard-priority.test.tsx -t "trust"`
Expected: FAIL because the cues and launch-status layout are not present yet.

**Step 3: Write minimal implementation**

Add concise trust cues to onboarding and dashboard surfaces where they reduce anxiety, and move launch-error messaging into the dedicated launch area.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/routes/-dashboard-priority.test.tsx -t "trust"`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.

### Task 7: Run full verification for the UX refactor

**Files:**
- Verify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Verify: `frontend/src/components/onboarding/ServiceTemplateSelector.tsx`
- Verify: `frontend/src/components/onboarding/InlineServiceTemplateCreator.tsx`
- Verify: `frontend/src/components/dashboard/NovaActivityPanel.tsx`
- Verify: `frontend/src/routes/dashboard.$runId.tsx`

**Step 1: Run targeted frontend tests**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx src/components/onboarding/ServiceTemplateSelector.test.tsx src/components/dashboard/NovaActivityPanel.test.tsx src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-agent-alerts.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: PASS

**Step 2: Run frontend type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run frontend build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run full frontend test suite**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS

**Step 5: Commit**

This workspace is not a git repository, so skip the commit step.
