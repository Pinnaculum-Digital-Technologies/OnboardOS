# Services Editor Validation Error Handling Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Show backend template validation failures in the services editor as a banner plus targeted inline field and stage errors.

**Architecture:** Keep mutation error parsing in `frontend/src/routes/services.tsx` and pass a small normalized error object down through `ServiceTemplateEditor` into `ServiceTemplateForm`. The form owns rendering and clearing inline errors for known backend messages.

**Tech Stack:** React, TanStack Query, TanStack Router, Vitest, Testing Library

---

### Task 1: Add failing form tests for inline validation errors

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Reference: `frontend/src/components/services/ServiceTemplateForm.tsx`

**Step 1: Write the failing tests**
- Add a test that passes a duplicate-key error state and expects inline error text under the duplicate `Field N key` controls.
- Add a test that passes an unknown source-key error state and expects inline error text under `Stage N source field`.
- Add a test that verifies a generic banner appears for unknown backend failures.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because the form does not yet accept or render structured error state

**Step 3: Write minimal implementation**
- Extend `ServiceTemplateForm` props with normalized error state and clear callbacks.
- Render banner and inline helper text only for matching controls.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 2: Add failing route/editor tests for error parsing and clearing

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateEditor.test.tsx`
- Modify: `frontend/src/routes/-services.test.tsx`
- Modify: `frontend/src/routes/services.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateEditor.tsx`

**Step 1: Write the failing tests**
- Add a route test where create/update mutation rejects with `Duplicate template field key` and expect the inline error path to render.
- Add a route or editor test where the mutation rejects with an unknown error and expect only the banner.
- Add a success-after-failure test proving the previous error state clears on the next successful submit.

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateEditor.test.tsx src/routes/-services.test.tsx`
Expected: FAIL because route/editor currently discard mutation errors

**Step 3: Write minimal implementation**
- Add a local error parser utility in `frontend/src/routes/services.tsx` or adjacent services UI code.
- Catch mutation failures in the route and store normalized error state.
- Pass errors and clear handlers through `ServiceTemplateEditor` into `ServiceTemplateForm`.

**Step 4: Run targeted tests**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateEditor.test.tsx src/routes/-services.test.tsx`
Expected: PASS

### Task 3: Refine field/stage error clearing behavior

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateForm.tsx`
- Test: `frontend/src/components/services/ServiceTemplateForm.test.tsx`

**Step 1: Write the failing test**
- Add a test that edits a field or stage control after an error and expects the specific inline error to clear while unrelated errors remain.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because the form does not yet clear specific error paths

**Step 3: Write minimal implementation**
- Clear known field errors when the relevant field key/label input changes.
- Clear known stage mapping errors when the relevant source field input changes.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 4: Run frontend verification

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateForm.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateEditor.tsx`
- Modify: `frontend/src/routes/services.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateEditor.test.tsx`
- Modify: `frontend/src/routes/-services.test.tsx`

**Step 1: Run focused test set**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx src/components/services/ServiceTemplateEditor.test.tsx src/routes/-services.test.tsx`
Expected: PASS

**Step 2: Run type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run production build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run full frontend suite**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS with no regressions
