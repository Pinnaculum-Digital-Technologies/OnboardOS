# Hackathon Submission Readiness Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Convert OnboardOS from a strong mock-first prototype into a judge-ready Nova Act showcase with one stable live browser-automation path, honest product claims, and a sharper submission story within 24 hours.

**Architecture:** Keep the current FastAPI + React structure intact. Prioritize proving one real Nova Act workflow, tightening the product narrative, and removing claim-to-code mismatches before attempting deeper Nova 2 Lite or Nova 2 Sonic integrations. Treat Lite and Sonic as explicitly time-boxed branches, not the critical path.

**Tech Stack:** FastAPI, Pydantic, React, Vite, TanStack Router, TanStack Query, Vitest, Pytest, Amazon Nova Act SDK

**Execution Note:** This workspace is not currently a git repository. Replace each "commit" step below with a named checkpoint in your notes, or initialize git before implementation.

---

## Time Budget

- Hours 0-4: make the demo controllable
- Hours 4-8: make one Nova Act path work live
- Hours 8-12: make the UI explain the innovation clearly
- Hours 12-16: align docs and submission copy with reality
- Hours 16-20: optional Nova 2 Lite branch if credentials/access exist
- Hours 20-22: optional Nova 2 Sonic branch if telephony path exists
- Hours 22-24: full verification, rehearsal, recording, and submission assets

## Critical Path

1. Allow explicit tool selection so the demo can target one known-good live tool.
2. Configure and verify at least one real Nova Act path end to end.
3. Put "Nova Act browser agents + HITL + audit trail" on the first screen and onboarding flow.
4. Remove or qualify all unsupported claims in docs and submission materials.
5. Rehearse one deterministic judge demo.

## Stretch Only If Time/Access Exists

1. Add a minimal Nova 2 Lite planning rationale.
2. Replace mocked Sonic handoff with a real queued or delivered voice integration.

### Task 1: Make Tool Selection Demo-Friendly

**Files:**
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/tests/test_orchestrator.py`
- Modify: `frontend/src/lib/planning.ts`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/components/onboarding/ToolSelector.tsx`
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Test: `frontend/src/components/onboarding/IntakeForm.test.tsx`

**Step 1: Write the failing backend test**

Add a test in `backend/tests/test_orchestrator.py` asserting:
- empty `tools_requested` still falls back to role defaults
- non-empty `tools_requested` is treated as the explicit tool list for the run
- duplicates and unknown values are filtered

**Step 2: Run test to verify it fails**

Run: `../.venv/bin/pytest tests/test_orchestrator.py -q`
Expected: FAIL because `resolve_tool_list(...)` always merges role defaults today.

**Step 3: Write the failing frontend test**

Create `frontend/src/components/onboarding/IntakeForm.test.tsx` covering:
- initial selected tools are the role defaults
- a default tool can be deselected
- the plan preview updates to reflect the edited selection

**Step 4: Run test to verify it fails**

Run: `./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`
Expected: FAIL because the current form only tracks optional additions and cannot deselect defaults.

**Step 5: Write minimal implementation**

Implement the following:
- change frontend planning state so the form owns an explicit selected-tool list
- initialize that list from role defaults
- allow the user to remove suggested tools before submission
- change backend `resolve_tool_list(...)` to use role defaults only when no explicit tool list is provided

**Step 6: Run tests to verify they pass**

Run: `../.venv/bin/pytest tests/test_orchestrator.py -q`
Expected: PASS

Run: `./node_modules/.bin/vitest run src/components/onboarding/IntakeForm.test.tsx`
Expected: PASS

**Step 7: Run integration checks**

Run: `npm run type-check`
Expected: PASS

**Step 8: Checkpoint**

Record: `Task 1 complete - explicit tool selection supports single-tool live demos`

### Task 2: Make One Nova Act Path Live-Ready

**Files:**
- Modify: `backend/.env` (local only, do not commit secrets)
- Create: `backend/scripts/check_live_runtime.py`
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.tsx`
- Test: `backend/tests/test_runtime_config.py`

**Step 1: Write the failing backend smoke test**

Extend `backend/tests/test_runtime_config.py` to assert the runtime response clearly differentiates:
- Nova Act installed
- missing credentials
- live-ready state when credentials are present

If a current test already covers part of this, add a new focused assertion for live-readiness transitions.

**Step 2: Run test to verify it fails or is incomplete**

Run: `../.venv/bin/pytest tests/test_runtime_config.py -q`
Expected: either FAIL because the new assertion is missing, or expose insufficient runtime detail.

**Step 3: Write minimal implementation**

Implement only what improves demo readiness clarity:
- add `backend/scripts/check_live_runtime.py` to print `get_runtime_config().model_dump()` cleanly
- improve `RuntimeConfigCard` copy so it tells the operator exactly what to configure next and which tool is ready first

**Step 4: Configure the live environment**

Set the following in `backend/.env` or via the runtime UI:
- `NOVA_ACT_API_KEY`
- `GITHUB_ORG` if GitHub is the demo target
- `AGENT_EXECUTION_MODE=auto` or `nova_act`
- `NOVA_ACT_HEADLESS=false`

Prepare exactly one demo target:
- preferred: Google Workspace
- fallback: GitHub if org admin access is easier

**Step 5: Verify live readiness**

Run: `../.venv/bin/python scripts/check_live_runtime.py`
Expected: `nova_act_available=True` and `live_agent_ready=True`

**Step 6: Manual live-auth/session prep**

Create or refresh one saved admin session under `backend/sessions/<tool>/`, or confirm the visible-browser login flow works without surprises.

**Step 7: Run the runtime test and backend suite**

Run: `../.venv/bin/pytest tests/test_runtime_config.py -q`
Expected: PASS

Run: `../.venv/bin/pytest -q`
Expected: PASS

**Step 8: Checkpoint**

Record the exact demo tool and whether it uses `saved_session` or `live_auth`.

### Task 3: Put Nova Act and HITL Value on the First Screen

**Files:**
- Modify: `frontend/src/routes/index.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/components/runtime/RuntimeConfigCard.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Create: `frontend/src/routes/-index.test.tsx`

**Step 1: Write the failing frontend copy test**

Create `frontend/src/routes/-index.test.tsx` asserting the landing page includes copy about:
- Nova Act browser automation
- human review / approvals
- audit or handoff visibility

**Step 2: Run test to verify it fails**

Run: `./node_modules/.bin/vitest run src/routes/-index.test.tsx`
Expected: FAIL because the current hero leads with generic HR calmness rather than Nova Act.

**Step 3: Write minimal implementation**

Update copy so a judge understands the product in under 10 seconds:
- landing hero should say this is browser-native onboarding automation powered by Nova Act
- onboarding page should frame the runtime card as live Nova Act readiness, not only settings
- dashboard should make mock vs live easier to explain during narration

Do not redesign the layout. Keep the current visual system and only tighten language and supporting labels.

**Step 4: Run targeted tests**

Run: `./node_modules/.bin/vitest run src/routes/-index.test.tsx src/components/dashboard/CompletionPanel.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx`
Expected: PASS

**Step 5: Run frontend verification**

Run: `npm run type-check`
Expected: PASS

Run: `npm run build`
Expected: PASS

**Step 6: Checkpoint**

Record the final homepage headline and onboarding subhead used for demo narration.

### Task 4: Align Docs and Submission Claims With the Shipped Product

**Files:**
- Create: `README.md`
- Modify: `ONBOARDOS_TECHNICAL_DOCS.md`
- Create: `docs/demo-script.md`
- Create: `docs/submission-notes.md`

**Step 1: Capture the current overclaims**

Run:
`rg -n "Nova 2 Lite|Nova 2 Sonic|S3|CloudWatch|AgentCore|Amazon Connect|screenshots" README.md ONBOARDOS_TECHNICAL_DOCS.md docs 2>/dev/null || true`

Expected: current claims still imply fully shipped Lite, Sonic, S3 screenshots, and broader AWS infrastructure.

**Step 2: Rewrite the public README**

Include:
- problem statement
- what is real today
- mock mode vs live Nova Act mode
- setup steps
- demo flow
- known limitations

**Step 3: Rewrite the technical doc for truthfulness**

Update sections that currently overstate:
- Nova 2 Lite orchestration
- real Nova 2 Sonic delivery
- S3 screenshot persistence
- infrastructure paths that do not exist in this repo

Either mark them as future work or remove them from the main architecture narrative.

**Step 4: Write demo and submission notes**

Create:
- `docs/demo-script.md` with a 60-90 second script
- `docs/submission-notes.md` with three sections: "What is real", "What is mocked", "Why Nova Act matters here"

**Step 5: Verify claim alignment**

Run:
`rg -n "Nova 2 Lite|Nova 2 Sonic|S3|CloudWatch|AgentCore|Amazon Connect" README.md ONBOARDOS_TECHNICAL_DOCS.md docs`

Expected: every remaining mention is either implemented or explicitly labeled as planned/mock/optional.

**Step 6: Checkpoint**

Record the exact one-sentence submission positioning statement.

### Task 5: Nova 2 Lite Decision Gate

**Files (Branch A - implement if access exists):**
- Create: `backend/app/services/planning_ai.py`
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/app/api/onboarding.py`
- Modify: `backend/app/models/run.py`
- Modify: `frontend/src/api/types.ts`
- Modify: `frontend/src/components/onboarding/PlanPreview.tsx`
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Test: `backend/tests/test_planning_ai.py`
- Test: `backend/tests/test_type_contracts.py`

**Files (Branch B - default branch if access does not exist):**
- Modify: `README.md`
- Modify: `ONBOARDOS_TECHNICAL_DOCS.md`
- Modify: `docs/submission-notes.md`

**Step 1: Time-box access validation to 45 minutes**

Confirm whether AWS credentials and Bedrock access for a Nova planning model are actually available in this environment.

**Step 2A: If access exists, write the failing test**

Create `backend/tests/test_planning_ai.py` asserting:
- a planning service returns a tool recommendation plus a short rationale
- fallback behavior stays deterministic when the model is unavailable

**Step 3A: Implement the smallest honest Lite integration**

Scope it narrowly:
- model-assisted planning rationale only
- no broad workflow agent
- surface the rationale in plan preview and/or audit log

**Step 4A: Verify**

Run:
- `../.venv/bin/pytest tests/test_planning_ai.py tests/test_type_contracts.py -q`
- `../.venv/bin/pytest -q`
- `npm run type-check`

Expected: PASS

**Step 2B: If access does not exist, do not build a fake Lite path**

Instead:
- remove Lite claims from all submission-facing docs
- position Nova Act as the core implemented Nova technology

**Step 3B: Verify claim alignment**

Run:
`rg -n "Nova 2 Lite" README.md ONBOARDOS_TECHNICAL_DOCS.md docs`

Expected: only qualified roadmap references remain.

**Step 5: Checkpoint**

Record whether the submission will claim Lite as implemented or planned.

### Task 6: Nova 2 Sonic Decision Gate

**Files (Branch A - implement if service path exists):**
- Modify: `backend/app/services/sonic.py`
- Modify: `backend/app/services/completion.py`
- Modify: `frontend/src/components/dashboard/CompletionPanel.tsx`
- Test: `backend/tests/test_completion_service.py`

**Files (Branch B - default branch if service path does not exist):**
- Modify: `README.md`
- Modify: `ONBOARDOS_TECHNICAL_DOCS.md`
- Modify: `docs/demo-script.md`

**Step 1: Time-box real voice integration investigation to 60 minutes**

Confirm whether there is an actual service available to queue or deliver the welcome handoff.

**Step 2A: If a real service exists, write the failing test**

Extend `backend/tests/test_completion_service.py` to assert a non-mocked terminal handoff state.

**Step 3A: Implement the smallest real handoff**

Acceptable scope:
- real queueing
- real delivery request
- durable provider identifier in audit log

Do not spend time building full bidirectional telephony UX.

**Step 4A: Verify**

Run:
- `../.venv/bin/pytest tests/test_completion_service.py -q`
- `../.venv/bin/pytest -q`

Expected: PASS

**Step 2B: If no real voice path exists, keep the mocked artifact but tell the truth**

Update docs and demo narration so:
- the UI says `mocked`
- the submission says the handoff artifact is demonstrated, not fully delivered

**Step 3B: Verify docs**

Run:
`rg -n "Nova 2 Sonic|voice call|Amazon Connect" README.md ONBOARDOS_TECHNICAL_DOCS.md docs`

Expected: no unqualified claims of real delivery remain.

**Step 5: Checkpoint**

Record whether the submission will present Sonic as implemented or mocked.

### Task 7: Final Verification, Demo Rehearsal, and Submission Pack

**Files:**
- Modify: `docs/demo-script.md`
- Modify: `docs/submission-notes.md`
- Optional: `frontend/src/routes/index.tsx`
- Optional: `frontend/src/routes/onboard.tsx`

**Step 1: Run the full backend suite**

Run: `../.venv/bin/pytest`
Expected: PASS

**Step 2: Run the full frontend verification**

Run: `./node_modules/.bin/vitest run src/components/dashboard/CompletionPanel.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx src/routes/-index.test.tsx src/components/onboarding/IntakeForm.test.tsx`
Expected: PASS

Run: `npm run type-check`
Expected: PASS

Run: `npm run build`
Expected: PASS

**Step 3: Manual judge dry run**

Perform this exact sequence:
- start backend
- start frontend
- confirm runtime card shows live-readiness for the chosen tool
- create a single-tool live run or a tightly scoped stable run
- show one real Nova Act browser action
- if using HITL, resolve one blocker
- show completion panel
- show history entry

Record every place where the narration felt confusing or dishonest.

**Step 4: Capture demo assets**

Prepare:
- one clean screenshot of intake
- one screenshot/video of live Nova Act browser automation
- one screenshot of blocker review if used
- one screenshot of final completion panel and history card

**Step 5: Final copy pass**

Re-read:
- `README.md`
- `docs/demo-script.md`
- `docs/submission-notes.md`

Ensure the spoken pitch matches the product exactly.

**Step 6: Checkpoint**

Record the final submission package:
- live demo path
- fallback demo path
- final one-sentence pitch
- final list of implemented Nova technologies

## Recommended Execution Order

1. Task 1
2. Task 2
3. Task 3
4. Task 4
5. Task 7
6. Task 5 only if Bedrock access exists and the critical path is green
7. Task 6 only if a real voice path exists and the critical path is green

## Recommended Submission Positioning

Use this if no extra integrations are added:

> OnboardOS uses Amazon Nova Act to automate browser-based employee onboarding across real admin consoles, with human review gates, live run visibility, and a clean HR-facing control surface.

Do not claim:
- Nova 2 Lite is implemented unless Task 5 Branch A is complete
- Nova 2 Sonic is implemented unless Task 6 Branch A is complete
- S3 screenshot persistence unless that code exists
- deployed AWS infrastructure unless those files exist in-repo and have been verified
