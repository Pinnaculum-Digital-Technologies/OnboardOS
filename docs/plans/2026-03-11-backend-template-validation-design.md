# Backend Template Validation Design

**Goal:** Enforce template-field consistency for `fill_fields` stages without breaking older free-form templates.

**Context**
- Templates are persisted through `backend/app/services/template_store.py`.
- API create/update both already flow through `TemplateStore`, so validation belongs there.
- Frontend now encourages admins to declare reusable `fields`, but still allows free-text source keys for edge cases.

**Recommended rule**
- If a template has no declared `fields`, allow any `fill_fields` source key.
- If a template has one or more declared `fields`, every `fill_fields` source key must match one of those field keys.
- Destination keys remain unrestricted free text.
- Field keys must be unique after trimming and must not be empty.

**Why this rule**
- Preserves backward compatibility for existing templates and minimal custom templates.
- Makes structured templates enforceable once admins opt into declared fields.
- Avoids duplicating validation between API and storage layers.

**Architecture**
- Add a private validation helper in `TemplateStore`.
- Run validation from both `create_template` and `update_template` before model persistence.
- Raise `ValueError` with specific messages that the FastAPI layer already converts to `400` responses.

**Validation cases**
- Reject duplicate field keys after trim.
- Reject blank field keys or labels after trim.
- When fields exist, reject any `fill_fields` source key not present in declared field keys.
- Continue accepting templates with zero fields and free-form `fill_fields` mappings.

**Testing**
- Store tests for duplicate keys, blank keys, allowed free-form mappings with zero fields, and rejected unknown keys when fields exist.
- API tests for `400` responses and concrete error messages on invalid create/update payloads.

**Non-goals**
- No destination-key validation yet.
- No run-time employee/source-key resolution changes yet.
- No migration or rewrite of existing persisted templates.
