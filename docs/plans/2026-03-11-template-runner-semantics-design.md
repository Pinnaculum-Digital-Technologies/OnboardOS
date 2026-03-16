# Template Runner Semantics Design

## Goal

Align the generic template runner with the stage semantics already enforced by the editor and backend validation, without changing persistence schema or introducing half-finished execution branches.

## Scope

This slice keeps execution simulated. It improves runtime semantics by making audit messages, `current_step`, and approval blocker descriptions stage-aware and operationally useful.

## Approved Direction

Keep execution simulated but semantically richer. Do not add stage-type-specific browser execution yet.

## Alternatives Considered

### 1. Richer simulated runner
- Improves internal consistency with the stage editor.
- Low risk because orchestration and persistence stay unchanged.
- Best fit for the current maturity of the runner.

### 2. Partial typed execution branches
- Could make the runner feel more realistic.
- Risks shallow pseudo-execution that will need redesign later.
- Adds more behavioral surface than this slice needs.

### 3. Full executor rewrite
- Strongest long-term direction.
- Too large and too coupled for this step.

## Recommendation

Add a small semantic formatting layer inside `backend/app/agents/template_runner.py` that controls:
- stage start audit wording
- agent `current_step`
- approval blocker descriptions

## Stage Runtime Semantics

### `open_page`
- Audit message prefers the stage target if present.
- If target is blank, use the template `start_url` as a fallback.
- `current_step` should be concise, for example `Open page: Admin console`.

### `fill_fields`
- Audit message should include source and destination, for example `Fill fields: employee_email → invitee_email`.
- If target exists, append a scope, for example `in Invite form`.
- `current_step` should stay concise and operational.

### `click_action`
- Audit and `current_step` should use the action target, for example `Click action: Invite member button`.

### `approval`
- Audit should read like `Approval requested: Workspace invite` when a target exists.
- Blocker description priority should be:
  1. `stage.instructions`
  2. `Approval required for <target>`
  3. `Approval required for <service name>`
- `current_step` should clearly indicate waiting for approval.

### `verify`
- Audit should use the verification rule, for example `Verify: Invitation appears`.
- If target exists, append a scope, for example `on Invite results panel`.
- `current_step` should mirror the verification intent in shorter form.

## UI Compatibility

Keep `completed_step` as the stage title. That preserves the existing UI history and stage-completion displays while allowing `current_step` to become more operationally precise.

## Implementation Shape

Add private helpers in `backend/app/agents/template_runner.py` such as:
- `_stage_audit_message(stage, service_template)`
- `_stage_current_step(stage, service_template)`
- `_approval_blocker_description(stage, service_template)`

These helpers should depend only on the stage and template model. No new service layer is required.

## Testing Strategy

Add backend tests that call `run_template_service(...)` directly and assert observable behavior:
- open-page target vs `start_url` fallback
- fill-fields audit/current-step wording
- click-action audit/current-step wording
- approval blocker description priority
- verify audit/current-step wording with optional target

Use the in-memory run state and existing audit/blocker structures. Keep orchestration out of scope.

## Out of Scope

- Stage-type-specific browser execution
- Changes to template schema
- Changes to orchestration threading or run lifecycle
- New audit storage models
