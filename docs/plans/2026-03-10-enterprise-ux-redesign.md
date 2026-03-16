# Enterprise UX Redesign Implementation Plan

## Execution Status

- Completed on March 10, 2026.
- Shared shell, landing page, onboarding, runtime settings, dashboard, and history were all updated to the enterprise console direction in this plan.
- Verification completed:
  - `./node_modules/.bin/vitest run ...` across all 11 current frontend test files -> 11 passed files, 19 passed tests
  - `npm run type-check` -> passed
  - `npm run build` -> passed

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Redesign OnboardOS so the onboarding, dashboard, and history experience feels like an enterprise HR operations console instead of a text-heavy AI demo app.

**Architecture:** Keep the current routes, backend contract, and workflow intact while replacing the visual system, reducing information density, and reordering content so each screen has one dominant action area. The redesign is a focused frontend pass across global tokens, route layout, and high-density dashboard/onboarding components.

**Tech Stack:** React, TanStack Router, TanStack Query, TypeScript, Tailwind CSS v4, Framer Motion, Vitest

---

### Task 1: Replace the visual foundation with an enterprise token system

**Files:**
- Modify: `frontend/src/index.css`
- Modify: `frontend/src/routes/__root.tsx`
- Test: `frontend/src/routes/-index.test.tsx`

**Step 1: Write the failing test**

Add assertions that the shell no longer uses the current marketing-heavy cues:

```tsx
expect(screen.queryByText(/designed for HR teams/i)).toBeNull()
expect(screen.getByRole("link", { name: /Dashboard/i })).toBeTruthy()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-index.test.tsx`
Expected: FAIL because the existing shell copy and layout still reflect the old styling.

**Step 3: Write minimal implementation**

- Switch font imports in `frontend/src/index.css` from `Manrope` to `IBM Plex Sans`.
- Keep `IBM Plex Mono` for metrics.
- Remove page glows and grid-overlay treatment.
- Reduce card radius, soften shadow intensity, and flatten panel surfaces.
- Simplify the top navigation shell in `frontend/src/routes/__root.tsx`.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-index.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 2: Turn the onboarding route into a focused operations form

**Files:**
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing test**

Add assertions for the simplified structure:

```tsx
expect(screen.queryByText(/Demo sequence/i)).toBeNull()
expect(screen.getByText(/Selected services/i)).toBeTruthy()
expect(screen.queryByText(/What appears next/i)).toBeNull()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`
Expected: FAIL because the current onboarding flow still includes the heavier narrative blocks.

**Step 3: Write minimal implementation**

- Replace the large route hero in `frontend/src/routes/onboard.tsx` with a compact page header and status strip.
- Group the form into operational sections inside `frontend/src/components/onboarding/IntakeForm.tsx`.
- Reduce helper copy to one sentence per section.
- Rework `frontend/src/components/onboarding/PlanPreview.tsx` into a compact `Selected services` summary.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 3: Compress runtime configuration into an enterprise settings module

**Files:**
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.tsx`
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.test.tsx`

**Step 1: Write the failing test**

Add tests that assert the runtime card defaults to a compact summary and exposes a settings toggle:

```tsx
expect(screen.getByText(/Runtime settings/i)).toBeTruthy()
expect(screen.queryByText(/Tool-by-tool readiness/i)).toBeNull()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/runtime/RuntimeConfigCard.test.tsx`
Expected: FAIL because the full settings form is always visible.

**Step 3: Write minimal implementation**

- Convert the runtime card into a compact summary with an expand/collapse control.
- Keep the current fields and status logic, but reduce always-visible copy.
- Promote one-line status summary, hide detailed notes and tool breakdown until expanded.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/runtime/RuntimeConfigCard.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 4: Rebuild the dashboard around the current action

**Files:**
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/components/dashboard/BlockerNotification.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/components/dashboard/CompletionPanel.tsx`
- Modify: `frontend/src/components/dashboard/AuditLog.tsx`
- Test: `frontend/src/routes/-dashboard-custom-service.test.tsx`
- Test: create `frontend/src/routes/-dashboard-priority.test.tsx`

**Step 1: Write the failing test**

Add dashboard-priority tests that assert:

```tsx
expect(screen.getByText(/Needs review/i)).toBeTruthy()
expect(screen.getByText(/Current service/i)).toBeTruthy()
expect(screen.queryByText(/Current story/i)).toBeNull()
```

For blocker scenarios:

```tsx
expect(screen.getAllByText(/needs a decision/i)[0]).toBeTruthy()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-priority.test.tsx`
Expected: FAIL because the dashboard still leads with dense summary and narrative modules.

**Step 3: Write minimal implementation**

- Replace the dashboard hero summary with a compact operational strip.
- Make blocker state the dominant top module when present.
- Simplify `BlockerNotification` to a more directive decision card.
- Simplify `AgentCard` into a denser operational service panel.
- Reduce `CompletionPanel` and `AuditLog` visual weight so they sit below the current action.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-priority.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 5: Make the history page scan like an enterprise run ledger

**Files:**
- Modify: `frontend/src/routes/history.tsx`
- Test: `frontend/src/routes/-history.test.tsx`
- Test: `frontend/src/routes/-history.property.test.tsx`

**Step 1: Write the failing test**

Add assertions for simplified scan behavior:

```tsx
expect(screen.queryByText(/Runs and follow-up/i)).toBeNull()
expect(screen.getByText(/Run history/i)).toBeTruthy()
expect(screen.getAllByRole("link", { name: /Open dashboard/i }).length).toBeGreaterThan(0)
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-history.test.tsx src/routes/-history.property.test.tsx`
Expected: FAIL because the page still uses larger narrative framing and higher-card density.

**Step 3: Write minimal implementation**

- Replace the route hero with a compact operational header.
- Tighten run cards/rows into denser summary modules.
- Keep filter controls, but make them visually quieter and more enterprise-like.
- Keep per-run agent details visible but subordinate.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-history.test.tsx src/routes/-history.property.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 6: Tune copy, spacing, and motion across the routes

**Files:**
- Modify: `frontend/src/routes/index.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/routes/history.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/index.css`
- Test: `frontend/src/routes/-index.test.tsx`

**Step 1: Write the failing test**

Add assertions that remove marketing/story labels from core operational pages:

```tsx
expect(screen.queryByText(/How the demo works/i)).toBeNull()
expect(screen.queryByText(/Current story/i)).toBeNull()
```

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-index.test.tsx`
Expected: FAIL because the current copy remains narrative-heavy.

**Step 3: Write minimal implementation**

- Replace promotional language with operational labels.
- Reduce paragraph count and panel-level body copy.
- Tone down motion to support orientation, not decoration.
- Ensure the landing page still looks polished, but closer to software than a pitch page.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-index.test.tsx`
Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 7: Full frontend verification and manual review

**Files:**
- No production changes expected

**Step 1: Run targeted frontend tests**

Run:
```bash
cd frontend && ./node_modules/.bin/vitest run \
  src/routes/-index.test.tsx \
  src/components/runtime/RuntimeConfigCard.test.tsx \
  src/components/onboarding/IntakeForm.test.tsx \
  src/routes/-history.test.tsx \
  src/routes/-history.property.test.tsx \
  src/routes/-dashboard-priority.test.tsx
```

Expected: PASS

**Step 2: Run type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run production build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Manual smoke test**

Verify:
- `/onboard` feels like one enterprise form, not stacked explainer cards
- runtime settings are compact by default
- `/dashboard/$runId` shows the current action or blocker first
- `/history` scans quickly like a run ledger
- desktop and mobile widths remain usable

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.
