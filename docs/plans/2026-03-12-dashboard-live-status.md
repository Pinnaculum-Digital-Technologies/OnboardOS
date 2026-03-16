# Dashboard Live Status Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Surface semantic live runner status across the dashboard so operators see the actual current action while preserving stable stage-title history.

**Architecture:** Keep the backend contract unchanged and update the dashboard components to treat `agent.current_step` as the primary live-status signal. Preserve the existing task rail and recent completion logic based on `completed_steps` so stage history remains stable.

**Tech Stack:** React, TanStack Router, Vitest, Testing Library

---

### Task 1: Add failing dashboard tests for semantic live status

**Files:**
- Modify: `frontend/src/components/dashboard/AgentCard.test.tsx`
- Modify: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Modify: `frontend/src/routes/-dashboard-priority.test.tsx`
- Reference: `frontend/src/components/dashboard/AgentCard.tsx`
- Reference: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Reference: `frontend/src/routes/dashboard.$runId.tsx`

**Step 1: Write the failing tests**
- Add an AgentCard test proving the live badge and `Current stage` field prefer `agent.current_step` over the task-rail label.
- Add an agent-focus test proving the detail panel summary uses the semantic `current_step` directly.
- Add a dashboard-priority test proving the focus body renders the semantic `current_step` without lowercasing it.
- Keep the existing completed-stage assertions intact.

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: FAIL because the dashboard still prefers task-rail labels and lowercases focus copy

**Step 3: Write minimal implementation**
- Update `AgentCard.tsx` to use `agent.current_step` as the primary live label when present.
- Update `AgentDetailPanel.tsx` summary fields to do the same.
- Update `dashboard.$runId.tsx` focus copy to use `current_step` directly.

**Step 4: Run tests to verify they pass**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: PASS

### Task 2: Regress existing dashboard behavior safely

**Files:**
- Modify: `frontend/src/components/dashboard/AgentCard.test.tsx`
- Modify: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Modify: `frontend/src/routes/-dashboard-priority.test.tsx`

**Step 1: Add or update regression assertions**
- Assert `completed_steps` still drive recent completions and history labels.
- Assert deep-link behavior remains unchanged.
- Assert focus routing behavior remains unchanged.

**Step 2: Run tests to verify no regressions**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: PASS

### Task 3: Run frontend verification

**Files:**
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.test.tsx`
- Modify: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Modify: `frontend/src/routes/-dashboard-priority.test.tsx`

**Step 1: Run focused dashboard suite**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/dashboard/AgentCard.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx`
Expected: PASS

**Step 2: Run frontend type-check and build**

Run: `cd frontend && npm run type-check`
Expected: PASS

Run: `cd frontend && npm run build`
Expected: PASS

**Step 3: Run the full frontend suite**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS
