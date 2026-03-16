# Stage Semantics Validation Design

## Goal

Tighten service-template stage authoring so each stage type carries clear execution intent and invalid stage configurations are rejected before they reach the runner.

## Scope

This slice keeps the current template schema and single `fill_fields` mapping model. It improves validation, editor labeling, and stage semantics without redesigning storage or rewriting the generic runner.

## Approved Direction

Use one `fill_fields` mapping per stage for now. That keeps the current form state, validation shape, backend contract, and runner assumptions stable while making stage intent more explicit.

## Alternatives Considered

### 1. One mapping per stage
- Keeps the current UI and payload shape intact.
- Simplifies validation and execution semantics.
- Requires admins to add another stage for another field pair.

### 2. Multiple mappings per stage
- Better bulk authoring UX.
- Requires array-based mapping state, more complex error indexing, and clearer execution semantics.
- Too much surface area for this slice.

### 3. Hybrid advanced mode
- Could provide a gradual path later.
- Adds mode complexity now without solving an immediate execution gap.

## Recommendation

Proceed with one mapping per stage and add explicit stage-type validation plus stage-aware editor labels.

## Stage Semantics

### `open_page`
- Required: `title`
- Optional: `target`
- Meaning: navigate to a page or admin area
- Runtime behavior: if `target` is blank, fall back to template `start_url`

### `fill_fields`
- Required: `title`, one source field, one destination field
- Optional: `target`
- Meaning: place one known value into one destination field
- Runtime behavior: `target` scopes the form or section being filled

### `click_action`
- Required: `title`, `target`
- Meaning: click or trigger a visible control
- Runtime behavior: `target` is the button, link, or selector hint

### `approval`
- Required: `title`
- Optional: `target`
- Meaning: pause for human review or approval
- Runtime behavior: `target` describes what is being approved

### `verify`
- Required: `title`, `verification_rule`
- Optional: `target`
- Meaning: confirm a result after setup
- Runtime behavior: `target` narrows what artifact or area is being verified

## Validation Rules

### Client preflight
Continue using `TemplateFormErrorState` and add stage-specific control errors:
- `fill_fields` rejects empty source or destination
- `click_action` rejects empty `target`
- `verify` rejects empty `verification_rule`
- `open_page` allows empty `target`
- `approval` adds no new required fields beyond the existing title

Suggested control IDs:
- `stage-0-target`
- `stage-0-mapping-0-source`
- `stage-0-mapping-0-destination`
- `stage-0-verification-rule`

### Backend save-time validation
Mirror the same stage-specific requirements in the template store so invalid payloads still fail with `400` even if the client is bypassed.

## Editor UX

The editor should stop using a generic `target` label for every stage. Instead, use stage-aware labels:
- `open_page`: `Open page target`
- `fill_fields`: `Form or section`
- `click_action`: `Action label or selector`
- `approval`: `Approval subject`
- `verify`: `Evidence target`

Add brief helper text where intent is ambiguous, especially for `fill_fields`, `click_action`, and `verify`.

## Runner Impact

The runner contract stays stable. This slice only sharpens authoring semantics:
- `open_page.target` becomes a navigation hint
- `fill_fields.target` scopes the fill context
- `click_action.target` identifies the action to click
- `approval.target` improves blocker wording
- `verify.target` narrows what is being checked

No executor redesign is required in this slice.

## Testing Strategy

### Frontend
- Add failing tests first for stage-aware target labels
- Add failing tests first for local stage validation blocking submit
- Verify inline errors render on matching stage controls

### Backend
- Add failing tests first for create/update `400` responses on invalid stage configurations
- Add store-level tests for stage-specific validation paths

### Final verification
- Focused Vitest suite for services editor
- Backend targeted pytest for template store and templates API
- Full frontend type-check and build

## Out of Scope

- Multi-mapping `fill_fields`
- New stage types
- Runner architecture changes
- Template schema migrations
