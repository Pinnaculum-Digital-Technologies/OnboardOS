# Demo Script

This script is designed for a short hackathon demo that stays aligned with the current repo.

## Goal

Show that OnboardOS can use Nova Act to automate real browser onboarding work while keeping HR in control through review gates and audit visibility.

## Setup Before Recording

- Start backend on port `7000`
- Start frontend on port `3003`
- Open `/onboard`
- Make sure the runtime readiness panel reflects the demo mode you want
- If showing live mode, confirm one tool is ready with `backend/scripts/check_live_runtime.py`

## 90-Second Flow

### 1. Problem framing

"HR teams repeat the same account setup work across multiple admin consoles. OnboardOS turns one intake form into browser-native onboarding tracks and keeps the approvals and audit trail in one place."

### 2. Runtime readiness

Show the runtime card.

"This panel tells me whether I am in mock rehearsal mode or whether Nova Act is ready to run a real browser path. For a stable demo, I can target one tool instead of trying to automate everything at once."

### 3. Intake

Fill the employee form and show explicit tool selection.

"I capture the employee once, choose the exact tools for this run, and launch."

### 4. Dashboard

Open the new run.

"Now I can see each browser-agent track, any human-review blockers, and the audit events as they happen."

### 5. HITL moment

If a blocker appears:

"This is the human-in-the-loop step. The automation pauses, surfaces context to HR, and only continues after a decision."

If no blocker appears:

"The system is still keeping the review path ready, but this run does not need manual intervention."

### 6. Completion

Show the completion panel and audit log.

"At the end, I get a completion summary, a welcome handoff status, and the full run history without leaving the dashboard."

### 7. History

Open `/history`.

"Every run is preserved with its terminal outcome, so HR can review what happened after the fact."

## What To Say If Asked About Limits

- "Planning is currently static role-based logic, not Nova 2 Lite reasoning yet."
- "The welcome handoff is mocked or queued today; it is not a live Sonic phone call in this repo."
- "The core Nova Act story is real browser automation plus human review, and that is the part we are proving here."
