# Services Editor Client Preflight Validation Design

**Goal:** Catch obvious template configuration problems in the services editor before making a network request, while reusing the existing banner + inline error model.

**Context**
- The services editor already renders structured `TemplateFormErrorState` from backend validation messages.
- Route-level create/update flows already parse server errors and clear them on success.
- The current gap is avoidable round trips for missing required service fields and simple template validation mistakes that can be derived locally.

**Recommended approach**
- Add submit-time client preflight validation only.
- Reuse the same `TemplateFormErrorState` used for backend errors.
- If preflight returns errors, do not call the mutation.
- If preflight passes, proceed with the mutation and keep server-side parsing as fallback.

**Rules to validate locally**
- Required service fields:
  - `service-name`
  - `service-slug`
  - `service-url`
- Template-field rules:
  - duplicate field keys
  - blank field keys
  - blank field labels
- Stage rules:
  - unknown `fill_fields` source key when declared fields exist

**Why this shape**
- Fast feedback without adding noisy live validation.
- No new UI model; existing banner and inline rendering already supports these errors.
- Keeps backend validation authoritative while reducing unnecessary requests.

**State flow**
- Route runs `validateTemplateInput(payload)` before `mutateAsync`.
- If validation returns an error state, route stores it and exits early.
- Form continues to clear targeted errors through existing `onClearErrors` hooks.
- Server errors still override after a real submission attempt.

**Testing**
- Route tests proving invalid payloads do not call `mutateAsync`.
- Form or route tests proving missing required fields and duplicate keys render inline.
- Success-after-fix test proving preflight errors clear and submit proceeds.

**Non-goals**
- No live validation while typing.
- No browser-native validation dependency.
- No broader workflow validation beyond the current backend-backed template rules and required top-level fields.
