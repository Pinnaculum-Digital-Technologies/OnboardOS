# Nova-Only Runtime Enforcement Design

## Summary

OnboardOS already reaches Nova Act in live mode, but the product still exposes mock/manual escape hatches and does not make live failures obvious. This design removes those escape hatches, enforces live-readiness before a run can start, and adds explicit backend and frontend failure signals so a stalled Nova Act run is visible instead of looking dormant.

## Goals

- Remove mock execution as a supported product mode.
- Prevent onboarding runs from starting unless every selected tool is Nova Act-ready.
- Remove the current manual-only custom-service path until it has a real Nova-backed implementation.
- Add clear backend diagnostics around Nova Act session startup, prompt execution, retries, and failures.
- Show toast/snackbar feedback when create-run requests fail, when run polling or websocket refresh fails, and when an active live run stops changing for too long.

## Non-Goals

- Add Bedrock/Nova text-model planning or orchestration in this slice.
- Reintroduce generic custom services before they are actually Nova-backed.
- Change the completion/handoff work that already shipped unless it is needed for the new failure states.

## Current-State Findings

- `POST /api/onboard` accepts any supported tool list and starts the run immediately.
- `AGENT_EXECUTION_MODE` still supports `"mock"` and `"auto"`.
- `should_use_real_agent()` falls back silently whenever the runtime is not ready.
- The built-in tool agents still contain `_run_mock_*` branches.
- The custom-service path is manual-only and never touches Nova Act.
- The frontend has a global toaster, but onboarding/runtime/dashboard errors are mostly inline text or silent polling failures.
- The dashboard shows agent progress, but it does not warn when an active run stops changing for an abnormal amount of time.

## Approved Approach

Use a strict Nova-only architecture:

1. Narrow the runtime contract so live Nova Act execution is the only supported execution path.
2. Fail fast at run creation when the selected tools are not live-ready.
3. Remove manual/mock branches from agent execution.
4. Add explicit Nova Act diagnostics in the backend audit trail and server logs.
5. Surface network failures and stalled active runs with frontend toasts.

## Architecture

### 1. Runtime Contract

The runtime config remains as the control plane for credentials, browser visibility, and readiness, but not for choosing between live and mock execution. The `agent_execution_mode` field is retained only to avoid a wider API break, but it becomes a single-literal Nova-only value. Tool readiness modes change from `mock_only | saved_session | live_auth` to `not_ready | saved_session | live_auth`.

This keeps the current dashboard/runtime wiring mostly intact while making the contract truthful: tools are either ready for live Nova Act, ready after sign-in, or blocked by missing setup.

### 2. Run Preflight

Before creating a run, the backend validates the resolved tool list against live-readiness rules:

- `nova-act` package must be available
- `NOVA_ACT_API_KEY` must be present
- per-tool preflight requirements must pass
- unsupported tool types such as `custom` must be rejected

If any selected tool is not ready, `POST /api/onboard` returns `422` with a concise, user-facing error message. The run is not created. This prevents “known bad” runs from entering the dashboard and pretending to be active.

### 3. Agent Execution

Each built-in agent becomes Nova-only. The mock branches are removed. If an agent somehow reaches execution without a valid live runtime, it fails immediately with a concrete runtime error and an audit entry that names the missing prerequisite.

The current manual custom-service runner is removed from orchestration for now. The intake no longer submits `custom`, and the backend rejects it defensively if a stale frontend still tries.

### 4. Nova Act Diagnostics

The live-run caveat is not that the API key is dormant; it is that the product gives poor visibility once a workflow run has been created. To fix that, the backend logs each major Nova boundary:

- Nova session starting
- live-auth takeover requested
- first page-ready prompt started/completed
- action prompt started/completed
- retry attempt triggered
- classified client/server/execution failure

These signals should be written to the run audit log and mirrored to server stdout with enough detail to diagnose where the live flow stopped without exposing secrets.

### 5. Run Freshness / Stall Detection

An active run needs a first-class freshness signal. Add `updated_at` to `OnboardingRun` and update it on every state mutation: status changes, agent progress, blocker creation/resolution, audit entries, and completion artifacts.

On the frontend, the dashboard tracks how long an active run has gone without any `updated_at` change. If the run is still `pending`, `running`, or `blocked` and there has been no change beyond a threshold, the UI fires a warning toast once per stall episode. This distinguishes “Nova is still working” from “the live flow likely stalled.”

### 6. Frontend Error Surfacing

The frontend should treat transport and validation failures as top-level UX events, not inline trivia:

- Create-run failures: error toast with the backend validation message.
- Runtime-config failures: error toast on save/load failure.
- Run polling failure: error toast when the dashboard cannot refresh a live run.
- Websocket disconnect/error: warning toast that live updates are degraded and polling is now the fallback.
- Stall condition: warning toast with the current agent name and step.

Inline error text can remain as a secondary cue, but the toast is the primary signal the user asked for.

## UI Changes

### Runtime Card

- Remove the execution-mode selector.
- Replace mock-oriented copy with Nova-only readiness language.
- Show “All selected live agents ready”, “Partially ready”, or “Configuration required”.
- Show per-tool pills as `Needs setup`, `Saved session`, or `Live sign-in`.

### Intake

- Remove the manual custom-service block.
- Disable or reject tool selections that are not Nova-ready for the selected run.
- Show a clear note that only Nova-backed services can be launched.

### Dashboard

- Keep the active-card visibility work that already shipped.
- Add toast-driven failure/stall feedback.
- Optionally add a small inline “last live update” label near the current-focus summary to reinforce the stall signal.

## Data Model / API Impact

- `AgentExecutionMode` becomes Nova-only.
- `RuntimeToolMode` replaces `mock_only` with `not_ready`.
- `ToolId` removes `custom` for the active product contract.
- `EmployeeCreate.custom_service` is removed from the active API contract.
- `OnboardingRun` gains `updated_at`.
- `POST /api/onboard` may now return `422` when the tool selection is not fully live-ready.

## Testing Strategy

### Backend

- Type-contract tests for narrowed unions and new `updated_at`.
- Runtime preflight tests covering missing API key, missing GitHub org, and rejected unsupported tools.
- API tests asserting `POST /api/onboard` returns `422` instead of creating a run when live prerequisites are missing.
- Agent tests asserting there is no mock fallback branch and runtime failures become explicit failed results.
- State-store tests confirming `updated_at` changes on every mutation.

### Frontend

- Runtime card tests for Nova-only copy and status pills.
- Intake tests for removal of custom-service controls and create-run error toasts.
- Dashboard tests for polling failure toasts and stall-warning toasts.
- Type-check/build verification after the contract changes.

## Risks

- Narrowing the API contract touches both backend and frontend types, so stale fixtures will fail until updated.
- Removing custom service is a temporary product regression, but it is necessary to make the system truthful to the Nova-only requirement.
- Stall detection can be noisy if the threshold is too low. The first version should use a conservative threshold and only toast once per unchanged interval.

## Follow-On Work

- Reintroduce custom services only after a generic Nova-backed agent design exists.
- Add real Nova text-model planning once Bedrock/Nova model integration is defined and credentialed.
