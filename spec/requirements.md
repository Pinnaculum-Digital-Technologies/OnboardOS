# Requirements Document

## Introduction

This document defines the Completion Handoff Visibility feature for OnboardOS. Assessment against `ONBOARDOS_TECHNICAL_DOCS.md` found that the current codebase can execute onboarding runs, stream live agent progress, and resolve human-in-the-loop blockers, but it does not persist or surface the final onboarding handoff promised in the vision. Successful runs currently trigger a backend-only mocked voice handoff, finished runs expose no structured completion summary, and HR users cannot see from the product whether the welcome handoff was queued, mocked, skipped, or failed.

This spec closes that gap by making terminal run outcomes and the post-run welcome handoff explicit in the backend contract and visible in the HR-facing UI. It intentionally does not expand the tool catalog beyond the currently implemented agents or add durable S3 screenshot archival.

## Glossary

- **Onboarding Run**: The end-to-end workflow created from one employee intake submission.
- **Terminal Run**: An Onboarding Run whose status is `complete`, `complete_with_errors`, or `failed`.
- **Completion Summary**: Structured metadata attached to a Terminal Run that describes the final outcome, timing, and provisioning totals.
- **Welcome Handoff**: The post-provisioning welcome delivery action or decision for the employee after run completion.
- **Handoff Status**: The observable state of the Welcome Handoff, such as `queued`, `mocked`, `skipped`, or `failed`.
- **Completion Panel**: The dashboard and history UI presentation that shows the Completion Summary and Welcome Handoff details to HR users.

## Requirements

### Requirement 1
**User Story:** As an HR operator, I want every finished onboarding run to expose a structured completion summary, so that I can understand the final outcome without reconstructing it from raw audit events.

#### Acceptance Criteria
1. WHEN an Onboarding Run enters a Terminal Run state THEN the System SHALL persist a Completion Summary containing the run outcome, finished timestamp, total tool count, successful tool count, failed tool count, and total duration.
2. WHEN an Onboarding Run is in `pending`, `running`, or `blocked` status THEN the System SHALL expose `completion_summary` as `null`.
3. WHEN the frontend loads run data from `GET /api/runs` or `GET /api/runs/{id}` THEN the System SHALL return the same `completion_summary` shape for the same run in both responses.
4. WHEN a Completion Summary is created THEN the System SHALL derive its tool totals from the final agent states on the run rather than from intermediate orchestration counters.

### Requirement 2
**User Story:** As an HR operator, I want the System to persist the welcome handoff decision and reason, so that I can tell whether the promised post-onboarding welcome happened or why it did not.

#### Acceptance Criteria
1. WHEN an Onboarding Run reaches `complete` and the employee has a phone number THEN the System SHALL create a Welcome Handoff record with a Handoff Status of `mocked` in non-production environments and `queued` in production environments.
2. WHEN an Onboarding Run reaches `complete` and the employee does not have a phone number THEN the System SHALL create a Welcome Handoff record with a Handoff Status of `skipped` and a reason of `missing_phone_number`.
3. WHEN an Onboarding Run reaches `complete_with_errors` or `failed` THEN the System SHALL create a Welcome Handoff record with a Handoff Status of `skipped` and a reason of `run_not_fully_complete`.
4. WHEN a Welcome Handoff record is created THEN the System SHALL include a non-empty message preview that summarizes the greeting content prepared for the employee.
5. WHEN a Welcome Handoff record is created or skipped THEN the System SHALL append an audit entry describing the Handoff Status and the reason when applicable.

### Requirement 3
**User Story:** As an HR operator, I want the completion and welcome handoff state surfaced on the dashboard and history pages, so that I can close onboarding runs confidently from the UI.

#### Acceptance Criteria
1. WHEN `/dashboard/$runId` displays a Terminal Run THEN the System SHALL show a Completion Panel containing the terminal outcome, total duration, tool totals, and Welcome Handoff status.
2. WHEN the Welcome Handoff has a Handoff Status of `skipped` or `failed` THEN the System SHALL show the stored reason in the Completion Panel instead of a generic success message.
3. WHEN `/dashboard/$runId` displays a non-terminal run THEN the System SHALL show that completion handoff details are pending and SHALL NOT render a finished-state summary.
4. WHEN `/history` lists a Terminal Run THEN the System SHALL show the Welcome Handoff status alongside the run status summary for that row or card.
5. WHEN `/history` offers status-based filtering THEN the System SHALL support `complete_with_errors` as a selectable filter value so partially successful runs remain visible as a first-class terminal outcome.
