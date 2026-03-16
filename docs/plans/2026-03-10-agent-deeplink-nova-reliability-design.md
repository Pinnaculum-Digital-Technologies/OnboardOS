# Agent Deep-Link And Nova Reliability Design

## Goal

Make live onboarding runs trustworthy and easy to inspect by:

- fixing the current silent Nova Act stall during browser bootstrap,
- showing GitHub-Actions-style agent stages directly on the dashboard,
- letting users deep-link into one agent's detailed progress without leaving the run workspace,
- surfacing stalls and failures with explicit inline state plus toast notifications.

## Problem Summary

The current backend is receiving requests and creating real live runs, but those runs stall before the first meaningful Nova Act progress update.

Observed behavior from the current system:

- `/health` is healthy and `/api/runtime/config` reports `agent_execution_mode="nova_act"` with `live_agent_ready=true`.
- `/api/runs` shows active live runs in `running` status.
- Each affected live agent reaches only `progress=5` and `current_step="Starting"`.
- The audit trail stops after `"<Tool> agent started"`.
- The backend process accumulates long-running child processes invoking Playwright install commands.

The root cause is the Nova Act SDK bootstrap path on Linux. In the installed SDK:

- Nova Act uses Playwright as the browser runtime.
- On Linux, the SDK's `should_install_chromium_dependencies()` path returns `True`.
- Unless `NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL` is set, startup attempts to run `playwright install chromium --with-deps`.
- In this environment, that bootstrap path is hanging before the agent reaches the first post-start progress update.

This means the API key is not dormant. The live path is being selected, but the browser bootstrap is not becoming an explicit tracked phase or explicit failure.

## Recommended Approach

Keep the current route structure and Nova Act integration, but make browser bootstrap a first-class tracked phase and reduce user friction by keeping agent drill-down inside the same dashboard route.

This design has four parts:

1. Backend bootstrap hardening
2. Agent activity contract updates
3. Dashboard deep-link focus mode
4. Stall and failure notifications

Servo is not part of this design because the current Nova Act SDK is Playwright-based and does not expose a Servo runtime path.

## Backend Design

### 1. Browser Bootstrap Must Be Explicit

Each live agent should emit real status transitions before and around Nova Act startup.

Instead of:

- `Starting`

The live path should move through:

- `Bootstrapping browser`
- `Opening admin console`
- `Waiting for sign-in` when human auth is required
- task-specific stages after the browser is ready

These stage names should be written into `current_step` so the frontend can render them directly.

### 2. Skip Redundant Playwright Install

`configure_nova_act_environment()` should set:

- `NOVA_ACT_API_KEY`
- `NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL=true`

This keeps Nova Act from re-running Playwright browser installation on each live agent startup when the browser binaries are already present.

### 3. Add Structured Bootstrap Wrapper

The live agents should stop constructing `NovaAct(...)` inline with no explicit stage control.

Instead, `nova_runtime.py` should own a structured bootstrap helper that:

- configures the Nova environment,
- sets a logs directory for Nova Act traces,
- updates the agent to a bootstrap stage before startup,
- attempts browser/session startup,
- records an audit event on success,
- converts timeout or startup errors into explicit runtime failures.

This wrapper should return a real `NovaAct` session only after the browser is ready.

### 4. Fail Fast On Bootstrap Timeout

If browser startup or session initialization does not complete within a bounded time window, the agent should fail explicitly instead of remaining at `5%`.

Expected failure examples:

- `Nova Act browser bootstrap timed out`
- `Nova Act browser startup failed`

When this happens:

- the agent status becomes `failed`,
- the error is stored on the agent,
- an audit event is written,
- the frontend receives the update through the existing websocket invalidation flow.

## Agent Contract Design

To support better monitoring, each agent should track when it last changed state.

Add:

- `updated_at: string`

to the backend `AgentStatus` model and mirror it in the frontend type contract.

`RunStore.update_agent()` should refresh `updated_at` on every agent mutation.

This enables:

- `Updated 14s ago` on cards,
- stall detection based on actual agent state age,
- focused detail views without scraping timestamps out of the audit log.

No broader agent-state rewrite is needed. Existing fields remain sufficient:

- `status`
- `progress`
- `current_step`
- `completed_steps`
- `error`
- `duration_seconds`

## Frontend Design

### 1. Agent Cards Become Stage Summaries

Each agent card should render like an enterprise workflow stage, closer to GitHub Actions than a product feature tile.

Always-visible summary:

- service name
- state dot
- current stage
- last update age
- completion count or error summary

State dot language:

- orange pulsing for `running`
- green for `complete`
- red for `failed`
- amber for `blocked`
- gray for `queued`

The card should keep the current visual-state attributes used by tests, but reduce ambiguity about whether work is actually progressing.

### 2. Deep-Link Focus On The Same Route

The dashboard route should accept a query param:

- `/dashboard/$runId?agent=gsuite`

Clicking `View details` on a card should update that query param instead of navigating to a separate route.

When present, the dashboard should render a focused agent detail section in the same workspace. That section should show:

- the selected service name,
- current stage,
- completed stages,
- error or blocker status,
- recent audit entries for that agent only.

This preserves context and makes debugging shareable and bookmarkable without forcing the user into a new page.

### 3. Toasts For Stall And Failure

The dashboard should watch the selected run's agents for two cases:

- a running agent whose `updated_at` exceeds a stall threshold,
- an agent that transitions to `failed`.

When either happens, show a toast with a human-readable message.

Examples:

- `Google Workspace is taking longer than expected`
- `GitHub could not start Nova Act`

To avoid noise:

- only toast once per agent per stall/failure state,
- reset stall state if a new agent update arrives,
- keep the inline card error visible even after the toast disappears.

The existing Sonner setup is sufficient for this.

## Data Flow

1. User starts a run.
2. Backend chooses live mode and starts the first real agent.
3. Agent updates to `Bootstrapping browser` and writes an audit event.
4. Nova Act bootstrap succeeds or fails explicitly.
5. If successful, the agent proceeds into the live admin workflow and writes further step updates.
6. Frontend invalidates queries through the existing websocket events.
7. Dashboard cards update their stage dot, timestamps, and detail links.
8. If the agent stalls or fails, a toast appears and the focused detail section explains what happened.

## Testing Strategy

### Backend

Add regression coverage for:

- `configure_nova_act_environment()` setting `NOVA_ACT_SKIP_PLAYWRIGHT_INSTALL=true`
- bootstrap helper timeout/error conversion
- explicit bootstrap audit messages
- `AgentStatus.updated_at` refreshing on mutation

Relevant files:

- `backend/tests/test_nova_runtime.py`
- `backend/tests/test_state.py`
- `backend/tests/test_orchestrator.py`
- `backend/tests/test_type_contracts.py`

### Frontend

Add route/component coverage for:

- deep-link focus mode on `/dashboard/$runId?agent=...`
- card state-dot/stage rendering
- stall toast behavior
- failure toast behavior

Relevant files:

- `frontend/src/routes/-dashboard-priority.test.tsx`
- a new `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- `frontend/src/components/dashboard/AgentCard.test.tsx`

## Out Of Scope

This slice does not include:

- replacing Nova Act,
- adopting Servo,
- splitting agent details into their own route,
- building arbitrary new-service automation,
- full runtime architecture changes outside the current dashboard and live-agent flow.

## Expected Outcome

After this work:

- live Nova Act runs will either advance beyond bootstrap or fail explicitly,
- the dashboard will show which stage each agent is in,
- a user can focus one agent without leaving the run workspace,
- silent `5%` stalls will be replaced by visible warnings or failures.
