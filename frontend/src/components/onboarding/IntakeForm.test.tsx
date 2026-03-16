import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import { IntakeForm } from "./IntakeForm"

let connectionsData = [
  {
    id: "service-workos",
    name: "WorkOS",
    base_url: "https://dashboard.workos.com/",
    instruction_prompt: "Invite the employee, assign baseline access, and verify they appear in the directory.",
    status: "ready",
    browser_profile_id: "profile-workos",
    last_verified_at: "2026-03-13T09:00:00Z",
    last_error: null,
    created_at: "2026-03-13T09:00:00Z",
    updated_at: "2026-03-13T09:00:00Z",
  },
  {
    id: "service-jira",
    name: "Jira",
    base_url: "https://acme.atlassian.net",
    instruction_prompt: "Invite the employee to Jira and add them to the Engineering workspace.",
    status: "ready",
    browser_profile_id: "profile-jira",
    last_verified_at: "2026-03-13T09:10:00Z",
    last_error: null,
    created_at: "2026-03-13T09:10:00Z",
    updated_at: "2026-03-13T09:10:00Z",
  },
  {
    id: "service-github",
    name: "GitHub",
    base_url: "https://github.com/orgs/acme/people",
    instruction_prompt: "Invite the employee to GitHub and assign the Engineering team.",
    status: "reauth_required",
    browser_profile_id: null,
    last_verified_at: null,
    last_error: "Session expired",
    created_at: "2026-03-13T09:20:00Z",
    updated_at: "2026-03-13T09:20:00Z",
  },
]

const mutateAsync = vi.fn(async (payload: unknown) => ({
  id: "run-1",
  status: "pending",
  employee: payload,
  restart_of_run_id: null,
  agents: [],
  connected_services: [],
  blockers: [],
  audit_log: [],
  created_at: "2026-03-10T00:00:00Z",
  archived_at: null,
  completed_at: null,
  duration_seconds: null,
  completion_summary: null,
  welcome_handoff: null,
}))

vi.mock("@/hooks/useOnboardingRun", () => ({
  useCreateRun: () => ({
    mutateAsync,
    isPending: false,
    isError: false,
    error: null,
  }),
}))

vi.mock("@/hooks/useServiceConnections", () => ({
  useServiceConnections: () => ({
    data: connectionsData,
    isPending: false,
    isError: false,
  }),
}))

describe("IntakeForm", () => {
  beforeEach(() => {
    connectionsData = [
      {
        id: "service-workos",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee, assign baseline access, and verify they appear in the directory.",
        status: "ready",
        browser_profile_id: "profile-workos",
        last_verified_at: "2026-03-13T09:00:00Z",
        last_error: null,
        created_at: "2026-03-13T09:00:00Z",
        updated_at: "2026-03-13T09:00:00Z",
      },
      {
        id: "service-jira",
        name: "Jira",
        base_url: "https://acme.atlassian.net",
        instruction_prompt: "Invite the employee to Jira and add them to the Engineering workspace.",
        status: "ready",
        browser_profile_id: "profile-jira",
        last_verified_at: "2026-03-13T09:10:00Z",
        last_error: null,
        created_at: "2026-03-13T09:10:00Z",
        updated_at: "2026-03-13T09:10:00Z",
      },
      {
        id: "service-github",
        name: "GitHub",
        base_url: "https://github.com/orgs/acme/people",
        instruction_prompt: "Invite the employee to GitHub and assign the Engineering team.",
        status: "reauth_required",
        browser_profile_id: null,
        last_verified_at: null,
        last_error: "Session expired",
        created_at: "2026-03-13T09:20:00Z",
        updated_at: "2026-03-13T09:20:00Z",
      },
    ]
    mutateAsync.mockClear()
  })

  it("renders the onboarding launchpad around ready services", () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    expect(screen.getByText("Step 1")).toBeTruthy()
    expect(screen.getByText("Employee details")).toBeTruthy()
    expect(screen.getByText("Step 2")).toBeTruthy()
    expect(screen.getByText("Ready services")).toBeTruthy()
    expect(screen.getByText("Step 3")).toBeTruthy()
    expect(screen.getByText("Review and launch")).toBeTruthy()
    expect(screen.getByRole("link", { name: "Manage connected services" })).toBeTruthy()
  })

  it("shows saved prompts for ready services and an attention state for services that need recovery", () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    expect(screen.getByText(/Invite the employee to Jira/i)).toBeTruthy()
    expect(screen.getByText(/GitHub needs re-authentication/i)).toBeTruthy()
    expect(screen.queryByRole("checkbox", { name: /GitHub/i })).toBeNull()
  })

  it("lets HR select a ready service and reflects its prompt in the review panel", async () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    fireEvent.click(screen.getByRole("checkbox", { name: /Jira/i }))

    const plan = screen.getByText("Selected services").closest(".app-panel-soft")
    expect(plan).toBeTruthy()

    await waitFor(() => {
      expect(within(plan as HTMLElement).getByText("Jira")).toBeTruthy()
      expect(within(plan as HTMLElement).getByText(/Invite the employee to Jira/i)).toBeTruthy()
    })
  })

  it("blocks launch until at least one ready connected service is selected", () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    expect((screen.getByRole("button", { name: /Choose a service to continue/i }) as HTMLButtonElement).disabled).toBe(true)
  })

  it("submits selected connected service ids directly", async () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    fireEvent.change(screen.getByLabelText("Full name"), { target: { value: "Ada Lovelace" } })
    fireEvent.change(screen.getByLabelText("Work email"), { target: { value: "ada@example.com" } })
    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2026-03-20" } })
    fireEvent.change(screen.getByLabelText("Manager name"), { target: { value: "Grace Hopper" } })
    fireEvent.click(screen.getByRole("checkbox", { name: /Jira/i }))
    fireEvent.click(screen.getByRole("button", { name: "Start onboarding" }))

    await waitFor(() => {
      expect(mutateAsync).toHaveBeenCalledWith(
        expect.objectContaining({
          connected_service_ids: ["service-jira"],
          tools_requested: [],
        }),
      )
    })
  })

  it("summarizes the selected employee and service count in the launch panel", async () => {
    render(<IntakeForm onCreated={vi.fn()} />)

    fireEvent.change(screen.getByLabelText("Full name"), { target: { value: "Ada Lovelace" } })
    fireEvent.click(screen.getByRole("checkbox", { name: /WorkOS/i }))

    await waitFor(() => {
      expect(screen.getByText(/Employee: Ada Lovelace/i)).toBeTruthy()
      expect(screen.getByText(/Ready services selected: 1/i)).toBeTruthy()
    })
  })
})
