# Inline Onboarding Custom Service Design

## Goal
Allow admins to create a custom service template directly from the onboarding page, then immediately select and use it for the current hire.

## Recommendation
Use an inline create-only panel on `/onboard` that reuses the existing service template editor/form logic.

This is the best balance between speed, usability, and implementation safety. It avoids the weak link-out-only experience and the heavier risk of embedding the full admin experience directly into the onboarding page.

## Approach Options

### 1. Link-out only
Add a `Create custom service` action that routes to `/services`.

**Pros**
- Lowest implementation effort
- Very low regression risk

**Cons**
- Breaks onboarding flow
- Does not satisfy true in-flow creation

### 2. Inline modal or panel (recommended)
Add `Create custom service` to `/onboard` and open an inline create-only panel using the existing template editor/form flow.

**Pros**
- Keeps the operator on the onboarding page
- Reuses existing validation and creation logic
- Newly created template can be auto-selected immediately

**Cons**
- Slightly more UI coordination work

### 3. Fully embedded builder in the onboarding form
Render the full template builder permanently inside `/onboard`.

**Pros**
- Most seamless in theory

**Cons**
- Makes onboarding page too heavy
- Higher regression and layout risk
- Overkill for tonight

## UX
In the `Services` section on `/onboard`:
- keep the existing template checkbox list
- add `Create custom service`
- add `Manage templates`

### Create custom service
- opens an inline create-only panel below the selector
- panel contains the existing template form/editor behavior
- panel supports save and cancel
- panel keeps current inline validation and backend error handling

### Manage templates
- routes to `/services`
- remains the full admin management surface

## Success Flow
After a custom template is created from onboarding:
- invalidate the service template query
- close the inline creator
- auto-select the new template ID in the intake form
- re-run readiness automatically through existing readiness query behavior

## Architecture
`IntakeForm` becomes the coordinator for:
- selected template IDs
- onboarding submit
- inline create state

Add a wrapper component, e.g. `InlineServiceTemplateCreator`, that:
- runs in create-only mode
- reuses `ServiceTemplateEditor` or `ServiceTemplateForm`
- owns local submission error handling for creation
- exposes `onCreated(template)` and `onCancel()`

The dedicated `/services` route remains unchanged as the full admin editor.

## Scope Boundaries
This slice should include:
- create custom service from onboarding
- auto-select after create
- route to manage templates
- readiness re-evaluation after create

This slice should not include:
- editing templates from onboarding
- cloning templates from onboarding
- a second template-management surface
- backend schema changes

## Testing
### Frontend
Add tests for:
- rendering `Create custom service`
- opening and cancelling the inline creator
- creating a custom template from onboarding
- auto-selecting the created template
- readiness staying in sync after create
- `Manage templates` navigation

### Backend
No backend changes are required for this slice; existing template creation and readiness APIs are reused.

## Rationale
This provides the missing user-facing capability without destabilizing the rest of the onboarding system. It is the most defensible “full implementation” for tonight because it creates actual in-flow custom-service creation while staying on the existing template/readiness architecture.
