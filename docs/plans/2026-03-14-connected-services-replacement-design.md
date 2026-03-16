# Connected Services Replacement Design

## Summary

Replace the current user-facing `service template + service connection + stage editor` model with a single product concept: **Connected Services**.

A Connected Service is:
- a service name
- a base URL
- a saved authenticated admin session
- a reusable instruction prompt for Nova
- a lifecycle status (`draft`, `auth_required`, `ready`, `reauth_required`, `failed`)

This change simplifies the UI and aligns the product with the intended workflow: connect a service once, describe what Nova should do, and reuse it for onboarding runs.

## Goals

- Remove the confusing template-first mental model from the main UX
- Let admins add any service directly by name, URL, and prompt
- Keep normal login outside the app via Nova live browser takeover
- Make onboarding select ready connected services directly
- Use prompt-led Nova execution instead of stage-led authoring as the default path

## Non-Goals

- Perfect migration of every prior stage-level editing concept into the new surface
- Multi-tenant/cloud deployment redesign
- Full removal of all old backend code in a single pass

## Product Model

### New Primary Object: Connected Service

A Connected Service should become the main object shown to users.

Fields:
- `id`
- `name`
- `base_url`
- `instruction_prompt`
- `status`
- `browser_profile_id`
- `last_verified_at`
- `last_error`
- `created_at`
- `updated_at`

### Statuses

- `draft`
- `auth_required`
- `ready`
- `reauth_required`
- `failed`

### Auth Sessions

Auth sessions remain a separate implementation detail for tracking live setup/authentication attempts, but they should be tied to connected services instead of service connections.

## User Flows

### Admin Setup Flow

1. Open **Connected Services**
2. Click `Add service`
3. Enter:
   - service name
   - base URL
   - instruction prompt
4. Click `Authenticate service`
5. Log in normally in the Nova browser
6. Click `Finish setup`
7. Service becomes `Ready`

### Onboarding Flow

1. Open onboarding
2. Select one or more ready connected services
3. Start run
4. Nova executes each selected service using:
   - the saved authenticated session
   - the saved prompt
   - employee context

## Execution Model

At run time, each selected connected service should provide:
- service name
- base URL
- saved authenticated session/profile
- saved instruction prompt
- employee details

The Nova prompt is built from those values and constrained to the service domain.

Example:

> You are provisioning access in Jira. Use the authenticated admin session already available. Invite Wisdom Musonda (`wisdommusonda2427@gmail.com`) to Jira, add them to Engineering-related access if applicable, and verify they appear in the user directory. Stay within `atlassian.net`.

This replaces the current stage-first authoring model as the primary execution path.

## UI Changes

### Replace `/connections` with Connected Services

The page should become a single workspace for:
- adding a connected service
- editing its prompt
- authenticating/re-authenticating it
- reviewing readiness

Each card shows:
- service name
- URL
- auth status
- last verified time
- prompt preview

Primary actions:
- `Authenticate`
- `Edit prompt`
- `Re-authenticate`

### Simplify Creation Form

Creation form fields:
- service name
- base URL
- instruction prompt

No template picker.
No stage builder.
No stage count/readiness copy in the main UX.

### Simplify Onboarding

Onboarding should list **ready connected services** directly.
Each option shows:
- name
- URL
- readiness/auth status
- prompt preview

There should be no template vocabulary in the main onboarding flow.

## Data Model Direction

### Preferred Backend Model

Introduce a clean `connected_services` table/API and move onboarding onto that contract.

Recommended fields:
- `id TEXT PRIMARY KEY`
- `name TEXT NOT NULL`
- `base_url TEXT NOT NULL`
- `instruction_prompt TEXT NOT NULL`
- `status TEXT NOT NULL`
- `browser_profile_id TEXT`
- `last_verified_at TEXT`
- `last_error TEXT`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

### Run Payload

Replace:
- `service_template_ids`
- `service_connection_ids`

With:
- `connected_service_ids`

Each run should snapshot the connected service metadata and prompt used at execution time.

## Migration Strategy

This should be implemented as a product-level replacement with an incremental backend migration.

### Phase 1
- Add `connected_services` backend model/table/API
- Add prompt field and auth lifecycle
- Keep old template/service-connection code only as compatibility scaffolding

### Phase 2
- Replace `/connections` UI with Connected Services UI
- Replace onboarding selection with connected services selection
- Remove template terminology from the main UI

### Phase 3
- Route Nova execution through connected-service prompts directly
- Stop using template-driven execution in the default path

### Phase 4
- Remove obsolete template/stage code from the primary user flow
- Keep only migration/compatibility pieces that are still necessary

## Risks

- Prompt-led automation is more flexible but less structurally validated than stage-led authoring
- Migration will touch backend contracts, frontend forms, onboarding selection, and run execution
- Existing test fixtures will need broad contract updates

## Why This Is The Right Direction

This design matches the product the user is actually trying to build:
- connect a service
- save a prompt
- let Nova do the work

It removes confusing internal concepts from the interface and makes custom services first-class.
