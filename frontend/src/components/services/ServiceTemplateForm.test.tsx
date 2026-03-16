import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import type { ServiceTemplate } from "@/api/types"
import { ServiceTemplateForm } from "@/components/services/ServiceTemplateForm"

const baseTemplate: ServiceTemplate = {
  id: "custom-notion",
  name: "Notion",
  slug: "notion",
  description: "Workspace access",
  icon: "⚪",
  start_url: "https://notion.so",
  is_builtin: false,
  is_editable: true,
  status: "active",
  created_at: "2026-03-11T00:00:00Z",
  updated_at: "2026-03-11T00:00:00Z",
  fields: [],
  stages: [],
}

describe("ServiceTemplateForm", () => {
  it("submits a new custom service", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Notion" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "notion" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://notion.so" } })
    fireEvent.change(screen.getByLabelText("Description"), { target: { value: "Workspace access" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "Notion",
          slug: "notion",
          start_url: "https://notion.so",
        }),
      )
    })
  })

  it("supports editing an existing custom service", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm template={baseTemplate} onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Notion Workspace" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          name: "Notion Workspace",
          slug: "notion",
        }),
      )
    })
  })

  it("lets admins add and configure service stages", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Slack" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "slack" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://slack.com/admin" } })
    fireEvent.change(screen.getByLabelText("Stage 1 title"), { target: { value: "Open Slack admin" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "verify" } })
    fireEvent.change(screen.getByLabelText("Stage 1 verification rule"), { target: { value: "Invitation confirmed" } })
    fireEvent.click(screen.getByText("Add stage"))
    fireEvent.change(screen.getByLabelText("Stage 2 title"), { target: { value: "Invite employee" } })
    fireEvent.change(screen.getByLabelText("Stage 2 instructions"), { target: { value: "Use the employee email field" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          stages: [
            expect.objectContaining({
              order: 1,
              type: "verify",
              title: "Open Slack admin",
              verification_rule: "Invitation confirmed",
            }),
            expect.objectContaining({
              order: 2,
              title: "Invite employee",
              instructions: "Use the employee email field",
            }),
          ],
        }),
      )
    })
  })

  it("lets admins reorder and remove stages before submit", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "GitHub" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "github" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://github.com/orgs/acme/people" } })
    fireEvent.change(screen.getByLabelText("Stage 1 title"), { target: { value: "Open people page" } })
    fireEvent.click(screen.getByText("Add stage"))
    fireEvent.change(screen.getByLabelText("Stage 2 title"), { target: { value: "Invite member" } })
    fireEvent.click(screen.getByRole("button", { name: "Move stage 2 up" }))
    fireEvent.click(screen.getByRole("button", { name: "Remove stage 2" }))
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          stages: [
            expect.objectContaining({
              order: 1,
              title: "Invite member",
            }),
          ],
        }),
      )
    })
  }, 30000)

  it("captures stage targets and fill-field mappings", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Google Workspace" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "gsuite" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://admin.google.com/ac/users" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "fill_fields" } })
    fireEvent.change(screen.getByLabelText("Form or section"), { target: { value: "Add user form" } })
    fireEvent.change(screen.getByLabelText("Stage 1 source field"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Stage 1 destination field"), { target: { value: "invitee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          stages: [
            expect.objectContaining({
              type: "fill_fields",
              target: "Add user form",
              field_mappings: {
                employee_email: "invitee_email",
              },
            }),
          ],
        }),
      )
    })
  })

  it("captures click-action targets as action labels", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "GitHub" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "github" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://github.com/orgs/acme/people" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "click_action" } })
    fireEvent.change(screen.getByLabelText("Action label or selector"), { target: { value: "Invite member button" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          stages: [
            expect.objectContaining({
              type: "click_action",
              target: "Invite member button",
            }),
          ],
        }),
      )
    })
  })

  it("lets admins define service fields", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Okta" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "okta" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://acme.okta.com/admin" } })
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.change(screen.getByLabelText("Field 1 label"), { target: { value: "Employee email" } })
    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Field 1 source type"), { target: { value: "employee" } })
    fireEvent.change(screen.getByLabelText("Field 1 source key"), { target: { value: "email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          fields: [
            expect.objectContaining({
              label: "Employee email",
              key: "employee_email",
              source_type: "employee",
              source_key: "email",
            }),
          ],
        }),
      )
    })
  })

  it("offers defined service fields when configuring fill-field mappings", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)

    render(<ServiceTemplateForm onSubmit={onSubmit} />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Google Workspace" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "gsuite" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://admin.google.com/ac/users" } })
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.change(screen.getByLabelText("Field 1 label"), { target: { value: "Employee email" } })
    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "fill_fields" } })

    const sourceFieldInput = screen.getByLabelText("Stage 1 source field") as HTMLInputElement
    expect(sourceFieldInput.getAttribute("list")).toBe("template-field-options")

    fireEvent.change(sourceFieldInput, { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Stage 1 destination field"), { target: { value: "invitee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          stages: [
            expect.objectContaining({
              field_mappings: {
                employee_email: "invitee_email",
              },
            }),
          ],
        }),
      )
    })

    const datalistOption = document.querySelector('#template-field-options option[value="employee_email"]')
    expect(datalistOption).not.toBeNull()
  })

  it("renders banner and inline field errors", () => {
    render(
      <ServiceTemplateForm
        template={{
          ...baseTemplate,
          fields: [
            { key: "employee_email", label: "Employee email", source_type: "employee", source_key: "email", required: false, default_value: null },
            { key: "employee_email", label: "Invitee email", source_type: "employee", source_key: "email", required: false, default_value: null },
          ],
        }}
        onSubmit={vi.fn()}
        submissionError={{
          banner: "Duplicate template field key",
          controlErrors: {
            "field-0-key": "Duplicate template field key",
            "field-1-key": "Duplicate template field key",
          },
        }}
      />,
    )

    expect(screen.getByRole("alert").textContent).toBe("Duplicate template field key")
    expect(screen.getAllByText("Duplicate template field key")).toHaveLength(3)
  })

  it("renders inline required service detail errors", () => {
    render(
      <ServiceTemplateForm
        onSubmit={vi.fn()}
        submissionError={{
          banner: "Complete the required service details",
          controlErrors: {
            "service-name": "Service name is required",
            "service-slug": "Slug is required",
            "service-url": "Start URL is required",
          },
        }}
      />,
    )

    expect(screen.getByRole("alert").textContent).toBe("Complete the required service details")
    expect(screen.getByText("Service name is required")).toBeTruthy()
    expect(screen.getByText("Slug is required")).toBeTruthy()
    expect(screen.getByText("Start URL is required")).toBeTruthy()
  })

  it("renders inline stage mapping errors", () => {
    render(
      <ServiceTemplateForm
        template={{
          ...baseTemplate,
          stages: [
            {
              order: 1,
              type: "fill_fields",
              title: "Invite user",
              instructions: null,
              target: null,
              field_mappings: { manager_email: "invitee_email" },
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
          ],
        }}
        onSubmit={vi.fn()}
        submissionError={{
          banner: "Unknown template field key: manager_email",
          controlErrors: {
            "stage-0-mapping-0-source": "Unknown template field key: manager_email",
          },
        }}
      />,
    )

    expect(screen.getAllByText("Unknown template field key: manager_email")).toHaveLength(2)
  })

  it("renders inline stage-specific target and verification errors", () => {
    render(
      <ServiceTemplateForm
        template={{
          ...baseTemplate,
          stages: [
            {
              order: 1,
              type: "click_action",
              title: "Invite member",
              instructions: null,
              target: null,
              field_mappings: {},
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
            {
              order: 2,
              type: "fill_fields",
              title: "Enter email",
              instructions: null,
              target: "Invite form",
              field_mappings: {},
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
            {
              order: 3,
              type: "verify",
              title: "Confirm invite",
              instructions: null,
              target: null,
              field_mappings: {},
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
          ],
        }}
        onSubmit={vi.fn()}
        submissionError={{
          banner: "Action label or selector is required",
          controlErrors: {
            "stage-0-target": "Action label or selector is required",
            "stage-1-mapping-0-destination": "Destination field is required",
            "stage-2-verification-rule": "Verification rule is required",
          },
        }}
      />,
    )

    expect(screen.getAllByText("Action label or selector is required")).toHaveLength(2)
    expect(screen.getByText("Destination field is required")).toBeTruthy()
    expect(screen.getByText("Verification rule is required")).toBeTruthy()
  })

  it("uses stage-aware target labels", () => {
    render(<ServiceTemplateForm onSubmit={vi.fn()} />)

    expect(screen.getByLabelText("Open page target")).toBeTruthy()

    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "fill_fields" } })
    expect(screen.getByLabelText("Form or section")).toBeTruthy()

    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "click_action" } })
    expect(screen.getByLabelText("Action label or selector")).toBeTruthy()

    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "approval" } })
    expect(screen.getByLabelText("Approval subject")).toBeTruthy()

    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "verify" } })
    expect(screen.getByLabelText("Evidence target")).toBeTruthy()
  })

  it("requests targeted error clearing when a flagged control changes", () => {
    const onClearErrors = vi.fn()

    render(
      <ServiceTemplateForm
        template={{
          ...baseTemplate,
          fields: [{ key: "employee_email", label: "Employee email", source_type: "employee", source_key: "email", required: false, default_value: null }],
        }}
        onSubmit={vi.fn()}
        onClearErrors={onClearErrors}
        submissionError={{
          banner: "Duplicate template field key",
          controlErrors: {
            "field-0-key": "Duplicate template field key",
          },
        }}
      />,
    )

    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_primary_email" } })

    expect(onClearErrors).toHaveBeenCalledWith(["field-0-key"])
  })

  it("clears targeted stage errors when flagged controls change", () => {
    const onClearErrors = vi.fn()

    render(
      <ServiceTemplateForm
        template={{
          ...baseTemplate,
          stages: [
            {
              order: 1,
              type: "click_action",
              title: "Invite member",
              instructions: null,
              target: null,
              field_mappings: {},
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
            {
              order: 2,
              type: "verify",
              title: "Confirm invite",
              instructions: null,
              target: null,
              field_mappings: {},
              requires_approval: false,
              verification_rule: null,
              continue_on_failure: false,
              status: "pending",
            },
          ],
        }}
        onSubmit={vi.fn()}
        onClearErrors={onClearErrors}
        submissionError={{
          banner: "Action label or selector is required",
          controlErrors: {
            "stage-0-target": "Action label or selector is required",
            "stage-1-verification-rule": "Verification rule is required",
          },
        }}
      />,
    )

    fireEvent.change(screen.getByLabelText("Action label or selector"), { target: { value: "Invite member button" } })
    fireEvent.change(screen.getByLabelText("Stage 2 verification rule"), { target: { value: "Invitation appears" } })

    expect(onClearErrors).toHaveBeenCalledWith(["stage-0-target"])
    expect(onClearErrors).toHaveBeenCalledWith(["stage-1-verification-rule"])
  })
})
