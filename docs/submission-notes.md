# Submission Notes

Use this file to keep the pitch aligned with the shipped product.

## One-Sentence Positioning

OnboardOS is an HR onboarding control surface that uses Amazon Nova Act to automate browser-based account setup across admin tools while keeping human review, audit visibility, and completion handoff in one workflow.

## What You Can Claim

- The app supports real Nova Act browser automation when the runtime is configured.
- The demo can run in mock or live mode without changing the UI flow.
- Human-in-the-loop review is a product feature, not an afterthought.
- The dashboard and history views expose audit and handoff outcomes clearly for HR.

## What You Should Not Claim

- Nova 2 Lite currently performs orchestration or permission reasoning
- Nova 2 Sonic currently places real welcome calls
- screenshots are persisted to S3
- the repo contains Bedrock AgentCore execution
- the repo includes a full deployed AWS infrastructure stack

## Recommended Submission Language

### Project summary

OnboardOS shows how Nova Act can solve a real HR operations problem by automating browser-only onboarding workflows across common admin tools. It combines browser automation with review checkpoints, audit visibility, and completion handoff so HR stays in control.

### Innovation angle

- avoids brittle API-only integrations by working directly in browser UIs
- keeps human approval inside the flow
- makes live vs mock readiness explicit so the product is demoable and operational

### Real-world value

- reduces repetitive onboarding work
- reduces missed account setup steps
- creates a reviewable record for HR and managers

## Recommended Demo Angle

Lead with:

- one intake form
- one controlled Nova Act path
- one HITL moment
- one audit-backed completion view

Avoid leading with:

- speculative AWS architecture
- future Sonic features
- reasoning claims that are not in the code

## If Judges Ask About Future Work

Answer directly:

- Nova 2 Lite is the next step for dynamic planning and permission reasoning
- real voice delivery is the next step for the welcome handoff
- durable storage and infrastructure are intentionally out of scope for the current prototype

## Final Submission Package

- Live demo path: one explicit Nova Act-ready tool from the runtime card, ideally Google Workspace with a saved session or visible live sign-in
- Fallback demo path: mock-mode onboarding run that shows runtime readiness, a HITL blocker, the audit log, and the completion handoff
- Final one-sentence pitch: OnboardOS uses Amazon Nova Act to automate browser-based employee onboarding across real admin consoles while keeping human review, audit visibility, and handoff status in one HR-facing workflow.
- Implemented Nova technologies: Amazon Nova Act
