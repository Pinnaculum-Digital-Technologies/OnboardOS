from app.models.template import ServiceTemplate, TemplateField, TemplateStage


def test_service_template_accepts_structured_stage_types() -> None:
    template = ServiceTemplate(
        id="slack-onboarding",
        name="Slack Workspace Onboarding",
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
            TemplateStage(order=1, type="open_page", title="Open Slack admin"),
            TemplateStage(
                order=2,
                type="fill_fields",
                title="Enter invitee email",
                field_mappings={"employee_email": "invitee_email"},
            ),
        ],
    )

    assert template.stages[0].type == "open_page"
    assert template.stages[1].field_mappings == {"employee_email": "invitee_email"}


def test_service_template_defaults_optional_metadata() -> None:
    template = ServiceTemplate(
        id="custom-service",
        name="Custom Service",
        slug="custom-service",
        start_url="https://example.com/admin",
        is_builtin=False,
        is_editable=True,
    )

    assert template.description is None
    assert template.icon is None
    assert template.status == "active"
    assert template.fields == []
    assert template.stages == []
