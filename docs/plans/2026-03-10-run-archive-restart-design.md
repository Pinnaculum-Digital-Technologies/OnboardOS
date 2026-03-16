# Run Archive And Restart Design

## Goal

Add production-safe workflow lifecycle controls so HR operators can:

- restart a finished onboarding workflow without losing the original audit trail, and
- remove old workflows from normal working history without permanently destroying them.

## Problem Summary

The current system lets users inspect and monitor onboarding runs, but it has no workflow lifecycle actions once a run is blocked, completed, or failed.

That leaves two operational gaps:

- HR cannot quickly rerun a failed onboarding workflow with the same employee and service selection.
- HR cannot clean up old workflows from the active history view.

The current architecture already has the right foundations for this feature:

- `OnboardingRun` stores the full employee snapshot, agent list, blockers, audit log, completion summary, and handoff state.
- runs are exposed by simple FastAPI endpoints in `backend/app/api/onboarding.py`.
- the UI already centralizes run discovery in `history.tsx` and run inspection in `dashboard.$runId.tsx`.

The safest production path is to preserve audit history and lineage instead of mutating or deleting records in place.

## Recommended Approach

Use clone-and-archive semantics.

- `Restart` creates a brand-new run from the original run's employee snapshot and actual tool list.
- `Delete` becomes a soft archive operation rather than a hard delete.

This is the best production tradeoff because it preserves the original record, avoids mutating completed workflows, and keeps the operator flow simple.

## Alternative Approaches Considered

### 1. Clone + Archive

Recommended.

- restart creates a new run
- archive hides the old run from normal history
- audit lineage is preserved

Pros:

- safest operational behavior
- preserves traceability
- simple UI mental model
- no race with active websocket subscribers on an existing completed run

Cons:

- adds two small lineage fields to the run model

### 2. In-Place Reset + Hard Delete

Rejected.

- restart would clear state on the same run id
- delete would remove the run permanently

Pros:

- superficially simpler

Cons:

- destroys audit continuity
- harder to reason about with active queries and websocket updates
- more dangerous in production

### 3. Attempt-Based Reruns

Deferred.

- a single run would contain multiple attempts beneath it

Pros:

- strongest long-term operational model

Cons:

- much heavier model and UI change than needed for this slice

## Backend Design

### Run Model Changes

Extend `OnboardingRun` with:

- `archived_at: datetime | None`
- `restart_of_run_id: str | None`

Why:

- `archived_at` gives traceable soft-delete semantics
- `restart_of_run_id` gives simple lineage without introducing attempt trees

The original run keeps its:

- status
- agents
- blockers
- audit log
- completion summary
- welcome handoff

### Store Behavior

`RunStore` should gain two new capabilities:

1. `archive(run_id)`
2. `restart(run_id)`

`archive(run_id)` behavior:

- reject missing runs
- reject actively running runs
- set `archived_at`
- append an audit entry such as `Run archived by operator`
- notify subscribers so history and dashboards refresh

`restart(run_id)` behavior:

- reject missing runs
- allow only terminal runs: `complete`, `complete_with_errors`, `failed`
- clone the original employee snapshot
- derive tools from the existing agent list, not role defaults
- create a new run
- set `restart_of_run_id` on the new run
- append lineage audit entries:
  - old run: `Run restarted as <new id>`
  - new run: `Restarted from <old id>`

The restarted run is a normal onboarding run and uses the existing orchestrator path.

### List And Detail Visibility

Archived runs should be excluded from normal `GET /api/runs` responses.

`GET /api/runs/{run_id}` should continue to return archived runs by id, because:

- direct audit lookup should remain possible
- restart lineage references should not dead-end

This keeps history clean without losing traceability.

## API Design

Add two endpoints to `backend/app/api/onboarding.py`:

- `POST /api/runs/{run_id}/restart`
- `POST /api/runs/{run_id}/archive`

### Restart Endpoint

Behavior:

- validate the source run exists
- validate it is terminal
- create the cloned run
- start the background onboarding task for the new run
- return the new run record

Response:

- `200` with `OnboardingRun`

### Archive Endpoint

Behavior:

- validate the source run exists
- allow `blocked`, `complete`, `complete_with_errors`, `failed`
- reject `pending` and `running`
- soft archive the run

Response:

- `204` is sufficient and keeps the client simple

### Error Handling

Use `HTTPException` with explicit messages:

- `Run not found`
- `Only terminal runs can be restarted`
- `Active runs cannot be archived`

## Frontend Design

### Shared Lifecycle Actions

Add one reusable action surface for both history rows and the run dashboard.

Recommended component:

- `frontend/src/components/dashboard/RunLifecycleActions.tsx`

It should render:

- `Restart run`
- `Archive run`

with availability based on current run status.

### History View

Each run row in `history.tsx` should expose:

- `Restart run` when the run is terminal
- `Archive run` when the run is blocked or terminal

Behavior:

- restart shows a confirm dialog, creates the new run, then navigates to `/dashboard/$newRunId`
- archive shows a confirm dialog, archives the run, then removes it from the visible list after query invalidation

### Dashboard View

The dashboard header should expose the same actions when allowed.

Behavior:

- `Restart run` starts the cloned run and navigates to the new dashboard
- `Archive run` archives the current run and redirects to `/history`

### Language

Use production-safe wording in the UI:

- `Restart run`
- `Archive run`

Do not label the action `Delete` in the interface if the backend behavior is only archival.

### Lineage Visibility

Show minimal lineage text in the run summary when `restart_of_run_id` exists:

- `Restarted from a previous run`

Linking to the previous run is optional for this slice. The lineage text itself is enough.

## Data Flow

### Restart

1. User clicks `Restart run`
2. Frontend calls `POST /api/runs/{id}/restart`
3. Backend clones the run and starts a background onboarding task
4. Frontend receives the new run payload
5. Frontend invalidates history queries and navigates to the new dashboard

### Archive

1. User clicks `Archive run`
2. Frontend calls `POST /api/runs/{id}/archive`
3. Backend timestamps `archived_at` and logs the action
4. Frontend invalidates history and run queries
5. Archived run disappears from normal history

## Testing Strategy

### Backend

Add coverage for:

- archived runs being excluded from `list_all()`
- restart cloning employee data and tools correctly
- restart lineage fields and audit entries
- archive eligibility rules
- restart eligibility rules
- API responses for archive and restart

Relevant files:

- `backend/tests/test_state.py`
- `backend/tests/test_type_contracts.py`
- new `backend/tests/test_run_lifecycle_api.py`

### Frontend

Add coverage for:

- history row restart and archive actions
- dashboard header restart and archive actions
- navigation to the new run after restart
- hiding or disabling actions for active runs
- success toasts for restart and archive

Relevant files:

- new `frontend/src/routes/-history-lifecycle.test.tsx`
- new `frontend/src/routes/-dashboard-run-actions.test.tsx`

## Out Of Scope

This slice does not include:

- hard delete
- cancellation of active runs
- attempt-tree UI
- persistence beyond the current in-memory store
- restoring archived runs

## Expected Outcome

After this work:

- HR can safely restart a failed or completed run in one step
- HR can archive blocked or finished runs from normal working history
- audit trails remain intact
- the UI stays clean and production-safe without mutating historical records in place
