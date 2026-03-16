# Running Visibility And Custom Service Design

## Goal

Improve operator confidence in live runs by making the active agent unmistakable in the dashboard, then add a safe v1 path for onboarding one custom service through human review.

## Problem

Two usability gaps are hurting the current demo:

1. The dashboard does not clearly communicate which service is actively running. The current UI shows progress bars and status badges, but the active card does not stand out enough.
2. Supported services are hard-coded. HR cannot test a new service without code changes, even if the desired first version is only a manual or review-driven flow.

The result is confusion during a demo. A run can show a very low aggregate percentage such as `2%`, while the backend is actually working as designed.

## Scope

This design covers two sequential changes:

1. Running-card visibility improvements
2. One custom service entry point that immediately routes into human review/manual setup

This does not attempt arbitrary user-authored automation. It also does not attempt a generic workflow builder.

## Design Summary

### 1. Running-card visibility

The dashboard should make the active service visually obvious without requiring the operator to read multiple labels.

Changes:

- `running` agent cards get an orange pulsing border or glow
- `blocked` cards keep an amber border without pulse
- `complete` cards keep a green success border
- `failed` cards keep a red failure border
- the current task block inside the card gets a stronger “active now” treatment
- the dashboard summary should reduce reliance on the misleading average-progress number and instead emphasize current activity

The implementation should prefer explicit UI states over subtle animation. The operator should be able to glance at the dashboard and immediately answer:

- which service is active
- whether it is waiting on a person
- whether it has finished

### 2. Custom service v1

The first version supports one custom service per run.

HR provides:

- service name
- admin URL
- setup notes

The service is represented as a new `custom` tool in the data model. That allows it to appear in the same run lifecycle as built-in services, while still being intentionally limited in behavior.

The agent behavior is deliberately conservative:

- create a `custom` agent card
- log that manual setup has started
- immediately create a human-review or UI-takeover blocker
- show the HR-provided service name and notes in the blocker and dashboard
- after approval, mark the custom service as completed
- after skip, mark it failed or skipped according to existing blocker resolution behavior

This gives the user a practical way to test one custom service without claiming that the system can automate arbitrary websites already.

## Data Model

### EmployeeCreate

Add a new optional field:

- `custom_service: CustomServiceInput | None`

`CustomServiceInput` contains:

- `service_name`
- `admin_url`
- `setup_notes`

Extend `ToolId` with:

- `custom`

Rules:

- if `tools_requested` contains `custom`, `custom_service` must be present
- if `custom_service` is present but `custom` is not selected, the frontend should prevent submission or ignore the custom payload

### AgentStatus

No schema redesign is required. The existing `name`, `tool`, and `current_step` fields are enough.

For custom service runs:

- `tool = "custom"`
- `name = custom_service.service_name`
- `icon = "🧩"` or another distinctive icon

### Run display

The dashboard and plan preview should show the custom service name, not a generic “Custom service” label, wherever possible.

## Frontend Behavior

### Intake

Add an “Add custom service” panel to the onboarding form.

Behavior:

- unchecked by default
- when enabled, reveals fields for service name, admin URL, and setup notes
- automatically includes `custom` in the requested tool list
- removing the custom service removes `custom` from the requested tool list

This stays intentionally single-service for v1.

### Plan preview

When custom service is selected, the plan preview includes the service name as another onboarding track.

### Dashboard

Custom service card:

- uses the same card shell as built-in tools
- shows the custom service name as the agent title
- shows the manual setup step in the task deck
- surfaces notes through blocker text and audit events

## Backend Behavior

### Orchestration

Extend `AGENT_MAP` to include a custom runner.

The custom runner should:

1. set the agent to `running`
2. emit an audit event noting the manual setup start
3. create a `ui_takeover` or equivalent blocker with the custom URL and notes
4. wait for HR resolution
5. complete successfully on approval or fail on skip

This keeps the custom path consistent with the existing HITL system and avoids introducing a second manual workflow model.

### Runtime readiness

No runtime readiness changes are required for v1. The custom service path is manual-first and does not depend on Nova Act credentials.

## Error Handling

- missing custom-service metadata with `custom` selected should fail validation before run creation
- invalid or empty service fields should be rejected by both frontend and backend schemas
- if the manual-review step is skipped, the custom agent should resolve to a failure path with an explicit audit entry

## Testing Strategy

### Frontend

Add targeted tests for:

- running agent card showing explicit active styling or active-state markers
- intake form custom-service fields appearing and affecting the tool list
- plan preview rendering the custom service name

### Backend

Add targeted tests for:

- run creation with `custom` tool and custom metadata
- custom runner creating a blocker with the supplied service details
- approval completing the custom agent path
- skip failing the custom agent path

## Alternatives Considered

### A. Arbitrary custom automation from the UI

Rejected for v1. Too large, too risky, and too easy to overclaim.

### B. Admin-only service registry before custom runs

Reasonable long-term path, but unnecessary for the first testable version.

### C. Purely visual running-state fix with no summary changes

Not ideal. The card pulse helps, but the aggregate `Overall progress` stat would still be misleading during early execution.

## Recommendation

Ship the smallest credible version:

1. make active work obvious in the dashboard
2. support one custom service per run
3. route that custom service into the existing human-review workflow

This gives you a much better demo immediately and creates a safe foundation for adding a second custom service later.
