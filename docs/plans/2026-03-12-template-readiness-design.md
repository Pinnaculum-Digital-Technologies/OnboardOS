# Template Readiness Design

## Goal
Add a template-level readiness layer that prevents obviously non-executable onboarding templates from launching, while still allowing warning-only templates to run tonight.

## Recommendation
Use severity-based readiness with two classes:
- `blocking`: run cannot start
- `warning`: run can start, but operator risk is surfaced clearly

This is the best balance between credibility and delivery speed. It avoids the two weak extremes: guidance-only UX that still launches broken templates, and hard-blocking every imperfect template.

## Approach Options

### 1. Guidance only
Show readiness warnings in the onboarding UI but do not enforce them at run creation.

**Pros**
- Lowest implementation risk
- Fastest UI-only improvement

**Cons**
- Still allows obviously broken templates to launch
- Weak production story for tonight

### 2. Hard blocking on all issues
Treat any readiness issue as a blocker.

**Pros**
- Strongest correctness posture
- Simplest mental model

**Cons**
- Too rigid for real operator workflows
- Prevents useful runs that merely need review or approvals

### 3. Severity-based readiness (recommended)
Classify issues as blocking or warning and enforce only blocking ones.

**Pros**
- Strong operational credibility
- Preserves usable warning-only flows
- Maps well to current template maturity

**Cons**
- Slightly more logic than a binary check

## Readiness Model
Add a backend readiness evaluator that returns per-template issues with:
- `severity`
- `code`
- `message`

### Blocking issues
These prevent run creation:
- missing `start_url`
- no stages configured
- invalid stage config
- referenced template fields missing from declared template fields

### Warning issues
These allow run creation but surface risk:
- template includes approval stages
- `open_page` relies only on a generic `start_url`
- `verify` stage lacks a strong evidence target
- custom templates with weaker authoring specificity

### Suggested issue codes
- `missing_start_url`
- `no_stages`
- `missing_click_target`
- `missing_fill_mapping`
- `missing_verify_rule`
- `approval_required`
- `weak_open_page_target`
- `weak_verify_target`

## API Design
Add `POST /api/templates/readiness`.

### Request
- selected template IDs

### Response
- per-template readiness reports
- aggregate counts for ready/warning/blocked templates

Why this endpoint exists:
- UI can preflight before run creation
- onboarding API can reuse the same evaluator
- no duplicated readiness logic in the frontend

## Onboarding Enforcement
`POST /api/onboard` should run the same readiness evaluator before creating a run.
If any selected template has blocking issues, return `422` with concrete readiness details.

This keeps runtime enforcement and preflight UX aligned.

## Frontend UX
On the onboarding page, once templates are selected:
- fetch readiness report
- show a concise readiness summary panel
- disable submit if any template is blocked
- keep submit enabled for warnings only

### Example copy
- `Blocked: GitHub Access — No stages configured`
- `Warning: Slack Invite — Includes human approval stage`
- `Warning: Custom CRM — Verify stage has no evidence target`

### Button behavior
- normal: `Start onboarding`
- blocked: `Resolve template issues to continue`

## Scope Boundaries
This slice should not include:
- executor changes
- persistence redesign
- historical readiness analytics
- universal claims about arbitrary platform support

## Testing
### Backend
- evaluator unit tests for blocking vs warning classification
- readiness endpoint API tests
- onboarding API test proving blocked templates cannot start

### Frontend
- onboarding selection test for readiness summary rendering
- blocked readiness disables submission
- warning-only readiness keeps submission enabled

## Rationale
This is the strongest credibility improvement for tonight. It makes template quality explicit, prevents obviously bad launches, and preserves workable operator-driven flows without a large executor rewrite.
