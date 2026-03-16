import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import type { ServiceConnection, ServiceTemplate, TemplateReadinessReport } from "@/api/types"
import { ServiceTemplateSelector } from "@/components/onboarding/ServiceTemplateSelector"


const templates: ServiceTemplate[] = [
  {
    id: "builtin-slack",
    name: "Slack",
    slug: "slack",
    description: "Workspace onboarding",
    icon: "🟣",
    start_url: "https://slack.com/admin",
    is_builtin: true,
    is_editable: false,
    status: "active",
    created_at: "2026-03-11T00:00:00Z",
    updated_at: "2026-03-11T00:00:00Z",
    fields: [],
    stages: [
      {
        order: 1,
        type: "open_page",
        title: "Open admin",
        instructions: null,
        target: "Slack admin",
        field_mappings: {},
        requires_approval: false,
        verification_rule: null,
        continue_on_failure: false,
        status: "pending",
      },
    ],
  },
  {
    id: "custom-notion",
    name: "Notion",
    slug: "notion",
    description: "Knowledge base access",
    icon: "⚪",
    start_url: "https://notion.so",
    is_builtin: false,
    is_editable: true,
    status: "active",
    created_at: "2026-03-11T00:00:00Z",
    updated_at: "2026-03-11T00:00:00Z",
    fields: [],
    stages: [
      {
        order: 1,
        type: "open_page",
        title: "Open workspace",
        instructions: null,
        target: "Notion admin",
        field_mappings: {},
        requires_approval: false,
        verification_rule: null,
        continue_on_failure: false,
        status: "pending",
      },
      {
        order: 2,
        type: "verify",
        title: "Verify invite",
        instructions: null,
        target: "Members table",
        field_mappings: {},
        requires_approval: false,
        verification_rule: "User appears",
        continue_on_failure: false,
        status: "pending",
      },
    ],
  },
]

const readiness: TemplateReadinessReport[] = [
  {
    template_id: "builtin-slack",
    template_name: "Slack",
    status: "warning",
    issues: [{ severity: "warning", code: "approval_required", message: "Includes a human approval stage" }],
  },
]

const connections: ServiceConnection[] = [
  {
    id: "connection-slack",
    template_id: "builtin-slack",
    name: "Slack Admin",
    base_url: "https://slack.com/admin",
    instruction_prompt: "Invite the employee to Slack and verify they appear in the workspace directory.",
    status: "ready",
    browser_profile_id: "profile-slack",
    last_verified_at: "2026-03-13T09:00:00Z",
    last_error: null,
    created_at: "2026-03-13T09:00:00Z",
    updated_at: "2026-03-13T09:00:00Z",
  },
  {
    id: "connection-notion",
    template_id: "custom-notion",
    name: "Notion Workspace",
    base_url: "https://notion.so",
    instruction_prompt: "Invite the employee to Notion and verify access.",
    status: "reauth_required",
    browser_profile_id: "profile-notion",
    last_verified_at: "2026-03-13T09:00:00Z",
    last_error: "Session expired",
    created_at: "2026-03-13T09:00:00Z",
    updated_at: "2026-03-13T09:00:00Z",
  },
]

describe("ServiceTemplateSelector", () => {
  it("renders built-in and custom templates and returns selected template ids", () => {
    const onChange = vi.fn()

    render(<ServiceTemplateSelector templates={templates} value={[]} onChange={onChange} />)

    fireEvent.click(screen.getByLabelText(/Slack/i))

    expect(onChange).toHaveBeenCalledWith(["builtin-slack"])
    expect(screen.getByText(/Workspace onboarding/i)).toBeTruthy()
  })

  it("shows template metadata and inline readiness for selected services", () => {
    render(
      <ServiceTemplateSelector
        templates={templates}
        value={["builtin-slack"]}
        readinessReports={readiness}
        connections={connections}
        onChange={vi.fn()}
      />,
    )

    expect(screen.getByText("Built-in template")).toBeTruthy()
    expect(screen.getByText("1 stage")).toBeTruthy()
    expect(screen.getByText("Warning")).toBeTruthy()
    expect(screen.getByText("Includes a human approval stage")).toBeTruthy()
    expect(screen.getByText("Ready connection: Slack Admin")).toBeTruthy()
  })

  it("shows reauth-required and missing connection states for selected services", () => {
    render(
      <ServiceTemplateSelector
        templates={templates}
        value={["custom-notion", "builtin-slack"]}
        connections={connections}
        onChange={vi.fn()}
      />,
    )

    expect(screen.getByText("Connection requires re-authentication")).toBeTruthy()
    expect(screen.getByText("Ready connection: Slack Admin")).toBeTruthy()
  })
})
