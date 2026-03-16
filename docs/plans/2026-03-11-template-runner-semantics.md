# Template Runner Semantics Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the generic template runner emit stage-aware audit messages, `current_step` values, and approval blocker descriptions that match the editor’s stage semantics.

**Architecture:** Keep `run_template_service(...)` as the execution entry point and keep simulated execution behavior intact. Add small private formatting helpers inside `backend/app/agents/template_runner.py`, then verify the runner’s observable outputs through direct backend tests.

**Tech Stack:** Python, FastAPI app models, in-memory run store, Pytest

---

### Task 1: Add failing runner tests for stage-aware semantics

**Files:**
- Create: `backend/tests/test_template_runner.py`
- Reference: `backend/app/agents/template_runner.py`
- Reference: `backend/app/core/state.py`

**Step 1: Write the failing tests**
- Add a test proving `open_page` uses the stage target in audit/current-step and falls back to `start_url` when target is blank.
- Add a test proving `fill_fields` audit/current-step mention source and destination and include target scope when present.
- Add a test proving `click_action` audit/current-step mention the action target.
- Add a test proving `verify` audit/current-step mention the verification rule and target scope.
- Add a test proving `approval` blocker description prefers instructions, then target, then service name.

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_runner.py`
Expected: FAIL because the runner still logs raw stage titles and generic approval descriptions

**Step 3: Write minimal implementation**
- Add private helper functions inside `backend/app/agents/template_runner.py` for audit wording, `current_step`, and approval descriptions.
- Keep `completed_step` as the stage title.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_runner.py`
Expected: PASS

### Task 2: Regress existing template-runner behavior safely

**Files:**
- Modify: `backend/tests/test_template_runner.py`
- Reference: `backend/app/agents/template_runner.py`

**Step 1: Add a failing regression test**
- Add a test proving approval stages still create blockers and stop the run with the existing error result shape.
- Add a test proving non-approval staged services still complete through `complete_agent(...)` and keep `completed_steps` based on stage titles.

**Step 2: Run tests to verify they fail only if the refactor changed current behavior**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_runner.py`
Expected: PASS or FAIL only if the refactor broke existing runner behavior

**Step 3: Write minimal implementation if needed**
- Preserve current success/error return shapes and `completed_step` behavior.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_runner.py`
Expected: PASS

### Task 3: Run backend verification

**Files:**
- Create: `backend/tests/test_template_runner.py`
- Modify: `backend/app/agents/template_runner.py`

**Step 1: Run targeted runner tests**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_runner.py`
Expected: PASS

**Step 2: Run the full backend suite**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS
