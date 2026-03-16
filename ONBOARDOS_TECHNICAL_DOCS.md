# OnboardOS Technical Documentation

This document describes the current shipped architecture of OnboardOS as it exists in this repository on March 11, 2026. It is intentionally scoped to implemented behavior and explicit near-term limits.

## 1. Product Summary

OnboardOS is an employee onboarding orchestrator for HR teams. It collects employee details once, expands that intake into service-template setup tracks, runs those tracks through browser automation, and keeps review actions, audit events, and completion handoff visible in one dashboard.

The core product story is:

- browser-native automation with Amazon Nova Act
- human-in-the-loop review when access changes need judgment
- audit visibility during and after the run
- a clean HR-facing control surface

## 2. Current Architecture

### Frontend

- React 18 + Vite
- TanStack Router for file-based routing
- TanStack Query for API state
- Framer Motion plus custom UI components for dashboard presentation

Primary routes:

- `/` landing page
- `/onboard` intake form plus runtime readiness controls
- `/services` template management for built-in and custom services
- `/dashboard/$runId` live run view
- `/history` past runs and terminal outcomes

### Backend

- FastAPI
- Pydantic models for API contracts
- in-memory run store
- background-task orchestration
- WebSocket notifications for live run refresh

Primary endpoints:

- `POST /api/onboard`
- `GET /api/templates`
- `POST /api/templates`
- `GET /api/runs`
- `GET /api/runs/{run_id}`
- `GET /api/runs/{run_id}/log`
- HITL callback routes and run WebSocket updates

## 3. Agent Execution Model

### Template coverage

The repo currently seeds three built-in onboarding templates:

- Google Workspace
- Slack
- GitHub

### Planning behavior

Planning is currently deterministic, not model-driven.

- Built-in service templates are stored in a JSON-backed template store.
- HR can select explicit service templates in the intake form.
- The backend snapshots selected templates into each run for historical stability.

This means the app does not currently use Nova 2 Lite for orchestration or permission reasoning.

### Execution behavior

The backend supports two execution paths today:

- hardcoded legacy tool agents for the original built-ins
- a generic template runner for template-backed service stages

The generic template runner currently supports structured stage types such as:

- `open_page`
- `fill_fields`
- `click_action`
- `approval`
- `verify`

Approval stages currently create blockers and surface them in the existing dashboard flow.

## 4. Human-in-the-Loop

OnboardOS surfaces blockers in the dashboard as explicit review items. The operator can continue or skip based on the tool state and the callback response.

What is implemented:

- blocker cards in the dashboard
- per-run review queue
- backend callback handling
- blocker resolution reflected in the run state and audit log

What is not implemented:

- durable blocker persistence beyond the in-memory store
- long-term screenshot storage in S3

Screenshots associated with blockers are currently rendered inline in the app state for operator visibility.

## 5. Completion and Welcome Handoff

Terminal runs persist two completion artifacts:

- `completion_summary`
- `welcome_handoff`

### Completion summary

For terminal runs, the backend stores:

- terminal status
- finish time
- total tools
- successful tools
- failed tools
- duration

### Welcome handoff

The backend generates a welcome script and records the handoff outcome.

Current behavior:

- development: `mocked`
- production: `queued`
- partial or failed runs: `skipped` or `failed` depending on the reason

Important limitation:

- This is not a real Nova 2 Sonic voice pipeline today.
- The current implementation does not place a phone call.
- The generated script is stored as `message_preview` so the UI can show what would be sent.

## 6. Audit and Observability

Each run keeps an in-app audit log. This is the primary audit surface used by the dashboard and history views.

Production-only best-effort behavior:

- `backend/app/services/audit.py` can export events to CloudWatch Logs when `boto3` is installed and the app is running in production

Not implemented in this repo:

- S3 persistence for screenshots or session recordings
- CloudWatch dashboards or alarms
- distributed tracing

## 7. Runtime Configuration

The runtime readiness panel in the frontend is backed by `backend/app/services/runtime_config.py`.

It reports:

- whether `nova-act` is installed
- whether `NOVA_ACT_API_KEY` is configured
- whether `GITHUB_ORG` is set when GitHub is selected
- whether each built-in tool is in `not_ready`, `saved_session`, or `live_auth`
- whether at least one tool is live-ready

Supporting scripts:

- `backend/scripts/check_live_runtime.py`
- `backend/scripts/setup_sessions.py`

## 8. Security and Secrets

The current repo supports a pragmatic local-development setup:

- environment variables for runtime control
- optional hooks for AWS-style secret usage
- mock secrets mode for local work

This repo does not include a full AWS deployment stack for secret rotation, agent isolation, or managed execution.

## 9. Storage and Durability

Current storage model:

- in-memory run store
- local session directories for Nova Act browser profiles
- local `.env` persistence through the runtime settings UI when enabled

Tradeoff:

- this is lightweight and demo-friendly
- it is not durable across backend restarts

## 10. What the Hackathon Demo Can Claim

Safe claims:

- OnboardOS uses Amazon Nova Act to automate browser-based onboarding tasks
- HR can choose mock or live Nova Act execution depending on runtime readiness
- HITL review is built into the workflow
- the app exposes audit events, completion summaries, and welcome handoff status

Unsafe claims unless you implement them later:

- Nova 2 Lite already plans the workflow
- Nova 2 Sonic already delivers real welcome calls
- screenshots are stored in S3
- the system runs on Bedrock AgentCore
- the repo contains deployed AWS infrastructure for the full architecture

## 11. Recommended Judge Demo

1. Open `/onboard`
2. Show the runtime readiness panel
3. Choose one explicit tool to keep the demo controlled
4. Start the run
5. Show live progress and any HITL blocker
6. Resolve or explain the blocker
7. Show completion summary, welcome handoff status, and audit trail
8. Show the same run in `/history`

## 12. Verification Snapshot

Latest verified checks in this workspace:

- backend: `../.venv/bin/pytest -q`
- frontend tests: targeted Vitest suites for onboarding, history, completion, runtime, and landing copy
- frontend types: `npm run type-check`
- frontend build: `npm run build`

## 13. Near-Term Gaps

If the goal is a stronger hackathon submission, the highest-value next steps are:

1. Configure one real Nova Act path end to end and rehearse it
2. Keep public copy aligned with mock-vs-live reality
3. Add a small reasoning layer only if Nova 2 Lite access and time exist
4. Replace the welcome-handoff mock with a real delivery path only if telephony access exists
