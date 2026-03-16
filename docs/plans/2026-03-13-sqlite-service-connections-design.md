# SQLite + Service Connections Design

## Goal

Replace in-memory application storage with SQLite and introduce an admin-authenticated service connection model that lets admins log into services normally while Nova Act captures a reusable authenticated browser session.

## Outcome

The system should move from a demo-style in-memory control plane to a durable onboarding platform with:
- persistent runs and audit history
- persistent service templates
- durable service connection metadata
- reusable authenticated service sessions
- explicit re-authentication lifecycle handling

## Recommended Approach

Use SQLite for application state and store actual authenticated browser profile state outside SQLite, referenced through metadata.

This is the best near-term architecture because it fixes durability while avoiding the operational and security downsides of stuffing raw browser session state into database rows.

Alternative approaches considered:
- SQLite-only, including raw browser session blobs: possible, but weaker operationally and harder to secure and evolve
- full Postgres plus managed browser infrastructure immediately: stronger long-term, but heavier than needed for the next milestone

The recommended architecture is SQLite plus external browser-profile persistence.

## Core Domain Split

A service template is not the same as an authenticated service connection.

### Service template

Defines what Nova should do.

Example:
- Slack onboarding template
- GitHub access template
- custom CRM onboarding template

### Service connection

Represents a specific authenticated service instance.

Example:
- Acme Slack Admin Session
- Acme GitHub Org Admin Connection
- Finance CRM Production Admin Connection

This split is required so the system can distinguish between:
- how to automate a service
- whether a real authenticated service instance is ready to use

## Storage Model

### SQLite tables

Recommended tables:
- `service_templates`
- `service_template_fields`
- `service_template_stages`
- `service_connections`
- `browser_profiles`
- `onboarding_runs`
- `run_services`
- `run_blockers`
- `audit_entries`

### `service_connections`

Suggested fields:
- `id`
- `template_id`
- `name`
- `base_url`
- `status` (`draft`, `auth_required`, `ready`, `reauth_required`, `failed`)
- `browser_profile_id`
- `last_verified_at`
- `last_error`
- `created_at`
- `updated_at`

### `browser_profiles`

Suggested metadata fields:
- `id`
- `storage_kind` (`filesystem`, later `agentcore_profile`)
- `storage_path` or external reference
- `encrypted`
- `last_used_at`
- `invalidated_at`
- `created_at`

The actual profile contents should live outside SQLite.

## Admin Service Setup Flow

This is a once-per-service setup flow.

### Flow

1. Admin creates a service connection with:
   - service name
   - base URL
   - setup instructions
   - optional verification instructions
2. App stores the connection as `draft`
3. Admin clicks `Authenticate service`
4. App launches a Nova-backed browser session
5. Admin logs in normally through browser takeover or live view
6. App verifies successful post-login state
7. App persists the reusable browser profile reference
8. Connection is marked `ready`

### Security principle

The admin never pastes passwords into your application.

The system should explicitly instruct the user to log in normally in the browser session. Credentials should remain inside the login flow itself.

## Runtime Architecture

There are two distinct runtime flows.

### 1. Connection setup runtime

Purpose:
- authenticate service access
- verify the session works
- persist a reusable authenticated browser profile

### 2. Onboarding execution runtime

Purpose:
- execute a service template for a new hire using a ready authenticated connection

This means a run should eventually reference a `service_connection_id`, not just a template ID.

## Backend Architecture

Introduce three explicit layers.

### SQLite repository layer

Responsible for durable storage and retrieval of:
- runs
- templates
- blockers
- audits
- service connections
- browser profile metadata

### Browser profile store

Responsible for:
- saving authenticated browser profile state
- loading profile state for reuse
- invalidating expired profiles
- rotating profile storage when needed

This should be an abstraction so the implementation can begin with local encrypted filesystem storage and later move to managed browser profiles.

### Service connection manager

Responsible for:
- creating draft connections
- starting authentication sessions
- marking connections ready
- verifying connections
- marking re-authentication required
- surfacing connection health in the UI

## Connection Health Lifecycle

A service connection should not be modeled as permanently valid.

Recommended statuses:
- `draft`
- `auth_required`
- `ready`
- `reauth_required`
- `failed`

Recommended user-facing copy:
- Authenticate service
- Connection ready
- Re-authentication required
- Last verified X ago

## Risks and Constraints

### Embedded browser limitations

Many services do not behave reliably inside iframes.

Recommendation:
- use a top-level browser session or remote live-view browser instead of assuming iframe embedding will work universally

### Session expiry

Some services will invalidate cookies or require re-authentication after time or policy changes.

Therefore, `ready` should mean:
- verified and usable now
- not guaranteed forever

### MFA, CAPTCHA, device trust

These should be treated as normal human-takeover moments, not as abnormal failures.

### Multi-tenant isolation

Browser profiles must be isolated by workspace or tenant.

Even if the app is currently single-tenant, the architecture should preserve that boundary.

### SQLite ceiling

SQLite is appropriate for:
- single-instance deployments
- local and small production use
- replacing current in-memory state quickly and safely

SQLite is not the final answer for high-concurrency distributed systems, but it is the right next architectural step.

## Recommended Migration Direction

### Phase 1

- move templates and runs to SQLite
- preserve current feature behavior
- add repository layer abstraction

### Phase 2

- add `service_connections`
- add browser profile metadata and connection lifecycle
- add admin authentication/setup UI

### Phase 3

- require ready service connections for execution
- add re-auth and verification flows
- improve production hardening around session storage

## Why This Direction Is Strong

This architecture aligns with how admins actually work:
- they log into services normally
- they expect the platform to reuse that authenticated state safely
- they expect the system to tell them when re-authentication is needed

It also aligns with Nova Act’s strengths:
- browser automation after login
- human takeover during auth and ambiguous moments
- controlled execution within a service-specific browser context
