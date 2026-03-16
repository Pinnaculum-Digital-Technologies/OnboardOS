import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { Route } from "./services"

const createMutateAsync = vi.fn()
const updateMutateAsync = vi.fn()
const cloneMutateAsync = vi.fn()

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
}))

vi.mock("@/hooks/useServiceTemplates", () => ({
  useServiceTemplates: () => ({
    data: [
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
        stages: [],
      },
    ],
    isPending: false,
    isError: false,
  }),
  useCreateServiceTemplate: () => ({
    mutateAsync: createMutateAsync,
  }),
  useUpdateServiceTemplate: () => ({
    mutateAsync: updateMutateAsync,
  }),
  useCloneServiceTemplate: () => ({
    mutateAsync: cloneMutateAsync,
  }),
}))

const ServicesPage = Route as unknown as () => JSX.Element

describe("ServicesPage", () => {
  beforeEach(() => {
    createMutateAsync.mockReset()
    updateMutateAsync.mockReset()
    cloneMutateAsync.mockReset()
  })

  it("shows the service workspace without surfacing built-ins", () => {
    render(<ServicesPage />)

    expect(screen.getByText(/^Services$/i)).toBeTruthy()
    expect(screen.getByText(/Create service/i)).toBeTruthy()
    expect(screen.queryByText("Slack")).toBeNull()
  })

  it("blocks submit locally when required service fields are missing", async () => {
    render(<ServicesPage />)

    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toBe("Complete the required service details")
    })

    expect(createMutateAsync).not.toHaveBeenCalled()
  })

  it("blocks submit locally for duplicate field keys, then submits after fixing them", async () => {
    createMutateAsync.mockResolvedValueOnce({ id: "custom-okta" })

    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Okta" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "okta" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://acme.okta.com/admin" } })
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Field 2 key"), { target: { value: "employee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toBe("Duplicate template field key")
    })
    expect(createMutateAsync).not.toHaveBeenCalled()

    fireEvent.change(screen.getByLabelText("Field 2 key"), { target: { value: "employee_secondary_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(createMutateAsync).toHaveBeenCalledTimes(1)
    })
  }, 10000)

  it("blocks submit locally when a click-action stage has no target", async () => {
    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "GitHub" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "github" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://github.com/orgs/acme/people" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "click_action" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toBe("Action label or selector is required")
    })

    expect(createMutateAsync).not.toHaveBeenCalled()
  })

  it("blocks submit locally when a fill-fields stage has no destination", async () => {
    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Google Workspace" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "gsuite" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://admin.google.com/ac/users" } })
    fireEvent.change(screen.getByLabelText("Stage 1 type"), { target: { value: "fill_fields" } })
    fireEvent.change(screen.getByLabelText("Stage 1 source field"), { target: { value: "employee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toBe("Destination field is required")
    })

    expect(createMutateAsync).not.toHaveBeenCalled()
  })

  it("renders parsed backend validation errors inline", async () => {
    createMutateAsync.mockRejectedValueOnce({
      response: {
        data: {
          detail: "Duplicate template field key",
        },
      },
    })

    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Okta" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "okta" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://acme.okta.com/admin" } })
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Field 2 key"), { target: { value: "employee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getAllByText("Duplicate template field key").length).toBeGreaterThan(1)
    })
  })

  it("clears prior backend errors after a successful retry", async () => {
    createMutateAsync.mockRejectedValueOnce({
      response: {
        data: {
          detail: "Duplicate template field key",
        },
      },
    })
    createMutateAsync.mockResolvedValueOnce({
      id: "custom-okta",
    })

    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Okta" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "okta" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://acme.okta.com/admin" } })
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.click(screen.getByText("Add field"))
    fireEvent.change(screen.getByLabelText("Field 1 key"), { target: { value: "employee_email" } })
    fireEvent.change(screen.getByLabelText("Field 2 key"), { target: { value: "employee_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toBe("Duplicate template field key")
    })

    fireEvent.change(screen.getByLabelText("Field 2 key"), { target: { value: "employee_secondary_email" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.queryAllByText("Duplicate template field key")).toHaveLength(0)
    })
  }, 10000)

  it("renders a banner for unexpected backend errors", async () => {
    createMutateAsync.mockRejectedValueOnce({
      response: {
        data: {
          detail: "Unexpected backend failure",
        },
      },
    })

    render(<ServicesPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Okta" } })
    fireEvent.change(screen.getByLabelText("Slug"), { target: { value: "okta" } })
    fireEvent.change(screen.getByLabelText("Start URL"), { target: { value: "https://acme.okta.com/admin" } })
    fireEvent.click(screen.getByText("Save service"))

    await waitFor(() => {
      expect(screen.getByText("Unexpected backend failure")).toBeTruthy()
    })
  })
})
