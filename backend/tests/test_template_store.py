import json
from pathlib import Path

import pytest

from app.db.sqlite import SQLiteDatabase
from app.repositories.template_repository import TemplateRepository
from app.services.template_store import TemplateStore


def test_store_bootstraps_builtin_templates(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    templates = store.list_templates()

    assert any(template.slug == "slack" for template in templates)
    assert any(template.slug == "gsuite" for template in templates)
    assert any(template.is_builtin for template in templates)


def test_store_persists_templates_across_repository_backed_instances(tmp_path) -> None:
    database = SQLiteDatabase(tmp_path / "onboardos.db")
    repository = TemplateRepository(database)

    first_store = TemplateStore(repository=repository)
    created = first_store.create_template(
        {
            "name": "Notion",
            "slug": "notion",
            "start_url": "https://www.notion.so",
            "fields": [],
            "stages": [{"order": 1, "type": "open_page", "title": "Open Notion admin"}],
        }
    )

    second_store = TemplateStore(repository=repository)
    reloaded = second_store.get_template(created.id)

    assert reloaded is not None
    assert reloaded.slug == "notion"
    assert any(template.slug == "slack" for template in second_store.list_templates())


def test_seeded_builtin_templates_define_real_onboarding_flows() -> None:
    payload = json.loads((Path(__file__).resolve().parents[1] / "data" / "service_templates.json").read_text(encoding="utf-8"))
    templates_by_slug = {template["slug"]: template for template in payload}

    github = templates_by_slug["github"]
    slack = templates_by_slug["slack"]
    gsuite = templates_by_slug["gsuite"]

    assert len(github["stages"]) >= 3
    assert any(stage["type"] == "verify" for stage in github["stages"])
    assert len(slack["stages"]) >= 3
    assert len(gsuite["stages"]) >= 3


def test_store_can_save_custom_template(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    created = store.create_template(
        {
            "name": "Notion",
            "slug": "notion",
            "start_url": "https://www.notion.so",
            "fields": [],
            "stages": [{"order": 1, "type": "open_page", "title": "Open Notion admin"}],
        }
    )

    assert created.slug == "notion"
    assert created.is_builtin is False
    assert any(template.id == created.id for template in store.list_templates())


def test_create_template_rejects_duplicate_field_keys(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Duplicate template field key"):
        store.create_template(
            {
                "name": "Okta",
                "slug": "okta",
                "start_url": "https://acme.okta.com/admin",
                "fields": [
                    {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
                    {"key": "employee_email", "label": "Invitee email", "source_type": "employee", "source_key": "email"},
                ],
                "stages": [],
            }
        )


def test_create_template_allows_fill_mappings_without_declared_fields(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    template = store.create_template(
        {
            "name": "Google Workspace",
            "slug": "gsuite",
            "start_url": "https://admin.google.com",
            "fields": [],
            "stages": [
                {"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"employee_email": "invitee_email"}},
            ],
        }
    )

    assert template.stages[0].field_mappings == {"employee_email": "invitee_email"}


def test_create_template_rejects_unknown_fill_mapping_source_when_fields_exist(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Unknown template field key"):
        store.create_template(
            {
                "name": "Google Workspace",
                "slug": "gsuite",
                "start_url": "https://admin.google.com",
                "fields": [
                    {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
                ],
                "stages": [
                    {"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"manager_email": "invitee_email"}},
                ],
            }
        )


def test_update_template_rejects_unknown_fill_mapping_source_when_fields_exist(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    template = store.create_template(
        {
            "name": "Okta",
            "slug": "okta",
            "start_url": "https://acme.okta.com/admin",
            "fields": [{"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"}],
            "stages": [],
        }
    )

    with pytest.raises(ValueError, match="Unknown template field key"):
        store.update_template(
            template.id,
            {
                "name": "Okta",
                "slug": "okta",
                "start_url": "https://acme.okta.com/admin",
                "fields": [{"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"}],
                "stages": [
                    {"order": 1, "type": "fill_fields", "title": "Invite user", "field_mappings": {"manager_email": "invitee_email"}},
                ],
            },
        )


def test_create_template_rejects_click_action_without_target(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Action label or selector is required"):
        store.create_template(
            {
                "name": "GitHub",
                "slug": "github",
                "start_url": "https://github.com/orgs/acme/people",
                "fields": [],
                "stages": [{"order": 1, "type": "click_action", "title": "Invite member", "target": "   "}],
            }
        )


def test_create_template_rejects_click_action_with_url_target(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Click-action target cannot be a URL"):
        store.create_template(
            {
                "name": "WorkOS",
                "slug": "work-os",
                "start_url": "https://workos.com",
                "fields": [],
                "stages": [{"order": 1, "type": "click_action", "title": "Open sign in", "target": "https://workos.com/"}],
            }
        )


def test_create_template_rejects_fill_fields_without_destination(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Destination field is required"):
        store.create_template(
            {
                "name": "Google Workspace",
                "slug": "gsuite",
                "start_url": "https://admin.google.com",
                "fields": [],
                "stages": [
                    {
                        "order": 1,
                        "type": "fill_fields",
                        "title": "Invite user",
                        "field_mappings": {"employee_email": "   "},
                    }
                ],
            }
        )


def test_create_template_rejects_verify_without_rule(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")

    with pytest.raises(ValueError, match="Verification rule is required"):
        store.create_template(
            {
                "name": "Slack",
                "slug": "slack-custom",
                "start_url": "https://slack.com/admin",
                "fields": [],
                "stages": [{"order": 1, "type": "verify", "title": "Confirm invite", "verification_rule": "   "}],
            }
        )


def test_evaluate_template_readiness_reports_warning_for_approval_stage(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    template = store.create_template(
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

    report = store.evaluate_template_readiness(template)

    assert report.status == "warning"
    assert [issue.code for issue in report.issues] == ["approval_required"]


def test_evaluate_template_readiness_reports_blocking_when_template_has_no_stages(tmp_path) -> None:
    store = TemplateStore(tmp_path / "service_templates.json")
    template = store.create_template(
        {
            "name": "CRM",
            "slug": "crm",
            "start_url": "https://crm.example.com/admin",
            "fields": [],
            "stages": [],
        }
    )

    report = store.evaluate_template_readiness(template)

    assert report.status == "blocked"
    assert [issue.code for issue in report.issues] == ["no_stages"]
