# Dashboard Live Status Design

## Goal

Make the dashboard surface the live semantic runner message as the primary operational status while preserving stage-title history for auditability and continuity.

## Scope

This slice is frontend-only. It does not change backend contracts or runner behavior. It updates how the dashboard consumes `agent.current_step` and `agent.completed_steps`.

## Approved Direction

Use the semantic runner message as the primary live label. Keep the stage-title-based task rail and completion history intact.

## Alternatives Considered

### 1. Primary semantic status with stable history
- Best operational clarity.
- Uses the new runner semantics directly.
- Minimal risk because API and persistence stay unchanged.

### 2. Dual labels everywhere
- Gives both the semantic message and stage title in every view.
- Adds visual noise and duplicates information.

### 3. Detail-only semantic status
- Leaves cards mostly unchanged.
- Weaker for live monitoring and operator scanning.

## Recommendation

Adopt the first approach.

## UI Behavior

### Agent cards
- The primary live chip should prefer `agent.current_step`.
- The `Current stage` field should prefer `agent.current_step`.
- `Completed`, `Next`, and `Recent completions` should continue using the stage-title task rail derived from `completed_steps`.

### Agent detail panel
- Summary fields should prefer `agent.current_step`.
- Historical lists and activity sections remain unchanged.

### Dashboard focus area
- Focus copy should use `current_step` directly.
- Remove lowercasing or sentence wrapping that degrades already-human-readable semantic messages.

## Functional Tonight Framing

This is the right slice for tonight because it improves operational visibility without destabilizing execution. It does not make the system universally capable of any arbitrary admin UI, but it does make Nova-driven activity legible enough for operators to trust and supervise.

## Testing Strategy

Add frontend tests that prove:
- Agent cards show semantic `current_step` as the live label.
- Agent detail panels show semantic `current_step` in summary fields.
- Dashboard focus copy renders the semantic message directly.
- Existing completed-stage and deep-link behavior remain intact.

## Out of Scope

- Backend API changes
- Runner changes
- Nova Act execution logic
- Universal cross-platform automation claims
