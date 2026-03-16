# Agent Deep-Link And Nova Reliability Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make Nova Act runs visible and trustworthy by fixing the silent browser-bootstrap stall, adding agent deep-link details on the dashboard, and surfacing stalls and failures with explicit UI feedback.

**Architecture:** Keep the existing dashboard route and websocket invalidation flow. Harden the live Nova bootstrap path in the backend, extend agent status with `updated_at`, and render GitHub-Actions-style stage summaries plus query-param-driven drill-down details in the frontend.

**Tech Stack:** FastAPI, Pydantic, Python, React, TanStack Router, TanStack Query, Tailwind CSS v4, Framer Motion, Sonner, Vitest, Pytest

---

### Task 1: Add agent activity metadata and the Nova bootstrap environment guard

**Files:**
- Modify: `backend/app/models/agent.py`
- Modify: `backend/app/core/state.py`
- Modify: `backend/app/agents/nova_runtime.py`
- Modify: `frontend/src/api/types.ts`
- Modify: `backend/tests/test_nova_runtime.py`
- Modify: `backend/tests/test_state.py`
- Modify: `backend/tests/test_type_contracts.py`

**Step 1: Write the failing tests**

Add tests that lock the contract and bootstrap env behavior:

```python
def test_configure_nova_act_environment_sets_skip_playwright_install(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime.settings, "NOVA_ACT_API_KEY", "test-key")
    monkeypatch.delenv("NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL", raising=False)

    nova_runtime.configure_nova_act_environment()

    assert os.environ["NOVA_ACT_API_KEY"] == "test-key"
    assert os.environ["NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL"] == "true"
```

```python
def test_update_agent_refreshes_updated_at() -> None:
    run = run_store.create(employee_fixture(), ["gsuite"])
    before = run_store.get(run.id).agents[0].updated_at

    run_store.update_agent(run.id, "gsuite", progress=15, current_step="Bootstrapping browser")

    after = run_store.get(run.id).agents[0].updated_at
    assert after >= before
```

Extend the type-contract test to expect:

```python
assert "updated_at: string" in generated_types
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_nova_runtime.py tests/test_state.py tests/test_type_contracts.py -q
```

Expected: FAIL because `updated_at` is not in the contract and `configure_nova_act_environment()` does not currently set `NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL`.

**Step 3: Write minimal implementation**

- Add `updated_at` to `AgentStatus` in `backend/app/models/agent.py`.
- Initialize it on model creation and refresh it in `RunStore.update_agent()` in `backend/app/core/state.py`.
- Mirror the field in `frontend/src/api/types.ts`.
- Update `configure_nova_act_environment()` in `backend/app/agents/nova_runtime.py` to set `NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL=true` when absent.

**Step 4: Run tests to verify they pass**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_nova_runtime.py tests/test_state.py tests/test_type_contracts.py -q
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 2: Add a structured Nova bootstrap helper and fail fast on startup stalls

**Files:**
- Modify: `backend/app/agents/nova_runtime.py`
- Modify: `backend/app/agents/gsuite_agent.py`
- Modify: `backend/app/agents/slack_agent.py`
- Modify: `backend/app/agents/github_agent.py`
- Modify: `backend/tests/test_nova_runtime.py`
- Modify: `backend/tests/test_orchestrator.py`

**Step 1: Write the failing tests**

Add tests for a bootstrap helper in `backend/app/agents/nova_runtime.py`:

```python
def test_bootstrap_nova_timeout_returns_structured_failure(monkeypatch) -> None:
    monkeypatch.setattr(nova_runtime, "NovaAct", FakeSlowNovaAct)

    result = nova_runtime.bootstrap_nova_session(
        run_id="run-1",
        tool="gsuite",
        label="Google Workspace",
        starting_page="https://admin.google.com",
        timeout_seconds=0.01,
    )

    assert result.ok is False
    assert "bootstrap timed out" in result.error.lower()
```

```python
def test_live_agent_records_bootstrap_audit_messages(monkeypatch) -> None:
    ...
    assert any("Bootstrapping browser" in entry.message for entry in run.audit_log)
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_nova_runtime.py tests/test_orchestrator.py -q
```

Expected: FAIL because no bootstrap helper or timeout behavior exists yet.

**Step 3: Write minimal implementation**

- Add a bootstrap helper in `backend/app/agents/nova_runtime.py` that:
  - configures Nova env,
  - marks the agent as `Bootstrapping browser`,
  - writes an audit entry,
  - opens the NovaAct session,
  - enforces a bounded timeout,
  - returns a structured success/failure result.
- Refactor the live agent implementations in:
  - `backend/app/agents/gsuite_agent.py`
  - `backend/app/agents/slack_agent.py`
  - `backend/app/agents/github_agent.py`
  to use the shared helper instead of constructing `NovaAct(...)` inline without guardrails.
- On bootstrap failure, return `fail_agent(...)` with a precise message.

**Step 4: Run tests to verify they pass**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_nova_runtime.py tests/test_orchestrator.py -q
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 3: Expose enterprise stage summaries and query-param agent focus on the dashboard

**Files:**
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Create: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Modify: `frontend/src/routes/-dashboard-priority.test.tsx`
- Create: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.test.tsx`

**Step 1: Write the failing tests**

Add a new route test for the query-param focus mode:

```tsx
expect(screen.getByText("Agent details")).toBeTruthy()
expect(screen.getByText("Google Workspace")).toBeTruthy()
expect(screen.getByText("Current stage")).toBeTruthy()
expect(screen.getByRole("link", { name: /view details/i })).toHaveAttribute("href", expect.stringContaining("agent=gsuite"))
```

Extend the card test with stage-summary expectations:

```tsx
expect(screen.getByText("Current step")).toBeTruthy()
expect(screen.getByText("Updated")).toBeTruthy()
```

**Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-priority.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/components/dashboard/AgentCard.test.tsx
```

Expected: FAIL because the dashboard does not yet read `?agent=` and the cards do not render focused deep-link behavior.

**Step 3: Write minimal implementation**

- Update `frontend/src/routes/dashboard.$runId.tsx` to validate an optional `agent` search param.
- Render a focused `AgentDetailPanel` when `agent` is present.
- Update `AgentCard.tsx` to:
  - show a GitHub-Actions-style state dot,
  - show current stage and last update age,
  - render `View details` as a link that preserves the dashboard route and sets `?agent=<tool>`.

**Step 4: Run tests to verify they pass**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-priority.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/components/dashboard/AgentCard.test.tsx
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 4: Add stall and failure toast notifications for live agents

**Files:**
- Create: `frontend/src/hooks/useAgentAlerts.ts`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Create: `frontend/src/routes/-dashboard-agent-alerts.test.tsx`

**Step 1: Write the failing tests**

Create a dashboard alert test that mocks Sonner:

```tsx
expect(toast).toHaveBeenCalledWith(expect.stringMatching(/taking longer than expected/i))
```

and:

```tsx
expect(toast).toHaveBeenCalledWith(expect.stringMatching(/could not start nova act/i))
```

Use mocked run data where:

- one agent is `running` with an old `updated_at`,
- one agent is `failed` with a bootstrap error.

**Step 2: Run tests to verify they fail**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-alerts.test.tsx
```

Expected: FAIL because no dashboard alert hook exists yet.

**Step 3: Write minimal implementation**

- Add `frontend/src/hooks/useAgentAlerts.ts`.
- Detect:
  - running agents older than the stall threshold,
  - newly failed agents.
- Fire one toast per agent per alert state.
- Mount the hook inside `frontend/src/routes/dashboard.$runId.tsx`.

**Step 4: Run tests to verify they pass**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-alerts.test.tsx
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 5: Tighten backend and frontend integration coverage

**Files:**
- Modify: `backend/tests/test_onboarding_api_completion.py`
- Modify: `backend/tests/test_runtime_config.py`
- Modify: `frontend/src/routes/-dashboard-custom-service.test.tsx`
- Modify: `frontend/src/routes/-history.property.test.tsx`

**Step 1: Write the failing tests**

Add focused integration assertions:

```python
assert runtime_config["agent_execution_mode"] == "nova_act"
assert runtime_config["live_agent_ready"] is True
```

and dashboard coverage that custom/manual agents do not render the live-agent toast path.

**Step 2: Run tests to verify they fail**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_runtime_config.py tests/test_onboarding_api_completion.py -q
cd ../frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-custom-service.test.tsx src/routes/-history.property.test.tsx
```

Expected: FAIL where the new assertions are not yet covered.

**Step 3: Write minimal implementation**

- Update the relevant tests and any necessary fixtures only.
- Keep the implementation constrained to the existing API shape and the new `updated_at` field.

**Step 4: Run tests to verify they pass**

Run:

```bash
cd backend && ../.venv/bin/pytest tests/test_runtime_config.py tests/test_onboarding_api_completion.py -q
cd ../frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-custom-service.test.tsx src/routes/-history.property.test.tsx
```

Expected: PASS

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.

### Task 6: Full verification and live-session recheck

**Files:**
- No production changes expected

**Step 1: Run backend verification**

Run:

```bash
cd backend && ../.venv/bin/pytest -q
```

Expected: PASS

**Step 2: Run frontend verification**

Run:

```bash
cd frontend && ./node_modules/.bin/vitest run src/routes/-root-shell.test.tsx src/routes/-index.test.tsx src/routes/-onboard.test.tsx src/routes/-dashboard-priority.test.tsx src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-agent-alerts.test.tsx src/routes/-dashboard-custom-service.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx src/components/onboarding/IntakeForm.test.tsx src/components/runtime/RuntimeConfigCard.test.tsx src/components/dashboard/AgentCard.test.tsx src/components/dashboard/CompletionPanel.test.tsx
```

Expected: PASS

**Step 3: Run frontend type-check and build**

Run:

```bash
cd frontend && npm run type-check
cd frontend && npm run build
```

Expected: PASS

**Step 4: Recheck the local live run state**

Run:

```bash
curl -sS http://127.0.0.1:7000/api/runs
```

Expected: live runs either move past bootstrap stages or fail explicitly with a bootstrap error; no agent should remain indefinitely at `5% / Starting`.

**Step 5: Commit**

Workspace note: this directory is not a git repository, so record completion without a commit.
