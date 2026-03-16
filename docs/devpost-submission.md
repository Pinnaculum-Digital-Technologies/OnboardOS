# Devpost Submission Copy

This file is a field-ready submission pack for a standard Devpost project form. It is aligned with the shipped product in this repo as of March 10, 2026.

Reference for standard Devpost submission fields:

- Project name
- Tagline
- Project story
- Built with tags
- Try it out links
- Image gallery
- Video demo link

## 1. Recommended Project Name

OnboardOS

## 2. Recommended Tagline

HR onboarding powered by Amazon Nova Act, with human review, audit trails, and browser-native account setup.

## 3. Alternate Taglines

- Browser-native HR onboarding automation with Amazon Nova Act and built-in human review.
- One intake form, browser-based provisioning, human approvals, and audit-ready onboarding history.
- Amazon Nova Act for real-world HR onboarding across admin consoles, with visibility and control.

## 4. One-Sentence Pitch

OnboardOS uses Amazon Nova Act to automate browser-based employee onboarding across real admin consoles while keeping human review, audit visibility, and handoff status in one HR-facing workflow.

## 5. Short Description

HR teams still set up new hires by hand across Google Workspace, Slack, GitHub, and other browser-based admin tools. OnboardOS turns one intake form into tool-specific onboarding tracks, runs them through Amazon Nova Act or deterministic mocks, pauses for human review when needed, and finishes with a visible audit trail and welcome handoff state.

## 6. Project Story

### What it does

OnboardOS is an HR onboarding control surface for teams that have to provision employees across multiple admin consoles. Instead of copying the same employee details into every tool manually, HR fills out one intake form and launches a run.

From there, OnboardOS expands that intake into browser-agent tracks for tools like Google Workspace, Slack, and GitHub. The app shows progress in a live dashboard, surfaces blockers in a human-review queue, keeps a timestamped audit log, and finishes with a completion summary plus a welcome handoff artifact.

The core idea is simple: browser-native automation is often the only practical path for real operations teams because many admin workflows are still trapped behind web UIs, partial APIs, or expensive enterprise integrations.

### How we built it

The frontend is built with React, Vite, TanStack Router, and TanStack Query. The backend is built with FastAPI and Pydantic, with an in-memory run store and WebSocket-driven updates for live run refresh.

Amazon Nova Act is the key enabling technology. When the runtime is configured, supported tools can use real browser automation with saved sessions or visible live sign-in. When the runtime is not configured, the same UI flow still works in mock mode so the product remains demoable and testable.

We also built:

- explicit tool selection so a demo can target one stable path
- runtime readiness controls for API keys, execution mode, and browser visibility
- HITL review surfaces that make human approval part of the product, not an exception path
- terminal completion artifacts that summarize outcomes and welcome handoff status

### Challenges we ran into

The biggest challenge was honesty versus ambition. It is easy to overclaim around agentic systems, especially when some integrations are only partially implemented. We had to tighten the product story so the UI, docs, and submission all matched the code that actually ships.

Another challenge was demo stability. A multi-tool onboarding run is impressive, but it is not the best default for a judged demo. We changed the intake flow and runtime messaging so one explicit tool can be selected and rehearsed cleanly.

We also had to make the UX explain the technical value quickly. Judges should not need a long narration to understand that this is Nova Act browser automation with human review and an audit trail.

### Accomplishments that we are proud of

- turning a real HR workflow into a clean, judge-friendly control surface
- making mock mode and live mode share the same product flow
- surfacing runtime readiness directly in the app instead of hiding it in environment setup
- treating partial success, skipped handoffs, and audit visibility as first-class outcomes
- keeping the product HR-appropriate instead of building a generic engineering dashboard

### What we learned

We learned that the strongest real-world AI demos are not the ones with the most speculative architecture. They are the ones that prove one useful workflow clearly and safely.

We also learned that HITL is a feature, not a failure mode. In onboarding, approvals and exceptions are part of the actual job. Designing those moments well made the product more believable, not less automated.

### What’s next for OnboardOS

The next steps are clear:

- configure and rehearse one real Nova Act path end to end for the live demo
- add a lightweight reasoning layer only if Nova planning access is available
- replace the mocked welcome handoff with a real delivery path
- add durable storage and infrastructure once the core workflow is proven

## 7. Built With Tags

Use these as Devpost `Built with` tags:

- amazon-nova-act
- fastapi
- react
- vite
- typescript
- python
- tanstack-router
- tanstack-query
- pydantic
- websockets

## 8. Try It Out

If the form asks for links, use whichever are true at submission time:

- Code repository: `<repo-url>`
- Demo video: `<video-url>`
- Live demo or hosted app: `<hosted-url-if-any>`

If there is no hosted deployment, do not invent one. Use the repo and demo video.

## 9. Suggested Image Gallery

Use 4 images:

1. Landing page hero showing Nova Act, human review, and audit framing
2. Onboarding page showing runtime readiness plus explicit tool selection
3. Dashboard with a blocker visible in the human-review queue
4. Completion panel or history card showing terminal outcome and handoff status

For the Devpost thumbnail, prefer the onboarding page or dashboard and keep the crop readable at small sizes.

## 10. Demo Video Positioning

Recommended structure for a short video:

1. Problem: HR repeats onboarding steps across admin consoles
2. Product: one intake form becomes multiple onboarding tracks
3. Runtime: show Nova Act readiness and chosen demo path
4. Dashboard: show live progress and one HITL decision
5. Outcome: show audit log, completion summary, and history

Key sentence to say on video:

"We are using Amazon Nova Act to automate browser-based onboarding work where APIs are incomplete or impractical, while keeping HR in control through review checkpoints and audit visibility."

## 11. Custom Question Drafts

These are safe answers for common Devpost custom questions.

### How did you improve or build this during the hackathon?

We turned the project from a mock-first prototype into a cleaner submission-ready product. We tightened the runtime controls, added explicit tool selection for deterministic demos, made completion and handoff outcomes visible in the dashboard and history views, improved test coverage, and rewrote the product and technical docs so the submission matches the code that actually ships.

### What real-world problem does this solve?

Employee onboarding is still manual in many organizations because the critical workflows live in browser-based admin consoles instead of clean APIs. That creates repetitive work, inconsistent provisioning, and missed steps. OnboardOS shows how browser-native AI automation can reduce that operational burden without removing human oversight.

### What Amazon Nova technology did you use?

Amazon Nova Act is the implemented Nova technology in this project. It is used for browser-based agent execution when the runtime is configured. The product is designed so the same workflow can fall back to mock execution when live credentials are unavailable.

### What remains future work?

Dynamic planning and real voice delivery are future work. The current repo does not claim shipped Nova planning orchestration, real Nova voice calling, S3 screenshot persistence, or full AWS infrastructure deployment.

## 12. Final Submission Rule

If a sentence makes the product sound more advanced than the code and demo prove today, cut it.
