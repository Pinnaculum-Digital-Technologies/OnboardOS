# Nova Template Execution Design

## Goal
Make service templates execute through Nova Act rather than simulated completion, while also removing the custom-template preflight crash caused by treating arbitrary template slugs as built-in tool IDs.

## Recommendation
Implement the fix in two staged backend slices:
1. stop custom template slugs from going through built-in runtime preflight
2. replace the simulated template runner with a Nova Act-backed template executor

This is the safest path because it resolves the immediate `500` first, then replaces the incorrect execution model.

## Approach Options

### 1. Minimal bug fix only
Prevent custom template slugs from reaching `validate_tools_live_ready(...)`.

**Pros**
- Fastest bug fix
- Removes immediate `500`

**Cons**
- Templates still complete without real work
- Does not satisfy the product goal

### 2. Full replacement in one shot
Rewrite template execution and preflight together.

**Pros**
- Closest to ideal end state

**Cons**
- Higher risk if not staged carefully
- Harder to isolate failures

### 3. Two-step execution fix (recommended)
Separate the immediate bug fix from the execution-engine replacement, but deliver both in one focused backend pass.

**Pros**
- Root-cause fix order is correct
- Easier to verify with targeted tests
- Aligns product with Nova Act goal

**Cons**
- Slightly more implementation structure

## Root Causes
### Custom-template `500`
`POST /api/onboard` currently takes selected template slugs and passes them to `validate_tools_live_ready(...)`.
That function only knows the fixed built-in tool IDs from `TOOL_LABELS`, so a custom slug like `work-os` raises a `KeyError`.

### False completion
`run_template_service(...)` currently logs stage semantics and immediately completes unless an approval stage is encountered.
It does not call Nova Act or perform real browser automation.

## Execution Model
Templates should execute through a Nova Act-backed template executor.

### Per-template execution flow
1. Resolve execution context from employee fields and template fields
2. Bootstrap Nova Act at the template `start_url`
3. If auth is needed, hand off to UI takeover through existing callbacks
4. For each stage, build a structured Nova prompt using:
   - service name
   - stage title
   - stage type
   - admin instructions
   - target
   - field mappings
   - verification rule
   - resolved execution values
5. If stage is `approval`, create a blocker and pause
6. If stage is `verify`, require Nova to return a boolean success signal
7. Only mark the template complete if execution truly succeeds

## Prompting Contract
Each stage prompt should include:
- service name
- employee identity values
- stage title and type
- admin instructions
- optional target
- optional field mapping
- optional verification rule
- domain constraint

Typed stages remain useful as hints, but Nova Act is the actual executor.

## Readiness Model
Split readiness into:

### 1. Global Nova readiness
- nova-act installed
- API key present
- browser bootstrap available

### 2. Template execution readiness
- `start_url` present
- at least one stage configured
- stage config structurally valid
- custom slugs never go through built-in tool lookup

### Built-ins
Built-in templates may still apply service-specific checks such as `GITHUB_ORG`, but those checks should only be used for the known built-in services.

### Custom templates
Custom templates should be launchable if Nova Act is globally ready and the template is structurally valid.

## Safeguards
- Reuse existing HITL callbacks for login, MFA, SSO, captcha, and manual takeover
- Keep approval stages as explicit blockers
- Keep domain guardrails using the template host as the allowed baseline
- Require `verify` stages to gate verified success when present

## Failure Model
- If Nova fails a stage, mark the service failed
- If a takeover is canceled, mark the service failed
- Do not silently complete simulated work
- If no `verify` stage exists, success may still be stage-execution success for now, but that is weaker than verified completion

## Implementation Slices
### Slice 1
Fix onboarding/runtime preflight so custom template slugs do not go through built-in tool-label lookup.

### Slice 2
Replace the simulated template runner with a Nova Act template executor using existing bootstrap and HITL utilities.

## Testing
### Backend tests
- custom-template onboarding no longer returns `500`
- custom-template onboarding rejects only on real readiness problems
- template executor uses Nova path
- verify failure does not mark complete
- approval stages still create blockers

### Verification
Run targeted backend tests first, then the full backend suite.

## Rationale
This fixes the current broken path and restores the product to the right architecture: admin-authored services and stages executed by Nova Act, not by a fake stage-completion loop.
