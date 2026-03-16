# Connected Service Nova Onboarding Design

## Summary

Refactor OnboardOS into a simpler Nova Act onboarding hub built around one primary concept: a `Connected Service`.

A Connected Service is:
- a service name
- a base URL
- a saved authenticated admin browser session
- a reusable instruction prompt for Nova Act
- a lifecycle status that tells HR whether the service is launch-ready

The employee onboarding flow should then be equally simple:
1. HR enters the employee details
2. HR selects one or more ready connected services
3. Nova Act uses the saved authenticated session plus the admin-authored prompt to onboard that employee inside each service

This replaces the current template-first mental model as the primary product path.

## Goals

- Make admin-added connected services the primary onboarding path
- Use Nova Act directly for service execution with saved authenticated browser state
- Remove template/stage vocabulary from the main UX
- Give admins a clean setup flow for connecting and reusing services
- Give HR a clean launchpad for starting an onboarding run from one employee form
- Make failures understandable and recoverable, especially around auth bootstrap and browser startup

## Non-Goals

- Rebuild the product into a multi-tenant SaaS platform
- Add cloud deployment or infrastructure work
- Support arbitrary no-auth automation without a saved admin session
- Preserve every old template/stage editor concept in the main user journey
- Remove all legacy code in one pass

## User Model

### Primary Object: Connected Service

Connected Services become the main admin-managed resource.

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

Statuses:
- `draft`
- `auth_required`
- `ready`
- `reauth_required`
- `failed`

### Auth Session

Auth sessions remain an implementation detail for tracking live setup attempts. They should support:
- fresh auth attempts
- retry after failed startup
- visible browser sign-in
- safe capture of a reusable browser profile

They should not silently pin the UI to stale `awaiting_admin` state.

### Run Snapshot

Each onboarding run should snapshot the selected connected services so a later prompt edit or URL change does not mutate an in-flight or historical run.

Each snapshot should include:
- connected service id
- service name
- base URL
- instruction prompt
- browser profile reference
- timestamps relevant to the saved auth state

## User Flows

### Admin Setup Flow

1. Open `Connected Services`
2. Click `Add service`
3. Enter:
   - service name
   - base URL
   - instructions for Nova Act
4. Click `Authenticate`
5. Sign in normally in the visible Nova browser
6. Click `Finish setup`
7. Service becomes `ready`

### Admin Recovery Flow

1. Open `Connected Services`
2. See a service in `failed` or `reauth_required`
3. Click `Retry auth`
4. If the browser cannot stay on the service URL, use `Open service URL`
5. Finish sign-in again
6. Service returns to `ready`

### HR Onboarding Flow

1. Open `Onboard Employee`
2. Fill in the employee details
3. Select one or more ready connected services
4. Review the employee and chosen service prompts
5. Click `Start onboarding`
6. Watch Nova Act execute each selected service
7. Resolve blockers only when the run requests human input

## Architecture

### Backend

The backend should stop treating templates as the primary execution unit for admin-added services.

Core responsibilities:
- `connected_services` persistence and auth lifecycle
- onboarding contract that accepts `connected_service_ids`
- run snapshots for selected connected services
- prompt-led Nova Act execution from connected service records
- recovery-friendly auth bootstrap and retry semantics

Recommended backend modules:
- `backend/app/models/connected_service.py`
- `backend/app/repositories/connected_service_repository.py`
- `backend/app/services/connected_service_manager.py`
- `backend/app/api/connected_services.py`
- `backend/app/agents/connected_service_runner.py`

Compatibility strategy:
- keep current template/service-connection code only as transitional scaffolding
- stop making templates the primary runtime object for newly added services
- preserve minimal aliases only where old tests or data still need them during migration

### Frontend

The frontend should collapse into two primary workspaces:
- `Connected Services`
- `Onboard Employee`

`Connected Services` is the admin workspace for creation, prompt editing, auth status, and retry/re-auth actions.

`Onboard Employee` is the HR launchpad for employee details, service selection, and run start.

The dashboard remains the run console, but it should speak in service-first language rather than template-first language.

## Execution Model

For each selected connected service, the runtime should:
1. load the saved browser profile
2. start Nova Act in a visible or configured browser
3. attach a state guardrail scoped to the service domain
4. compose a single prompt from:
   - service name
   - service URL
   - saved admin instructions
   - employee details from the onboarding form
   - explicit completion criteria
5. run Nova Act against that service
6. capture audit events, blockers, and final status

Example prompt shape:

```text
Connected service: WorkOS
Base URL: https://dashboard.workos.com/
Use the authenticated admin session already available in the browser.
Employee full name: Ada Lovelace
Employee email: ada@example.com
Department: Engineering
Manager: Grace Hopper
Saved instructions:
Invite the employee, assign the correct access, and verify they appear in the admin directory.
Stay within the intended service domain for https://dashboard.workos.com/.
Confirm success only after the requested onboarding work is complete.
```

This is the right match for Nova Act because it keeps the model focused on browser execution, human takeover for login or MFA, and persistent session reuse.

## Auth Reliability Design

The current `about:blank` fallback can remain as a recovery technique, but it should stop being a silent surprise.

Required changes:
- a retry must create a fresh auth attempt instead of reusing stale active session state
- the backend must expose whether auth started on the target URL or fell back to a recovery page
- the frontend must show a clear recovery card when the service URL did not stay open
- the UI must expose `Retry auth` and `Open service URL`
- completing setup should always target the currently selected service, not a stale global auth session

This makes the system honest about what happened and gives the user a way forward instead of a confusing blank tab.

## UI and UX

### Connected Services

The page should feel like a confident operations workspace.

Each service card shows:
- service name
- URL
- auth status
- last verified timestamp
- prompt preview

Primary actions:
- `Authenticate`
- `Retry auth`
- `Edit instructions`

The creation form should only ask for:
- `Service name`
- `Service URL`
- `What should Nova do here?`

### Onboard Employee

The page should become a launchpad with three clear sections:
1. Employee details
2. Ready services
3. Review and launch

The launch panel should summarize:
- employee name
- selected services
- selected prompts
- readiness state
- one primary CTA: `Start onboarding`

### Dashboard

The dashboard should read like a live execution console:
- the active service Nova is working on
- a plain-language audit trail
- blockers when human help is required
- per-service completion or failure outcome

### Tone

The copy should favor:
- `Connected service`
- `Authenticate`
- `Launch onboarding`
- `Nova is provisioning access`

The copy should avoid leaking legacy internal concepts like:
- template
- stage editor
- template readiness

## Data Model Direction

### Preferred Tables

Recommended new tables:
- `connected_services`
- `connected_service_auth_sessions`
- `run_connected_services`

Recommended approach:
- keep `browser_profiles` as the reusable session store
- keep the run-level JSON snapshot strategy if it simplifies migration
- migrate the current `service_connections` shape into the new connected-service contract rather than expanding the old template-first model

### Onboarding Contract

The onboarding API should accept:
- employee details
- `connected_service_ids`

The run response should include:
- selected connected service snapshots
- per-service run state
- completion summary
- welcome handoff metadata

## Failure Handling

Failure handling should be explicit and recoverable.

Cases:
- Auth bootstrap fails before the browser is usable
  - mark service `failed`
  - show exact error
  - offer `Retry auth`
- Browser opens but service page does not stay open
  - show recovery state
  - surface the service URL
  - offer `Open service URL`
- Saved session is invalid
  - mark service `reauth_required`
  - block that service from launch until re-auth completes
- One service fails during onboarding
  - mark run `complete_with_errors`
  - show service-by-service outcomes
- Nova requires human login, MFA, or approval
  - create a blocker
  - allow clean resume after human action

## Testing Strategy

Backend coverage should prove:
- connected-service CRUD and auth lifecycle
- retry auth creates a fresh attempt
- onboarding rejects missing or non-ready services
- runs snapshot selected connected services
- Nova execution uses connected-service prompt + employee context
- per-service failures and blockers are preserved in run state

Frontend coverage should prove:
- connected-services workspace creation and retry flows
- auth recovery UI for `about:blank` or failed startup
- onboarding launchpad only lists ready services
- launch review shows employee + service summary
- dashboard language and state reflect service-first execution

Live verification should prove:
- one real connected service can be authenticated
- the saved browser profile is reused by Nova Act
- Nova can onboard the employee entered in the form

## Rollout Plan

### Phase 1

- Introduce connected-service backend model, repository, and API
- snapshot connected services onto runs

### Phase 2

- replace stale auth reuse with fresh retry semantics
- improve auth recovery UI

### Phase 3

- switch runtime execution to connected-service prompt-led Nova execution
- update onboarding and dashboard to service-first language

### Phase 4

- remove template-first UX from the main path
- leave only minimal compatibility scaffolding

## External References

This design is informed by the Nova Act browser automation model and HITL guidance:
- Nova Act GitHub README: https://github.com/aws/nova-act
- Nova Act user guide: https://docs.aws.amazon.com/nova-act/latest/userguide/what-is-nova-act.html
- Nova Act HITL guide: https://docs.aws.amazon.com/nova-act/latest/userguide/hitl.html
