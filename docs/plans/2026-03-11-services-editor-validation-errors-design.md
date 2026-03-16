# Services Editor Validation Error Handling Design

**Goal:** Surface backend template validation failures clearly in the `/services` editor with a general banner and targeted inline errors.

**Context**
- Backend now validates template fields and `fill_fields` mappings, returning `400` with concrete messages.
- Frontend create/update mutations currently rely on success toasts and do not preserve form error state.
- The service template editor already owns the local create/update flow, so error handling can stay local to this feature.

**Recommended approach**
- Keep mutation error handling in the `/services` route.
- Parse known backend error strings into a normalized `TemplateFormErrorState`.
- Pass that error state into `ServiceTemplateEditor` and `ServiceTemplateForm`.
- Render both:
  - a form-level error banner for any backend failure
  - inline errors for known cases

**Known mappings**
- `Duplicate template field key` → inline errors on matching `Field N key` inputs
- `Template field key cannot be blank` → inline error on empty `Field N key`
- `Template field label cannot be blank` → inline error on empty `Field N label`
- `Unknown template field key: X` → inline error on `Stage N source field` when its value is `X`
- Unknown messages → banner only

**State flow**
- Route catches create/update mutation failures.
- Route converts the thrown error into `TemplateFormErrorState`.
- Editor forwards the error state and a clear-error callback into the form.
- Form clears specific errors when the affected control changes and clears all errors after a successful submit.

**Why this shape**
- Keeps UI concerns out of shared API hooks.
- Avoids backend contract changes.
- Gives admins precise guidance for the most common configuration errors while preserving a safe fallback path for unexpected failures.

**Testing**
- Form tests for inline duplicate/blank/unknown-source errors.
- Route/editor tests for banner rendering on generic backend failures.
- Test that a successful submit clears prior error state.

**Non-goals**
- No global toast/error framework changes.
- No backend structured error payloads.
- No field-by-field server validation protocol beyond current message parsing.
