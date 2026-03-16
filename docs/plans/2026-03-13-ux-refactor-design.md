# UX Refactor Design

## Goal

Refactor OnboardOS for a smoother onboarding experience and clearer Nova execution visibility without changing the core backend contract or destabilizing the current Nova-backed template execution path.

## Outcome

The product should feel like one coherent operational workflow:
- prepare the employee record
- choose or create services for the run
- verify launch readiness
- monitor Nova as it works
- intervene clearly when human review is required

## Recommended Approach

Use a targeted UX restructuring rather than a broad redesign.

This keeps the current backend model, template system, and run orchestration intact while improving the two most important user journeys:
1. starting a run confidently
2. understanding what Nova is doing once the run begins

Alternative approaches considered:
- execution-first refactor only: improves the dashboard but leaves onboarding fragmented
- template-builder-first refactor: helps admins author services but does not improve live operational trust enough

The recommended approach is a guided onboarding workspace plus a clearer operator dashboard.

## Onboarding UX

### Intent

Turn `/onboard` into a guided launchpad instead of a long form with adjacent controls.

### Structure

Keep onboarding on one page, but divide it into three clearly staged sections:
1. Employee details
2. Services
3. Review and launch

### Employee details

Present the employee record as a compact, easy-to-scan form with clearer grouping and less visual density.

### Services

The services section becomes the center of the experience.

It should support:
- selecting built-in templates
- creating a custom service inline
- seeing readiness issues attached to the affected selected service

The page should use one mental model: choose services for this run.

The older fallback tool-selection path should remain technically supported, but the normal UX should emphasize service templates.

### Review and launch

Move launch controls into a dedicated review card that summarizes:
- selected services
- readiness counts
- known warnings
- expected human review points

This should become the clear final checkpoint before a run starts.

## Nova Execution UX

### Intent

Make the dashboard read like a live operations console, not a passive status page.

### Priority questions to answer

The dashboard should make it easy to understand:
- what service is active
- what exact action Nova is taking
- what Nova completed most recently
- whether Nova is blocked or failed
- what the human should do next

### Activity model

Add a dedicated Nova activity panel near the top of `/dashboard/$runId`.

That panel should surface:
- current service
- current Nova action
- latest meaningful audit event
- execution state
- next human action when required

### Failure and blocker clarity

Blocked and failed states should be reframed in more action-oriented language, for example:
- Nova needs review
- Nova could not continue
- Run completed with follow-up needed

When failure occurs, the UI should highlight:
- the failing service
- the failing action or stage
- the most recent relevant audit event
- the recommended next step

## Information Architecture

### `/onboard`

Primary launch surface for configuring and starting a run.

### `/dashboard/$runId`

Primary operator console for active and recently completed runs.

### `/services`

Deeper admin workspace for template management.

It remains important, but the normal flow should no longer require navigating away during a standard onboarding run unless the selected template needs deeper edits.

## Component-Level Changes

### `IntakeForm`

Refactor into step-based sections with stronger hierarchy.

Changes:
- clearer section headers and summaries
- dedicated review-and-launch card
- template readiness shown directly under selected services, not only in a separate summary area
- clearer launch-error placement

### `ServiceTemplateSelector`

Make template cards more informative at a glance.

Selected templates should visibly communicate:
- built-in vs custom
- stage count
- readiness state when selected

### `InlineServiceTemplateCreator`

Keep inline creation inside onboarding, but present it as a save-and-use workflow rather than an admin side task.

### `dashboard.$runId`

Simplify the hero region and add a top-level Nova activity card that makes the live execution state easier to interpret.

### `AgentCard` and `AgentDetailPanel`

Emphasize action-oriented summaries:
- current action
- latest success or failure
- blocker reason when applicable

## Error Handling and Trust Cues

### Onboarding

Blocked readiness issues should explain:
- what is wrong
- which service is affected
- whether it can be fixed inline or requires the services workspace

Launch failures should appear in a dedicated launch-status area.

### Dashboard

Use clearer human-facing run language for blocked, failed, and follow-up states.

The missing-run recovery state already added for backend restarts should stay in place.

### Trust cues

Use lightweight contextual cues to reinforce control, such as:
- Nova only acts inside the selected service
- credentials are injected securely
- human review pauses the run when needed

These should reduce anxiety without feeling like marketing copy.

## Testing Strategy

Frontend coverage should include:
- onboarding step structure
- selected-template readiness rendering
- inline custom-service create-and-select flow
- dedicated Nova activity panel states
- clearer blocked and failed messaging

Existing behavior should remain intact:
- launch flow still creates runs
- custom templates still auto-select after inline creation
- dashboard still handles terminal and missing-run states correctly

## Delivery Strategy

This should be implemented as a focused UX refactor, not a backend rewrite.

The goal is to improve clarity, confidence, and flow while preserving the current Nova execution architecture.
