# Template-Driven Service Onboarding Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace fixed tool onboarding with template-driven service onboarding so admins can create, edit, and run custom onboarding services with reusable staged workflows.

**Architecture:** Keep the current FastAPI + React product shell, dashboard, audit log, blocker flow, and completion summary, but introduce durable service-template definitions plus a generic backend stage runner. Preserve as much of the existing run contract as possible by mapping selected templates into the current run/agent presentation while storing template snapshots for historical stability.

**Tech Stack:** FastAPI, Pydantic, existing in-memory `RunStore`, JSON-backed template persistence for phase 1, React, TanStack Router, TanStack Query, React Hook Form, Zod, Pytest, Vitest.

---

### Task 1: Add template domain models and contract coverage

**Files:**
- Create: `backend/app/models/template.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/models/employee.py`
- Modify: `backend/app/models/run.py`
- Modify: `frontend/src/api/types.ts`
- Modify: `backend/tests/test_type_contracts.py`
- Create: `backend/tests/test_template_models.py`

**Step 1: Write the failing backend model tests**

```python
from app.models.template import ServiceTemplate, TemplateField, TemplateStage


def test_service_template_accepts_structured_stage_types() -> None:
    template = ServiceTemplate(
        id="slack-onboarding",
        name="Slack",
        slug="slack",
        start_url="https://slack.com/admin",
        is_builtin=True,
        is_editable=False,
        fields=[
            TemplateField(
                key="employee_email",
                label="Employee email",
                source_type="employee",
                source_key="email",
                required=True,
            )
        ],
        stages=[
            TemplateStage(order=1, type="open_page", title="Open admin page"),
            TemplateStage(order=2, type="fill_fields", title="Enter employee email", field_mappings={"employee_email": "invitee_email"}),
        ],
    )

    assert template.stages[0].type == "open_page"
    assert template.stages[1].field_mappings == {"employee_email": "invitee_email"}
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_models.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing `ServiceTemplate` definitions.

**Step 3: Write minimal implementation**

```python
StageType = Literal["open_page", "fill_fields", "click_action", "approval", "verify"]


class TemplateField(BaseModel):
    key: str
    label: str
    source_type: Literal["employee", "admin_input", "constant"]
    source_key: str | None = None
    required: bool = False
    default_value: str | None = None


class TemplateStage(BaseModel):
    order: int
    type: StageType
    title: str
    instructions: str | None = None
    field_mappings: dict[str, str] = Field(default_factory=dict)
    verification_rule: str | None = None


class ServiceTemplate(BaseModel):
    id: str
    name: str
    slug: str
    start_url: str
    is_builtin: bool
    is_editable: bool
    fields: list[TemplateField] = Field(default_factory=list)
    stages: list[TemplateStage] = Field(default_factory=list)
```

Also add `service_template_ids: list[str] = Field(default_factory=list)` to `EmployeeCreate`, and add run snapshot fields in `backend/app/models/run.py` for selected template metadata while keeping the current `agents` field intact for dashboard compatibility.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_models.py backend/tests/test_type_contracts.py -v`
Expected: PASS and frontend contract mirror still holds after updating `frontend/src/api/types.ts`.

**Step 5: Commit**

```bash
git add backend/app/models/template.py backend/app/models/__init__.py backend/app/models/employee.py backend/app/models/run.py frontend/src/api/types.ts backend/tests/test_template_models.py backend/tests/test_type_contracts.py
git commit -m "feat: add service template domain models"
```

### Task 2: Add durable template storage and built-in template library

**Files:**
- Create: `backend/app/services/template_library.py`
- Create: `backend/app/services/template_store.py`
- Create: `backend/data/service_templates.json`
- Create: `backend/tests/test_template_store.py`
- Modify: `backend/app/core/config.py`
- Modify: `backend/.env.example`

**Step 1: Write the failing template-store tests**

```python
from app.services.template_store import TemplateStore


def test_store_bootstraps_builtin_templates(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    templates = store.list_templates()

    assert any(template.slug == "slack" for template in templates)
    assert any(template.is_builtin for template in templates)


def test_store_can_save_custom_template(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    created = store.create_template({
        "name": "Notion",
        "slug": "notion",
        "start_url": "https://www.notion.so",
        "fields": [],
        "stages": [{"order": 1, "type": "open_page", "title": "Open Notion admin"}],
    })

    assert created.slug == "notion"
    assert any(template.id == created.id for template in store.list_templates())
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_store.py -v`
Expected: FAIL because `TemplateStore` and the seed library do not exist.

**Step 3: Write minimal implementation**

```python
class TemplateStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._ensure_seeded()

    def list_templates(self) -> list[ServiceTemplate]:
        return self._read_all()

    def create_template(self, payload: dict[str, Any]) -> ServiceTemplate:
        templates = self._read_all()
        template = ServiceTemplate.model_validate({...payload, "id": str(uuid4()), "is_builtin": False, "is_editable": True})
        templates.append(template)
        self._write_all(templates)
        return template
```

Seed the store with built-ins for `gsuite`, `slack`, and `github`, each represented as templates rather than hardcoded tool definitions. Add `SERVICE_TEMPLATES_PATH` to config and `.env.example`.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_store.py -v`
Expected: PASS, with built-ins auto-seeded and custom templates persisted to the configured JSON file.

**Step 5: Commit**

```bash
git add backend/app/services/template_library.py backend/app/services/template_store.py backend/data/service_templates.json backend/tests/test_template_store.py backend/app/core/config.py backend/.env.example
git commit -m "feat: add durable service template store"
```

### Task 3: Expose template management APIs and run-selection validation

**Files:**
- Create: `backend/app/api/templates.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/api/onboarding.py`
- Modify: `backend/app/services/runtime_config.py`
- Create: `backend/tests/test_templates_api.py`
- Modify: `backend/tests/test_runtime_preflight.py`
- Modify: `backend/tests/test_run_lifecycle_api.py`

**Step 1: Write the failing API tests**

```python
@pytest.mark.anyio
async def test_list_templates_returns_builtins(async_client) -> None:
    response = await async_client.get("/api/templates")
    assert response.status_code == 200
    assert any(item["slug"] == "slack" for item in response.json())


@pytest.mark.anyio
async def test_create_template_persists_custom_service(async_client) -> None:
    payload = {
        "name": "Notion",
        "slug": "notion",
        "start_url": "https://www.notion.so",
        "fields": [],
        "stages": [{"order": 1, "type": "open_page", "title": "Open Notion"}],
    }
    response = await async_client.post("/api/templates", json=payload)
    assert response.status_code == 201
    assert response.json()["is_builtin"] is False
```

Add onboarding validation coverage that accepts `service_template_ids` and rejects unknown or invalid templates.

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_templates_api.py backend/tests/test_runtime_preflight.py -v`
Expected: FAIL because template routes and template-aware onboarding validation do not exist.

**Step 3: Write minimal implementation**

```python
router = APIRouter(tags=["templates"])


@router.get("/templates", response_model=list[ServiceTemplate])
async def list_templates() -> list[ServiceTemplate]:
    return template_store.list_templates()


@router.post("/templates", response_model=ServiceTemplate, status_code=201)
async def create_template(payload: ServiceTemplateCreate) -> ServiceTemplate:
    return template_store.create_template(payload.model_dump())
```

Update `/api/onboard` so template IDs become the primary selection mechanism. If `service_template_ids` are provided, resolve templates from the store and validate they are launchable. Preserve current behavior for legacy `tools_requested` only as a temporary compatibility path.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_templates_api.py backend/tests/test_runtime_preflight.py backend/tests/test_run_lifecycle_api.py -v`
Expected: PASS, with template APIs working and onboarding run creation validating selected templates.

**Step 5: Commit**

```bash
git add backend/app/api/templates.py backend/app/main.py backend/app/api/onboarding.py backend/app/services/runtime_config.py backend/tests/test_templates_api.py backend/tests/test_runtime_preflight.py backend/tests/test_run_lifecycle_api.py
git commit -m "feat: add service template APIs"
```

### Task 4: Add template snapshots and a generic backend stage runner

**Files:**
- Create: `backend/app/agents/template_runner.py`
- Modify: `backend/app/agents/orchestrator.py`
- Modify: `backend/app/core/state.py`
- Modify: `backend/app/models/run.py`
- Create: `backend/tests/test_template_runner.py`
- Modify: `backend/tests/test_orchestrator.py`
- Modify: `backend/tests/test_state.py`

**Step 1: Write the failing runner tests**

```python
from app.agents.template_runner import run_template_service


def test_template_runner_advances_stage_progress(run_fixture, template_fixture) -> None:
    result = run_template_service(run_fixture.id, run_fixture.employee, template_fixture)

    updated = run_store.get(run_fixture.id)
    assert result["success"] is True
    assert updated is not None
    assert updated.agents[0].current_step == "Provisioned"
    assert any("Open Slack admin" in entry.message for entry in updated.audit_log)


def test_approval_stage_creates_blocker(run_fixture, approval_template_fixture) -> None:
    run_template_service(run_fixture.id, run_fixture.employee, approval_template_fixture)
    updated = run_store.get(run_fixture.id)
    assert updated is not None
    assert updated.blockers
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_runner.py backend/tests/test_orchestrator.py backend/tests/test_state.py -v`
Expected: FAIL because there is no generic template runner or run snapshot behavior.

**Step 3: Write minimal implementation**

```python
def run_template_service(run_id: str, employee: EmployeeCreate, template: ServiceTemplate) -> dict:
    started = begin_agent(run_id, template.slug, template.name)
    for stage in sorted(template.stages, key=lambda item: item.order):
        _log_stage_start(run_id, template, stage)
        _dispatch_stage(run_id, employee, template, stage)
    return complete_agent(run_id, template.slug, template.name, started)
```

In `orchestrator.py`, resolve selected templates from the store, snapshot them onto the run, and replace the hardcoded agent map path with template-driven execution for template-based runs. In `state.py`, support run-level template snapshots while keeping current dashboard agent progress structures.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_runner.py backend/tests/test_orchestrator.py backend/tests/test_state.py -v`
Expected: PASS, with template-driven services producing audit entries, blockers, and service progress.

**Step 5: Commit**

```bash
git add backend/app/agents/template_runner.py backend/app/agents/orchestrator.py backend/app/core/state.py backend/app/models/run.py backend/tests/test_template_runner.py backend/tests/test_orchestrator.py backend/tests/test_state.py
git commit -m "feat: execute onboarding services from templates"
```

### Task 5: Add frontend service-template management and onboarding selection

**Files:**
- Create: `frontend/src/api/templates.ts`
- Modify: `frontend/src/api/types.ts`
- Create: `frontend/src/hooks/useServiceTemplates.ts`
- Create: `frontend/src/routes/services.tsx`
- Create: `frontend/src/routes/-services.test.tsx`
- Create: `frontend/src/components/services/ServiceTemplateList.tsx`
- Create: `frontend/src/components/services/ServiceTemplateEditor.tsx`
- Create: `frontend/src/components/services/ServiceTemplateForm.tsx`
- Modify: `frontend/src/routes/__root.tsx`
- Modify: `frontend/src/routes/onboard.tsx`
- Modify: `frontend/src/components/onboarding/IntakeForm.tsx`
- Modify: `frontend/src/lib/planning.ts`
- Create: `frontend/src/components/onboarding/ServiceTemplateSelector.tsx`
- Create: `frontend/src/components/onboarding/ServiceTemplateSelector.test.tsx`

**Step 1: Write the failing frontend tests**

```tsx
describe("ServiceTemplateSelector", () => {
  it("renders built-in and custom templates and returns selected template ids", async () => {
    render(<ServiceTemplateSelector templates={[slackTemplate, notionTemplate]} value={[]} onChange={onChange} />)
    await user.click(screen.getByLabelText(/Slack/i))
    expect(onChange).toHaveBeenCalledWith(["template-slack"])
  })
})


describe("ServicesPage", () => {
  it("shows built-in templates and create-template entry point", async () => {
    render(<ServicesPage />)
    expect(screen.getByText("Service templates")).toBeTruthy()
  })
})
```

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/onboarding/ServiceTemplateSelector.test.tsx`
Expected: FAIL because the services route, hooks, and selector components do not exist.

**Step 3: Write minimal implementation**

```tsx
export function ServiceTemplateSelector({ templates, value, onChange }: Props) {
  return templates.map((template) => (
    <label key={template.id}>
      <input
        type="checkbox"
        checked={value.includes(template.id)}
        onChange={() => toggleTemplateId(template.id, value, onChange)}
      />
      {template.name}
    </label>
  ))
}
```

Add a `/services` route for template management, update the root nav, fetch template data through React Query, and update the onboarding intake flow to submit `service_template_ids` instead of fixed `tools_requested` when templates are selected.

**Step 4: Run tests to verify they pass**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-services.test.tsx src/components/onboarding/ServiceTemplateSelector.test.tsx src/routes/-onboard.test.tsx`
Expected: PASS with template selection and management UI rendered.

**Step 5: Commit**

```bash
git add frontend/src/api/templates.ts frontend/src/hooks/useServiceTemplates.ts frontend/src/routes/services.tsx frontend/src/routes/-services.test.tsx frontend/src/components/services/ServiceTemplateList.tsx frontend/src/components/services/ServiceTemplateEditor.tsx frontend/src/components/services/ServiceTemplateForm.tsx frontend/src/routes/__root.tsx frontend/src/routes/onboard.tsx frontend/src/components/onboarding/IntakeForm.tsx frontend/src/lib/planning.ts frontend/src/components/onboarding/ServiceTemplateSelector.tsx frontend/src/components/onboarding/ServiceTemplateSelector.test.tsx frontend/src/api/types.ts
git commit -m "feat: add service template management UI"
```

### Task 6: Adapt dashboard/history to template-driven runs and completion snapshots

**Files:**
- Modify: `frontend/src/routes/dashboard.$runId.tsx`
- Modify: `frontend/src/routes/history.tsx`
- Modify: `frontend/src/components/dashboard/AgentCard.tsx`
- Modify: `frontend/src/components/dashboard/AgentDetailPanel.tsx`
- Modify: `frontend/src/components/dashboard/CompletionPanel.tsx`
- Modify: `frontend/src/hooks/useOnboardingRun.ts`
- Modify: `frontend/src/hooks/useRunWebSocket.ts`
- Modify: `frontend/src/routes/-dashboard-agent-focus.test.tsx`
- Modify: `frontend/src/routes/-dashboard-priority.test.tsx`
- Modify: `frontend/src/routes/-history.test.tsx`
- Modify: `frontend/src/routes/-history.property.test.tsx`

**Step 1: Write the failing UI integration tests**

```tsx
it("renders template-backed service metadata on the dashboard", () => {
  renderDashboard(runWithTemplateSnapshots)
  expect(screen.getByText("Slack workspace onboarding")).toBeTruthy()
})

it("preserves historical service names after template edits", () => {
  renderHistory([runWithTemplateSnapshot])
  expect(screen.getByText("Notion workspace setup")).toBeTruthy()
})
```

**Step 2: Run tests to verify they fail**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx`
Expected: FAIL because run fixtures and components do not yet understand template-backed snapshots.

**Step 3: Write minimal implementation**

```tsx
const displayName = agent.template_snapshot?.name ?? agent.name
const stageSummary = agent.template_snapshot?.stages?.length
  ? `${agent.completed_steps.length}/${agent.template_snapshot.stages.length} stages`
  : null
```

Update dashboard and history rendering to prefer template snapshot metadata when present while preserving compatibility with legacy runs.

**Step 4: Run tests to verify they pass**

Run: `cd frontend && ./node_modules/.bin/vitest run src/routes/-dashboard-agent-focus.test.tsx src/routes/-dashboard-priority.test.tsx src/routes/-history.test.tsx src/routes/-history.property.test.tsx src/components/dashboard/CompletionPanel.test.tsx`
Expected: PASS, with template-driven service runs rendering correctly in live and historical views.

**Step 5: Commit**

```bash
git add frontend/src/routes/dashboard.$runId.tsx frontend/src/routes/history.tsx frontend/src/components/dashboard/AgentCard.tsx frontend/src/components/dashboard/AgentDetailPanel.tsx frontend/src/components/dashboard/CompletionPanel.tsx frontend/src/hooks/useOnboardingRun.ts frontend/src/hooks/useRunWebSocket.ts frontend/src/routes/-dashboard-agent-focus.test.tsx frontend/src/routes/-dashboard-priority.test.tsx frontend/src/routes/-history.test.tsx frontend/src/routes/-history.property.test.tsx
git commit -m "feat: render template-driven runs in dashboard and history"
```

### Task 7: Verify end-to-end behavior and align product docs

**Files:**
- Modify: `README.md`
- Modify: `ONBOARDOS_TECHNICAL_DOCS.md`
- Modify: `spec/design.md`
- Modify: `spec/requirements.md`
- Modify: `spec/tasks.md`
- Create: `backend/tests/test_template_properties.py`

**Step 1: Write the failing invariant/property tests**

```python
@given(template_edit_sequences())
def test_template_edits_do_not_mutate_historical_run_snapshots(sequence) -> None:
    initial_run, edited_template = apply_sequence(sequence)
    assert initial_run.template_snapshots != []
    assert initial_run.template_snapshots[0].name != edited_template.name or initial_run.template_snapshots[0].id == edited_template.id
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest backend/tests/test_template_properties.py -v`
Expected: FAIL because run snapshots and invariant coverage are incomplete.

**Step 3: Write minimal implementation**

```python
def snapshot_template(template: ServiceTemplate) -> ServiceTemplateSnapshot:
    return ServiceTemplateSnapshot.model_validate(template.model_dump())
```

Update docs so product copy reflects template-driven onboarding rather than a fixed set of tools.

**Step 4: Run final verification**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS for the full backend suite.

Run: `cd frontend && npm run type-check`
Expected: PASS with updated route generation and types.

Run: `cd frontend && npm run build`
Expected: PASS with production bundle generation.

**Step 5: Commit**

```bash
git add README.md ONBOARDOS_TECHNICAL_DOCS.md spec/design.md spec/requirements.md spec/tasks.md backend/tests/test_template_properties.py
git commit -m "docs: align product story with template-driven onboarding"
```
