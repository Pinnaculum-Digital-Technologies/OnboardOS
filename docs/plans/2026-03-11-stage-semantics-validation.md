# Stage Semantics Validation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add stage-specific validation and clearer editor semantics so invalid stage configurations are blocked before save and stage intent is easier to author.

**Architecture:** Keep the existing service-template schema and single-mapping `fill_fields` model. Extend the shared frontend validation helper and backend template-store validation with stage-specific rules, then update the services editor labels and inline errors to reflect stage intent.

**Tech Stack:** React, TanStack Router, TanStack Query, FastAPI, Pydantic, Vitest, Pytest

---

### Task 1: Add failing frontend tests for stage-specific preflight behavior

**Files:**
- Modify: `frontend/src/routes/-services.test.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Reference: `frontend/src/components/services/templateFormErrors.ts`

**Step 1: Write the failing tests**
- Add a route test that submits a `click_action` stage without `target` and asserts `createMutateAsync` is not called.
- Add a route test that submits a `fill_fields` stage without destination and asserts local blocking.
- Add a form test that renders stage-level inline errors for `stage-0-target`, `stage-0-mapping-0-destination`, and `stage-0-verification-rule`.
- Add a form test that checks the stage-aware target label changes when the stage type changes.

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because stage-specific preflight and labels are not implemented yet

**Step 3: Write minimal implementation**
- Extend the shared validator to produce stage-specific control errors.
- Update the form to render inline errors for stage target, destination, and verification rule.
- Update target labels/helper text to vary by stage type.

**Step 4: Run tests to verify they pass**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 2: Add failing backend tests for stage-specific template validation

**Files:**
- Modify: `backend/tests/test_template_store.py`
- Modify: `backend/tests/test_templates_api.py`
- Reference: `backend/app/services/template_store.py`

**Step 1: Write the failing tests**
- Add a store test rejecting `click_action` stages with blank `target`.
- Add a store test rejecting `fill_fields` stages with missing source or destination.
- Add a store test rejecting `verify` stages with blank `verification_rule`.
- Add API tests verifying create/update return `400` with the expected detail for those invalid stage configurations.

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py`
Expected: FAIL because stage-specific backend validation is not implemented yet

**Step 3: Write minimal implementation**
- Extend template-store validation with stage-specific rules that mirror the frontend.
- Reuse current error-handling paths in the templates API.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py`
Expected: PASS

### Task 3: Align editor semantics and error clearing

**Files:**
- Modify: `frontend/src/components/services/ServiceTemplateForm.tsx`
- Modify: `frontend/src/components/services/templateFormErrors.ts`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`

**Step 1: Write the failing test**
- Add a test proving a targeted edit clears `stage-0-target` or `stage-0-verification-rule` without clearing unrelated errors.

**Step 2: Run test to verify it fails**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: FAIL because stage target and verification-rule clearing is not wired yet

**Step 3: Write minimal implementation**
- Call `clearErrorsFor` from stage target, destination, and verification-rule inputs.
- Keep current banner behavior unchanged.

**Step 4: Run test to verify it passes**

Run: `cd frontend && ./node_modules/.bin/vitest run src/components/services/ServiceTemplateForm.test.tsx`
Expected: PASS

### Task 4: Run verification

**Files:**
- Modify: `frontend/src/components/services/templateFormErrors.ts`
- Modify: `frontend/src/components/services/ServiceTemplateForm.tsx`
- Modify: `frontend/src/routes/-services.test.tsx`
- Modify: `frontend/src/components/services/ServiceTemplateForm.test.tsx`
- Modify: `backend/app/services/template_store.py`
- Modify: `backend/tests/test_template_store.py`
- Modify: `backend/tests/test_templates_api.py`

**Step 1: Run focused frontend suite**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/services/ServiceTemplateForm.test.tsx src/components/services/ServiceTemplateEditor.test.tsx`
Expected: PASS

**Step 2: Run targeted backend suite**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py`
Expected: PASS

**Step 3: Run frontend type-check and build**

Run: `cd frontend && npm run type-check`
Expected: PASS

Run: `cd frontend && npm run build`
Expected: PASS

**Step 4: Run broader suites**

Run: `cd frontend && ./node_modules/.bin/vitest run`
Expected: PASS

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS
