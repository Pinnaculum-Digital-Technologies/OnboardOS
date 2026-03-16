# Backend Template Validation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Validate template field definitions and `fill_fields` mappings in the backend before templates are persisted.

**Architecture:** Keep validation inside `TemplateStore` so both create and update paths share one enforcement point. Reject invalid payloads with `ValueError`, letting the FastAPI layer keep returning `400` responses with concrete messages.

**Tech Stack:** FastAPI, Pydantic, pytest

---

### Task 1: Add failing store tests for template field validation

**Files:**
- Modify: `backend/tests/test_template_store.py`
- Reference: `backend/app/services/template_store.py`

**Step 1: Write the failing tests**

```python
def test_create_template_rejects_duplicate_field_keys(tmp_path: Path):
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Duplicate template field key"):
        store.create_template({
            "name": "Okta",
            "slug": "okta",
            "start_url": "https://acme.okta.com/admin",
            "fields": [
                {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
                {"key": "employee_email", "label": "Invitee email", "source_type": "employee", "source_key": "email"},
            ],
            "stages": [],
        })


def test_create_template_allows_fill_mappings_without_declared_fields(tmp_path: Path):
    store = TemplateStore(tmp_path / "service_templates.json")

    template = store.create_template({
        "name": "Google Workspace",
        "slug": "gsuite",
        "start_url": "https://admin.google.com",
        "fields": [],
        "stages": [
            {"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"employee_email": "invitee_email"}},
        ],
    })

    assert template.stages[0].field_mappings == {"employee_email": "invitee_email"}


def test_create_template_rejects_unknown_fill_mapping_source_when_fields_exist(tmp_path: Path):
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Unknown template field key"):
        store.create_template({
            "name": "Google Workspace",
            "slug": "gsuite",
            "start_url": "https://admin.google.com",
            "fields": [
                {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
            ],
            "stages": [
                {"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"manager_email": "invitee_email"}},
            ],
        })
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py`
Expected: FAIL on missing validation behavior

**Step 3: Write minimal implementation**
- Add a private validation helper in `backend/app/services/template_store.py`.
- Trim and validate field keys/labels.
- Enforce conditional `fill_fields` source-key validation.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py`
Expected: PASS

### Task 2: Cover update-path validation at the store layer

**Files:**
- Modify: `backend/tests/test_template_store.py`
- Modify: `backend/app/services/template_store.py`

**Step 1: Write the failing test**

```python
def test_update_template_rejects_unknown_fill_mapping_source_when_fields_exist(tmp_path: Path):
    store = TemplateStore(tmp_path / "service_templates.json")
    template = store.create_template({
        "name": "Okta",
        "slug": "okta",
        "start_url": "https://acme.okta.com/admin",
        "fields": [{"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"}],
        "stages": [],
    })

    with pytest.raises(ValueError, match="Unknown template field key"):
        store.update_template(template.id, {
            "name": "Okta",
            "slug": "okta",
            "start_url": "https://acme.okta.com/admin",
            "fields": [{"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"}],
            "stages": [{"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"manager_email": "invitee_email"}}],
        })
```

**Step 2: Run test to verify it fails**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py::test_update_template_rejects_unknown_fill_mapping_source_when_fields_exist`
Expected: FAIL before update-path validation is shared correctly

**Step 3: Write minimal implementation**
- Ensure both create and update paths call the same validation helper before persisting.

**Step 4: Run the targeted test**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py::test_update_template_rejects_unknown_fill_mapping_source_when_fields_exist`
Expected: PASS

### Task 3: Add API regression tests for `400` responses

**Files:**
- Modify: `backend/tests/test_templates_api.py`
- Reference: `backend/app/api/templates.py`

**Step 1: Write the failing tests**

```python
def test_create_template_returns_400_for_unknown_fill_mapping_source(client):
    response = client.post("/api/templates", json={
        "name": "Google Workspace",
        "slug": "gsuite",
        "start_url": "https://admin.google.com",
        "fields": [{"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email", "required": False, "default_value": None}],
        "stages": [{"order": 1, "type": "fill_fields", "title": "Invite user", "instructions": None, "target": None, "field_mappings": {"manager_email": "invitee_email"}, "requires_approval": False, "verification_rule": None, "continue_on_failure": False, "status": "pending"}],
    })

    assert response.status_code == 400
    assert "Unknown template field key" in response.json()["detail"]
```

Add a similar update-path test.

**Step 2: Run tests to verify they fail**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_templates_api.py`
Expected: FAIL on missing `400` path

**Step 3: Write minimal implementation**
- Only adjust API handling if needed; prefer relying on existing `ValueError` -> `400` behavior.

**Step 4: Run tests to verify they pass**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_templates_api.py`
Expected: PASS

### Task 4: Run full backend verification

**Files:**
- Modify: `backend/app/services/template_store.py`
- Modify: `backend/tests/test_template_store.py`
- Modify: `backend/tests/test_templates_api.py`

**Step 1: Run the relevant backend suite**

Run: `cd backend && ../.venv/bin/pytest -q tests/test_template_store.py tests/test_templates_api.py`
Expected: PASS

**Step 2: Run the full backend suite**

Run: `cd backend && ../.venv/bin/pytest -q`
Expected: PASS with no regressions

**Step 3: Document any follow-up constraints**
- If error messages are surfaced in the UI later, note the exact message strings now to avoid accidental drift.

