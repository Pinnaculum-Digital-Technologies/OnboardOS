# Template-Driven Service Onboarding Design

## Summary

This design pivots OnboardOS from a fixed set of hardcoded onboarding automations into a configurable onboarding platform. Instead of only supporting built-in services such as Google Workspace, Slack, and GitHub, admins can define their own service templates, supply the starting URL, configure stage-by-stage setup tasks, and reuse or edit built-in templates for common tools.

The goal is to make the product more production-oriented, more broadly useful, and more differentiated as an Amazon Nova hackathon submission. The existing dashboard, audit log, blocker handling, completion summary, and welcome handoff remain valuable; the main change is replacing hardcoded tool logic with template-driven execution.

## Goals

- Let admins create and manage onboarding service templates.
- Let admins select custom or built-in service templates during onboarding.
- Represent service setup as ordered, structured stages with optional Nova guidance.
- Preserve the current HR operations UX for run tracking, blockers, and audit visibility.
- Move the product closer to a real-world workflow platform rather than a fixed demo.

## Non-Goals

- Full no-code browser automation authoring in the first version.
- Arbitrary user-authored executable scripts.
- Immediate replacement of the current welcome handoff behavior.
- Full multi-tenant SaaS concerns in the first delivery.
- Complete infrastructure hardening in the same iteration.

## Product Direction

The new product story is:

- OnboardOS is an AI-assisted onboarding workflow platform.
- Built-in templates help teams start quickly with common tools.
- Custom templates let admins support internal tools or niche SaaS products.
- Amazon Nova Act executes browser-native work against those templates.
- Human-in-the-loop review remains part of the workflow where judgment or sign-in is required.

This is stronger than a fixed-tool demo because it shifts the system from "we automated three services" to "we built a reusable onboarding automation platform."

## Recommended Approach

Three approaches were considered:

1. Template-driven services with structured stages and optional Nova instructions.
2. Fully free-form recipes written entirely as arbitrary natural-language agent instructions.
3. Light customization on top of the current hardcoded services.

The recommended approach is option 1.

It keeps enough structure to validate, test, and reason about execution while still letting admins customize behavior. Optional stage-level Nova instructions provide flexibility without making the system impossible to control.

## Core Concepts

### Service Template

A reusable definition of how to onboard a user into one service.

Proposed fields:

- `id`
- `name`
- `slug`
- `description`
- `icon`
- `start_url`
- `is_builtin`
- `is_editable`
- `status`
- `created_at`
- `updated_at`

### Template Field

A data requirement that maps onboarding run inputs into service execution.

Examples:

- employee email
- full name
- department
- manager name
- start date
- custom admin-provided value

Proposed fields:

- `id`
- `template_id`
- `key`
- `label`
- `source_type` (`employee`, `admin_input`, `constant`)
- `source_key`
- `required`
- `default_value`

### Template Stage

One ordered step in service setup.

Proposed supported stage types for the first version:

- `open_page`
- `fill_fields`
- `click_action`
- `approval`
- `verify`

Proposed fields:

- `id`
- `template_id`
- `order`
- `type`
- `title`
- `instructions`
- `target`
- `field_mappings`
- `requires_approval`
- `verification_rule`
- `continue_on_failure`

### Run Service Execution

A per-run snapshot of the selected template and its stages.

This protects historical runs from later template edits. A run must always reflect the exact template version used when execution began.

## UX Changes

### New Services Area

Add a new admin-facing area for managing service templates.

Admins can:

- browse built-in templates
- create a custom service template
- duplicate a built-in template into an editable copy
- edit stages, URLs, and field requirements
- preview execution structure before using a template

### Onboarding Form

Replace fixed tool selection with service-template selection.

The onboarding form should show:

- template name
- service description
- start URL
- number of stages
- whether approvals are included

The selected templates become the run plan.

### Dashboard

The dashboard remains conceptually similar:

- one service card per selected template
- live stage status
- blockers for approval stages or takeover flows
- audit log entries for each stage event
- completion panel and terminal summary

The difference is that cards are now template-driven rather than bound to hardcoded tool handlers.

### History

History should preserve:

- selected service names
- final status per service
- whether blockers occurred
- completion and welcome handoff state
- historical template snapshot details where needed

## Backend Architecture

### Current State

Today the backend uses:

- in-memory `RunStore`
- hardcoded tool IDs
- hardcoded agent entrypoints in `backend/app/agents/*.py`
- a fixed orchestrator mapping role/tool selections to those agents

### Proposed Execution Model

Introduce a generic template runner.

At run creation:

1. Resolve selected template IDs.
2. Validate the templates are active and complete.
3. Snapshot templates, fields, and stages into the run record.
4. Resolve input mappings from employee data and admin-provided values.
5. Start execution using a generic per-stage runner.

At runtime:

1. Load the next stage.
2. Dispatch by stage type.
3. Use Nova Act plus typed stage data to perform the action.
4. Emit audit events.
5. Create blockers for approval or takeover points.
6. Mark stage and service state.
7. Continue until terminal service status is reached.

### Stage Handlers

First-version handlers should be small and typed.

- `open_page`: navigate or ensure the correct page is loaded.
- `fill_fields`: fill known values into the interface.
- `click_action`: execute a named UI action.
- `approval`: pause and wait for a human decision.
- `verify`: confirm a success condition is visible or true.

Each handler can accept optional natural-language instructions to enrich the Nova prompt.

## Safety Rules

- Built-in templates are read-only.
- Built-in templates can be cloned into editable copies.
- Invalid templates cannot be launched.
- Each run stores a template snapshot.
- Execution errors are stage-specific and visible in the audit trail.
- Approval stages must always produce resolvable blockers.

## Validation Rules

Examples of invalid template configuration:

- missing `start_url`
- empty stage title
- duplicate or missing stage order
- `fill_fields` stage with no mappings
- `verify` stage with no verification rule
- inactive template selected for onboarding

Validation should happen both:

- at template save time
- at run start time

## Storage Strategy

For production readiness, templates should be durable.

Minimum durable entities:

- `service_templates`
- `service_template_fields`
- `service_template_stages`
- `onboarding_runs`
- `run_services`
- `run_service_stages`
- `audit_entries`

Recommended phased rollout:

### Phase 1

- Durable templates
- Template editor UI
- Template-based run creation
- In-memory runs can remain temporarily

### Phase 2

- Durable run storage
- Durable audit history
- Better retry/resume behavior

This keeps the pivot implementable while moving the platform toward real-world reliability.

## Migration Strategy

Convert existing hardcoded services into built-in templates.

Initial built-ins should likely include:

- Google Workspace
- Slack
- GitHub

This preserves current demo value and gives the team a path to remove hardcoded execution logic incrementally.

The old hardcoded tool mapping can temporarily coexist while template execution is introduced, but the end state should be template-first.

## Error Handling

Common failure categories:

- template config invalid
- required input missing
- Nova/browser startup failed
- navigation failed
- human approval skipped
- verification failed
- unexpected execution error

These should surface in:

- service-level status
- stage-level status
- audit log entries
- run completion summary where relevant

## Testing Strategy

### Backend

- template validation tests
- template snapshot tests
- stage-runner dispatch tests
- stage handler unit tests
- onboarding API tests for template selection
- blocker generation and resolution tests for approval stages
- history stability tests after template edits

### Frontend

- service template editor rendering and validation tests
- onboarding selection tests
- dashboard tests for template-driven stage progress
- history tests for template-backed completed runs

### Invariants / Property Tests

- editing a template never changes historical runs
- terminal runs keep stable service and stage totals
- approval stages always create resolvable blockers
- invalid templates cannot start a run

## MVP Recommendation

The first implementation should include:

- service-template CRUD for built-in clone plus custom create/edit
- onboarding selection from templates
- a generic backend runner for the five initial stage types
- template snapshots in runs
- existing dashboard/history adapted to template-driven runs

The first implementation should not attempt:

- a full visual browser-action builder
- arbitrary executable user logic
- full SaaS tenancy and RBAC
- complete replacement of the current welcome handoff

## Why This Pivot Improves the Product

This pivot makes OnboardOS more competitive both as a hackathon project and as a foundation for a real product.

It improves:

- usefulness across many teams and tools
- demo differentiation
- extensibility
- alignment with Amazon Nova as a flexible automation engine
- realism as a production-oriented workflow system

## Open Follow-Up Decisions

These can be handled in implementation planning:

- exact persistence technology for durable templates and runs
- whether custom admin-input fields appear in the onboarding form or template-specific launch panel
- whether stage verification is always Nova-based or partially deterministic
- how much of the current hardcoded agent code is migrated in the first phase
