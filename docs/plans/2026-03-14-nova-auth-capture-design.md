# Nova Auth Capture Design

**Goal**
Add a real admin authentication flow for service connections so an admin can log in normally through a Nova-backed browser session, capture a reusable filesystem browser profile, and mark the connection ready without pasting credentials or profile paths into the app.

**Summary**
This design introduces a dedicated auth-session lifecycle for service connections. Instead of treating `start-auth` as a status flip and `complete-auth` as a manual profile-path entry, the backend will create a real Nova browser session for the connection URL, track that auth attempt in SQLite, and finalize a captured filesystem browser profile when the admin completes login. The frontend will present this as a guided setup flow: create connection, authenticate service, finish setup.

**Approach**
We will use filesystem-backed browser profiles first. SQLite remains the durable source of truth for app state and metadata, while profile contents stay on disk and are referenced from the database. This keeps the implementation practical now while remaining compatible with a later AgentCore-based profile backend.

## Architecture

### New auth-session concept
Introduce `connection_auth_sessions` as a durable record of each service-auth attempt. Each session belongs to a `service_connection` and tracks its lifecycle (`pending`, `awaiting_admin`, `captured`, `failed`, `expired`), the service start URL, the profile directory, and any last error.

### Backend responsibilities
- `POST /service-connections/{id}/start-auth`
  - create auth-session row
  - create or reserve a filesystem profile directory
  - bootstrap a Nova browser at the connection `base_url`
  - mark the connection/session as awaiting admin login
  - return session metadata the UI can use
- `POST /service-connections/{id}/complete-auth`
  - validate that the auth session/profile directory exists
  - persist/update the `browser_profiles` row
  - mark the `service_connection` as `ready`
  - mark the auth session as `captured`

### Runtime behavior
Reuse the existing Nova runtime bootstrap path in `backend/app/agents/nova_runtime.py`. Authentication setup should use a dedicated connection/session profile directory, run non-headless, and rely on human takeover for credentials, MFA, and any SSO/CAPTCHA work. For this first slice, verification can remain pragmatic: ensure the profile directory is non-empty and the session finished cleanly.

### Frontend UX
Replace the manual profile-path entry flow with a guided connection setup:
1. Create connection
2. Authenticate service
3. Finish setup

The UI should explicitly instruct the admin to log in normally in the opened browser. Passwords and profile paths should not appear in the normal workflow.

## Risks and constraints
- This slice does not yet add a full browser streaming UI. It assumes Nova/HITL setup is sufficient for local execution.
- Auth sessions should be conservative: one active auth session per connection, explicit timeout handling, and clear failure states.
- Verification is intentionally lightweight in v1. Strong post-login semantic checks can come later.

## Testing strategy
- Backend unit/API tests for auth-session creation, connection state transitions, browser-profile persistence, and duplicate-session prevention.
- Frontend tests for the new connection workflow, removal of manual profile-path UX, and auth/finish-setup actions.

## Outcome
This moves service setup from a metadata stub to a real, reusable admin-authentication flow and sets the stage for true production-ready connection management.
