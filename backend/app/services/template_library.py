from __future__ import annotations

from app.models.template import ServiceTemplate


def builtin_templates() -> list[ServiceTemplate]:
    return [
        ServiceTemplate(
            id="builtin-gsuite",
            name="Google Workspace",
            slug="gsuite",
            description="Create a Google Workspace account for the employee.",
            icon="🔵",
            start_url="https://admin.google.com/ac/users",
            is_builtin=True,
            is_editable=False,
            fields=[
                {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
            ],
            stages=[
                {
                    "order": 1,
                    "type": "open_page",
                    "title": "Open Google Workspace admin",
                    "target": "Users page",
                    "instructions": "Open or confirm the Google Workspace admin users page is ready for account creation.",
                },
                {
                    "order": 2,
                    "type": "fill_fields",
                    "title": "Enter account username",
                    "target": "Add user form",
                    "field_mappings": {"employee_email": "username"},
                    "instructions": "Open the add-user flow and use the employee full name and email context to complete account creation details.",
                },
                {
                    "order": 3,
                    "type": "click_action",
                    "title": "Create user account",
                    "target": "Create user button",
                    "instructions": "Submit the add-user form to create the account.",
                },
                {
                    "order": 4,
                    "type": "verify",
                    "title": "Verify account creation",
                    "target": "User confirmation panel",
                    "verification_rule": "The new Google Workspace user account appears as created successfully.",
                },
            ],
        ),
        ServiceTemplate(
            id="builtin-slack",
            name="Slack",
            slug="slack",
            description="Invite the employee to Slack.",
            icon="🟣",
            start_url="https://slack.com/admin",
            is_builtin=True,
            is_editable=False,
            fields=[
                {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
            ],
            stages=[
                {
                    "order": 1,
                    "type": "open_page",
                    "title": "Open Slack admin",
                    "target": "Member invitation flow",
                    "instructions": "Open or confirm the Slack member invitation flow is ready.",
                },
                {
                    "order": 2,
                    "type": "fill_fields",
                    "title": "Enter invitee email",
                    "target": "Invite member form",
                    "field_mappings": {"employee_email": "invitee_email"},
                    "instructions": "Enter the employee email in the Slack invite form.",
                },
                {
                    "order": 3,
                    "type": "click_action",
                    "title": "Send workspace invitation",
                    "target": "Send invite button",
                    "instructions": "Submit the Slack member invitation.",
                },
                {
                    "order": 4,
                    "type": "verify",
                    "title": "Verify invitation",
                    "target": "Invitation confirmation message",
                    "verification_rule": "The Slack invitation confirmation is visible.",
                },
            ],
        ),
        ServiceTemplate(
            id="builtin-github",
            name="GitHub",
            slug="github",
            description="Invite the employee to the GitHub organization.",
            icon="⚫",
            start_url="https://github.com/orgs/YOUR_ORG/people",
            is_builtin=True,
            is_editable=False,
            fields=[
                {"key": "employee_email", "label": "Employee email", "source_type": "employee", "source_key": "email"},
            ],
            stages=[
                {
                    "order": 1,
                    "type": "open_page",
                    "title": "Open GitHub organization people",
                    "target": "Organization people page",
                    "instructions": "Open or confirm the GitHub organization People page is ready for inviting a member.",
                },
                {
                    "order": 2,
                    "type": "fill_fields",
                    "title": "Enter invitee email",
                    "target": "Invite member dialog",
                    "field_mappings": {"employee_email": "username_or_email"},
                    "instructions": "Open the invite member dialog and enter the employee email or username.",
                },
                {
                    "order": 3,
                    "type": "click_action",
                    "title": "Send organization invitation",
                    "target": "Invite member button",
                    "instructions": "Submit the GitHub organization invitation.",
                },
                {
                    "order": 4,
                    "type": "verify",
                    "title": "Verify invitation",
                    "target": "Pending invites list",
                    "verification_rule": "The GitHub organization invitation appears in the pending invites list.",
                },
            ],
        ),
    ]
