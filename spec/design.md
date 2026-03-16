# Completion Handoff Visibility Design Document

## Overview

This design adds explicit terminal-run completion data and welcome handoff visibility to the existing OnboardOS backend and frontend. The goal is to preserve the current onboarding orchestration flow while making the post-run state first-class in the API contract and the HR-facing UI.

The design stays within the current in-memory architecture. It does not add database persistence, expand the supported agent tool set, or implement real telephony delivery. Instead, it formalizes terminal outcome data already implied by the orchestration flow and turns the existing mocked welcome handoff into a tracked domain object with observable status.

## Architecture

The feature extends the existing FastAPI in-memory run store and React dashboard/history surfaces.

```text
┌───────────────────────────────────────────────────────────────┐
│ Frontend (React + TanStack Router + TanStack Query)          │
│                                                               │
│ /dashboard/$runId                                             │
│   └─ CompletionPanel reads run.completion_summary and         │
│      run.welcome_handoff                                      │
│                                                               │
│ /history                                                      │
│   └─ Run cards show terminal handoff status and               │
│      allow filtering for complete_with_errors                 │
└──────────────────────────────┬────────────────────────────────┘
                               │ GET /api/runs, GET /api/runs/{id}
                               ▼
┌───────────────────────────────────────────────────────────────┐
│ Backend (FastAPI)                                              │
│                                                               │
│ app/agents/orchestrator.py                                     │
│   └─ decides terminal run status                               │
│      calls completion finalizer                                │
│                                                               │
│ app/services/completion.py                                     │
│   └─ derives completion summary from final agent states        │
│      creates welcome handoff record                            │
│      appends audit events                                      │
│                                                               │
│ app/core/state.py                                              │
│   └─ stores completion_summary and welcome_handoff on run      │
│      broadcasts updates to websocket listeners                 │
└───────────────────────────────────────────────────────────────┘
```

Concrete tech choices:

- Backend remains FastAPI with Pydantic models in `backend/app/models/`.
- Run lifecycle state continues to be stored in `backend/app/core/state.py`.
- Orchestration remains in `backend/app/agents/orchestrator.py`.
- The new completion logic is isolated in a dedicated backend service module to avoid pushing more terminal-state logic into the orchestrator.
- Frontend remains TanStack Router plus TanStack Query in `frontend/src/routes/` and `frontend/src/hooks/`.
- UI rendering stays within the current card-based dashboard and history design language.

## Components and Interfaces

Backend modules and responsibilities:

- `backend/app/models/run.py`
  - Add Pydantic models for `CompletionSummary` and `WelcomeHandoff`.
  - Extend `OnboardingRun` with nullable `completion_summary` and `welcome_handoff`.
- `backend/app/services/completion.py`
  - Own terminal-state derivation and welcome handoff creation.
  - Produce audit log messages for completion and handoff outcomes.
- `backend/app/services/sonic.py`
  - Return structured handoff metadata instead of only printing side effects.
  - Keep the delivery mocked in development and queued in production.
- `backend/app/core/state.py`
  - Add mutation methods to persist completion data onto a run.
  - Reuse existing notifier broadcast behavior after terminal-state updates.
- `backend/app/agents/orchestrator.py`
  - Replace direct terminal-status finalization with calls into the completion service.
- `frontend/src/api/types.ts`
  - Mirror the new backend models.
- `frontend/src/routes/dashboard.$runId.tsx`
  - Render a completion-specific panel for terminal runs.
- `frontend/src/routes/history.tsx`
  - Show welcome handoff status on run cards and expand filter values.
- `frontend/src/components/dashboard/CompletionPanel.tsx`
  - New focused presentation component for terminal outcome and handoff details.

Core backend interfaces:

```python
class CompletionSummary(BaseModel):
    terminal_status: RunStatus
    finished_at: datetime
    total_tools: int
    successful_tools: int
    failed_tools: int
    duration_seconds: float


class WelcomeHandoff(BaseModel):
    status: Literal["queued", "mocked", "skipped", "failed"]
    reason: Literal["missing_phone_number", "run_not_fully_complete"] | None = None
    message_preview: str
    created_at: datetime


def finalize_run_completion(run_id: str, terminal_status: RunStatus) -> None: ...


def build_completion_summary(run: OnboardingRun) -> CompletionSummary: ...


def build_welcome_handoff(run: OnboardingRun) -> WelcomeHandoff: ...
```

Frontend component structure:

```text
frontend/src/
├── api/
│   └── types.ts
├── components/
│   └── dashboard/
│       ├── AuditLog.tsx
│       ├── AgentCard.tsx
│       ├── BlockerNotification.tsx
│       ├── CompletionPanel.tsx
│       └── StatusBadge.tsx
└── routes/
    ├── dashboard.$runId.tsx
    └── history.tsx
```

Core frontend interfaces:

```typescript
export interface CompletionSummary {
  terminal_status: RunStatus
  finished_at: string
  total_tools: number
  successful_tools: number
  failed_tools: number
  duration_seconds: number
}

export interface WelcomeHandoff {
  status: "queued" | "mocked" | "skipped" | "failed"
  reason: "missing_phone_number" | "run_not_fully_complete" | null
  message_preview: string
  created_at: string
}

export interface OnboardingRun {
  // existing fields omitted for brevity
  completion_summary: CompletionSummary | null
  welcome_handoff: WelcomeHandoff | null
}
```

Dashboard rendering contract:

- If `run.completion_summary` is `null`, `CompletionPanel` renders a pending state message.
- If `run.completion_summary` is present, `CompletionPanel` renders terminal outcome totals and `run.welcome_handoff`.
- If `run.welcome_handoff.reason` exists, the component surfaces it as explicit explanatory text.

## Data Models

Existing models used:

- `backend/app/models/run.py`
  - `OnboardingRun.status`
  - `OnboardingRun.completed_at`
  - `OnboardingRun.duration_seconds`
  - `OnboardingRun.agents`
  - `OnboardingRun.audit_log`
- `backend/app/models/agent.py`
  - `AgentStatus.status`
  - `AgentStatus.duration_seconds`
- `backend/app/models/employee.py`
  - `EmployeeCreate.phone_number`
  - `EmployeeCreate.full_name`
  - `EmployeeCreate.manager_name`
  - `EmployeeCreate.start_date`

New fields required on `OnboardingRun`:

- `completion_summary: CompletionSummary | None = None`
- `welcome_handoff: WelcomeHandoff | None = None`

New model fields:

- `CompletionSummary.terminal_status`
- `CompletionSummary.finished_at`
- `CompletionSummary.total_tools`
- `CompletionSummary.successful_tools`
- `CompletionSummary.failed_tools`
- `CompletionSummary.duration_seconds`
- `WelcomeHandoff.status`
- `WelcomeHandoff.reason`
- `WelcomeHandoff.message_preview`
- `WelcomeHandoff.created_at`

Model snippet:

```python
class OnboardingRun(BaseModel):
    # existing fields
    completion_summary: CompletionSummary | None = None
    welcome_handoff: WelcomeHandoff | None = None
```

Run-store mutation shape:

```python
def set_completion_artifacts(
    self,
    run_id: str,
    *,
    completion_summary: CompletionSummary,
    welcome_handoff: WelcomeHandoff,
) -> None: ...
```

No database migration is required because the application currently uses in-memory state only.

Serialization requirements:

- `GET /api/runs`
  - Must include `completion_summary` and `welcome_handoff` for every returned run.
- `GET /api/runs/{id}`
  - Must include the same fields with the same nullability rules.
- WebSocket snapshot and update payloads
  - Automatically include the new fields because they serialize the full `OnboardingRun` model.

## Correctness Properties

Correctness properties define invariant behaviors that must hold for all runs regardless of which specific tool agents succeeded or failed. Each property is stated so it can be exercised directly in automated tests against the in-memory backend and the UI rendering layer.

### Property 1: Terminal Summary Consistency
*For any* onboarding run, `completion_summary` is absent before the run reaches a terminal status and becomes present exactly when the run reaches a terminal status, with totals computed from the final agent states stored on that run.

**Validates: Requirements 1.1, 1.2, 1.4**

### Property 2: API Projection Parity
*For any* stored onboarding run, the serialized `completion_summary` and `welcome_handoff` values returned by `GET /api/runs` and `GET /api/runs/{id}` are structurally identical for that run at the same point in time.

**Validates: Requirements 1.3**

### Property 3: Welcome Handoff Decision Determinism
*For any* terminal onboarding run, the resulting welcome handoff status and reason are determined only by the terminal run status, application environment, and presence of a phone number, and the resulting handoff always includes a non-empty message preview.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

### Property 4: Handoff Audit Traceability
*For any* terminal onboarding run, creation of a welcome handoff record produces an audit entry that states whether the handoff was mocked, queued, skipped, or failed, and includes the skip reason when one exists.

**Validates: Requirements 2.5**

### Property 5: Terminal UI Fidelity
*For any* dashboard or history rendering of an onboarding run, terminal runs display completion and handoff state, non-terminal runs display pending completion messaging, and history filtering treats `complete_with_errors` as an explicit filterable status.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

## Error Handling

Authentication errors:

- No new end-user authentication flow is introduced by this feature.
- If an existing API request fails with an authentication-related error in a future secured deployment, the frontend should continue to use the current request error path and show a non-terminal error state instead of rendering misleading completion artifacts.

Validation errors:

- If backend code attempts to persist an invalid `CompletionSummary` or `WelcomeHandoff`, Pydantic validation should fail inside the backend and the run should not publish malformed fields.
- User-visible behavior: the dashboard keeps showing the existing run state and the audit log should contain a terminal failure event if finalization cannot complete.

Authorization errors:

- No new authorization boundary is added.
- If future route protection is added, completion artifacts should inherit the same access rules as the parent run resource.

System errors:

- If welcome handoff preparation fails after a run has otherwise completed successfully, the System should persist the Completion Summary, persist a `WelcomeHandoff` with status `failed`, append an audit entry explaining the failure, and leave the run terminal status unchanged.
- If completion artifact persistence fails, the System should fall back to a terminal run status with an error audit entry rather than returning partially serialized malformed data.
- If the frontend receives `null` completion artifacts for a terminal run during a transient refetch window, it should render a neutral pending message instead of crashing or showing contradictory success copy.

## Testing Strategy

Tools and libraries:

- Backend: `pytest`, `hypothesis`
- Frontend: `vitest`, `@testing-library/react`
- Integration: `pytest` with FastAPI `TestClient` for API coverage

Unit tests list:

- `backend/tests/test_completion_service.py`
  - summary totals for fully successful, partially successful, and failed runs
  - welcome handoff status selection based on phone number and terminal status
  - audit entry generation for handoff outcomes
- `backend/tests/test_type_contracts.py`
  - frontend type mirror coverage for new models and fields
- `frontend/src/components/dashboard/CompletionPanel.test.tsx`
  - terminal display rendering
  - skipped reason rendering
  - pending non-terminal rendering
- `frontend/src/routes/history.test.tsx`
  - `complete_with_errors` filter option and handoff badge rendering

Property-based tests list:

- `backend/tests/test_completion_properties.py`
  - **Property 1: Terminal Summary Consistency**
  - generate agent-state combinations across 100 iterations minimum
- `backend/tests/test_completion_properties.py`
  - **Property 2: API Projection Parity**
  - generate run snapshots across 75 iterations minimum
- `backend/tests/test_completion_properties.py`
  - **Property 3: Welcome Handoff Decision Determinism**
  - generate terminal-status, environment, and phone-number combinations across 100 iterations minimum
- `backend/tests/test_completion_properties.py`
  - **Property 4: Handoff Audit Traceability**
  - generate handoff outcomes across 75 iterations minimum
- `frontend/src/routes/history.property.test.tsx`
  - **Property 5: Terminal UI Fidelity**
  - generate terminal and non-terminal run fixtures across 50 iterations minimum

Integration tests list:

- `backend/tests/test_onboarding_api_completion.py`
  - `GET /api/runs/{id}` returns terminal completion artifacts
  - `GET /api/runs` and `GET /api/runs/{id}` stay consistent for the same run
  - successful run with phone number yields mocked handoff in development
  - terminal non-success run yields skipped handoff with `run_not_fully_complete`
- `frontend/src/routes/dashboard.$runId.integration.test.tsx`
  - dashboard fetch plus websocket refresh renders completion panel after run finalization

Test file structure tree:

```text
backend/tests/
├── test_completion_properties.py
├── test_completion_service.py
├── test_onboarding_api_completion.py
└── test_type_contracts.py

frontend/src/
├── components/
│   └── dashboard/
│       └── CompletionPanel.test.tsx
└── routes/
    ├── dashboard.$runId.integration.test.tsx
    ├── history.property.test.tsx
    └── history.test.tsx
```
