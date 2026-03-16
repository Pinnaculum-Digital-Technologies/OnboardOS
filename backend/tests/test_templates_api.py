import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.anyio
async def test_list_templates_returns_builtins() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/templates")

    assert response.status_code == 200
    assert any(item["slug"] == "slack" for item in response.json())


@pytest.mark.anyio
async def test_list_services_alias_returns_builtins() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/services")

    assert response.status_code == 200
    assert any(item["slug"] == "slack" for item in response.json())


@pytest.mark.anyio
async def test_create_template_persists_custom_service(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    payload = {
        "name": "Notion",
        "slug": "notion",
        "start_url": "https://www.notion.so",
        "fields": [],
        "stages": [{"order": 1, "type": "open_page", "title": "Open Notion"}],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates", json=payload)
        list_response = await client.get("/api/templates")

    assert response.status_code == 201
    assert response.json()["is_builtin"] is False
    assert any(item["slug"] == "notion" for item in list_response.json())


@pytest.mark.anyio
async def test_update_custom_template_persists_changes(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    create_payload = {
        "name": "Notion",
        "slug": "notion",
        "start_url": "https://www.notion.so",
        "fields": [],
        "stages": [{"order": 1, "type": "open_page", "title": "Open Notion"}],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post("/api/templates", json=create_payload)
        template_id = create_response.json()["id"]
        update_response = await client.put(
            f"/api/templates/{template_id}",
            json={
                    **create_payload,
                    "name": "Notion Workspace",
                    "stages": [
                        {"order": 1, "type": "open_page", "title": "Open Notion admin"},
                        {"order": 2, "type": "verify", "title": "Verify access", "verification_rule": "Workspace access confirmed"},
                    ],
                },
            )
        list_response = await client.get("/api/templates")

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Notion Workspace"
    updated = next(item for item in list_response.json() if item["id"] == template_id)
    assert len(updated["stages"]) == 2


@pytest.mark.anyio
async def test_clone_builtin_template_creates_editable_copy(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates/builtin-slack/clone")

    assert response.status_code == 201
    body = response.json()
    assert body["is_builtin"] is False
    assert body["is_editable"] is True
    assert body["name"].startswith("Slack")


@pytest.mark.anyio
async def test_create_template_returns_400_for_unknown_fill_mapping_source(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    payload = {
        "name": "Google Workspace",
        "slug": "gsuite",
        "start_url": "https://admin.google.com",
        "fields": [
            {
                "key": "employee_email",
                "label": "Employee email",
                "source_type": "employee",
                "source_key": "email",
                "required": False,
                "default_value": None,
            }
        ],
        "stages": [
            {
                "order": 1,
                "type": "fill_fields",
                "title": "Invite user",
                "instructions": None,
                "target": None,
                "field_mappings": {"manager_email": "invitee_email"},
                "requires_approval": False,
                "verification_rule": None,
                "continue_on_failure": False,
                "status": "pending",
            }
        ],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates", json=payload)

    assert response.status_code == 400
    assert "Unknown template field key" in response.json()["detail"]


@pytest.mark.anyio
async def test_update_template_returns_400_for_unknown_fill_mapping_source(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    create_payload = {
        "name": "Google Workspace",
        "slug": "gsuite",
        "start_url": "https://admin.google.com",
        "fields": [
            {
                "key": "employee_email",
                "label": "Employee email",
                "source_type": "employee",
                "source_key": "email",
                "required": False,
                "default_value": None,
            }
        ],
        "stages": [],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post("/api/templates", json=create_payload)
        template_id = create_response.json()["id"]
        update_response = await client.put(
            f"/api/templates/{template_id}",
            json={
                **create_payload,
                "stages": [
                    {
                        "order": 1,
                        "type": "fill_fields",
                        "title": "Invite user",
                        "instructions": None,
                        "target": None,
                        "field_mappings": {"manager_email": "invitee_email"},
                        "requires_approval": False,
                        "verification_rule": None,
                        "continue_on_failure": False,
                        "status": "pending",
                    }
                ],
            },
        )

    assert update_response.status_code == 400
    assert "Unknown template field key" in update_response.json()["detail"]


@pytest.mark.anyio
async def test_create_template_returns_400_for_click_action_without_target(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    payload = {
        "name": "GitHub",
        "slug": "github",
        "start_url": "https://github.com/orgs/acme/people",
        "fields": [],
        "stages": [
            {
                "order": 1,
                "type": "click_action",
                "title": "Invite member",
                "instructions": None,
                "target": "   ",
                "field_mappings": {},
                "requires_approval": False,
                "verification_rule": None,
                "continue_on_failure": False,
                "status": "pending",
            }
        ],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates", json=payload)

    assert response.status_code == 400
    assert response.json()["detail"] == "Action label or selector is required"


@pytest.mark.anyio
async def test_create_template_returns_400_for_fill_fields_without_destination(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    payload = {
        "name": "Google Workspace",
        "slug": "gsuite",
        "start_url": "https://admin.google.com",
        "fields": [],
        "stages": [
            {
                "order": 1,
                "type": "fill_fields",
                "title": "Invite user",
                "instructions": None,
                "target": "Invite form",
                "field_mappings": {"employee_email": "   "},
                "requires_approval": False,
                "verification_rule": None,
                "continue_on_failure": False,
                "status": "pending",
            }
        ],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates", json=payload)

    assert response.status_code == 400
    assert response.json()["detail"] == "Destination field is required"


@pytest.mark.anyio
async def test_update_template_returns_400_for_verify_without_rule(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    create_payload = {
        "name": "Slack",
        "slug": "slack-custom",
        "start_url": "https://slack.com/admin",
        "fields": [],
        "stages": [],
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post("/api/templates", json=create_payload)
        template_id = create_response.json()["id"]
        update_response = await client.put(
            f"/api/templates/{template_id}",
            json={
                **create_payload,
                "stages": [
                    {
                        "order": 1,
                        "type": "verify",
                        "title": "Confirm invite",
                        "instructions": None,
                        "target": None,
                        "field_mappings": {},
                        "requires_approval": False,
                        "verification_rule": "   ",
                        "continue_on_failure": False,
                        "status": "pending",
                    }
                ],
            },
        )

    assert update_response.status_code == 400
    assert update_response.json()["detail"] == "Verification rule is required"


@pytest.mark.anyio
async def test_template_readiness_endpoint_returns_summary_and_issues(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    blocked = templates.template_store.create_template(
        {
            "name": "CRM",
            "slug": "crm",
            "start_url": "https://crm.example.com/admin",
            "fields": [],
            "stages": [],
        }
    )
    warning = templates.template_store.create_template(
        {
            "name": "Slack",
            "slug": "slack-custom",
            "start_url": "https://slack.com/admin",
            "fields": [],
            "stages": [
                {"order": 1, "type": "open_page", "title": "Open Slack admin", "target": "People settings"},
                {"order": 2, "type": "approval", "title": "Approve workspace invite"},
            ],
        }
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/templates/readiness",
            json={"template_ids": [blocked.id, warning.id]},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["summary"] == {"ready": 0, "warning": 1, "blocked": 1}
    assert [report["status"] for report in body["templates"]] == ["blocked", "warning"]
    assert body["templates"][0]["issues"][0]["code"] == "no_stages"
    assert body["templates"][1]["issues"][0]["code"] == "approval_required"


@pytest.mark.anyio
async def test_template_readiness_endpoint_returns_404_for_unknown_template(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/templates/readiness", json={"template_ids": ["missing-template"]})

    assert response.status_code == 404
    assert "Service not found" in response.json()["detail"]


@pytest.mark.anyio
async def test_service_readiness_alias_returns_404_for_unknown_service(tmp_path, monkeypatch) -> None:
    from app.api import templates

    monkeypatch.setattr(templates.settings, "SERVICE_TEMPLATES_PATH", str(tmp_path / "service_templates.json"))
    templates.template_store = templates.build_template_store()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/services/readiness", json={"template_ids": ["missing-service"]})

    assert response.status_code == 404
    assert "Service not found" in response.json()["detail"]
