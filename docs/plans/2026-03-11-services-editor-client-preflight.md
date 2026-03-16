# Services Editor Client Preflight Validation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Prevent avoidable template-save requests by validating required fields and simple template rules in the services editor before calling the backend.

**Architecture:** Extend `templateFormErrors.ts` with a client-side validator that returns the same `TemplateFormErrorState` already used for server errors. Run that validator in `frontend/src/routes/services.tsx` before create/update mutations, and reuse existing form rendering/clearing behavior.

**Tech Stack:** React, TanStack Router, TanStack Query, Vitest, Testing Library

---

### Task 1: Add failing tests for preflight validation behavior

**Files:**
- Modify: `frontend/src/routes/-services.test.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Reference: `frontend/src/components/services/templateFormErrors.ts`

**Step 1: Write the failing tests**
- Add a route test that submits with empty `Service name`, `Slug`, or `Start URL` and asserts no mutation is called.
- Add a route or form test that submits duplicate field keys and asserts no mutation is called when the error is caught locally.
- Add a test that fixes the preflight issue and confirms the next submit does call `mutateAsync`.

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because preflight does not yet block submission

**Step 3: Write minimal implementation**
- Add `validateTemplateInput(payload)` returning `TemplateFormErrorState | null`.
- Cover required service fields plus existing field/stage rules.

**Step 4: Run tests to verify they pass**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 2: Wire route submission flow to preflight validation

**Files:**
- Modify: `frontend/src/routes/services.tsx`
- Modify: `frontend/src/components/services/templateFormErrors.ts`

**Step 1: Write the failing targeted test**
- Add a route test proving `createMutateAsync` is not called when `validateTemplateInput` should fail.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx`
Expected: FAIL because the route still submits invalid payloads

**Step 3: Write minimal implementation**
- Run preflight in `handleCreate` and `handleUpdate` before mutation calls.
- Store preflight errors with `setSubmissionError` and return early.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx`
Expected: PASS

### Task 3: Verify error rendering still works with local validation

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Modify: `frontend/src/components/services/templateFormErrors.ts`

**Step 1: Write the failing test**
- Add a focused test around `validateTemplateInput` or the rendered form ensuring required top-level field errors map to the right controls.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because required field mapping is not implemented yet

**Step 3: Write minimal implementation**
- Add control IDs for `service-name`, `service-slug`, and `service-url` to the validation result.
- Ensure existing form error rendering can display them if needed.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 4: Run frontend verification

**Files:**
- Modify: `frontend/src/components/services/templateFormErrors.ts`
- Modify: `frontend/src/routes/services.tsx`
- Modify: `frontend/src/routes/-services.test.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`

**Step 1: Run focused suite**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx src/components/services/ServiceTemplateEditor.test.tsx`
Expected: PASS

**Step 2: Run type-check**

Run: `cd frontend && npm run type-check`
Expected: PASS

**Step 3: Run build**

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run full frontend suite**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS with no regressions
