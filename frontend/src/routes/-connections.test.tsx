import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import type { ConnectedService } from "@/api/types"
import { Route } from "./connections"

const createConnectionMutateAsync = vi.fn()
const startAuthMutateAsync = vi.fn()
const completeAuthMutateAsync = vi.fn()
const deleteConnectionMutateAsync = vi.fn()
const refetchConnections = vi.fn()

function buildService(overrides: Partial<ConnectedService> & Pick<ConnectedService, "id" | "name" | "base_url" | "instruction_prompt">): ConnectedService {
  return {
    id: overrides.id,
    name: overrides.name,
    base_url: overrides.base_url,
    instruction_prompt: overrides.instruction_prompt,
    status: overrides.status ?? "draft",
    browser_profile_id: overrides.browser_profile_id ?? null,
    last_verified_at: overrides.last_verified_at ?? null,
    last_error: overrides.last_error ?? null,
    created_at: overrides.created_at ?? "2026-03-13T09:00:00Z",
    updated_at: overrides.updated_at ?? "2026-03-13T09:00:00Z",
  }
}

let connectionsData: ConnectedService[] = [
  buildService({
    id: "service-1",
    name: "WorkOS",
    base_url: "https://dashboard.workos.com/",
    instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
    status: "ready",
    browser_profile_id: "profile-1",
    last_verified_at: "2026-03-13T10:00:00Z",
    updated_at: "2026-03-13T10:00:00Z",
  }),
  buildService({
    id: "service-2",
    name: "Jira",
    base_url: "https://acme.atlassian.net/",
    instruction_prompt: "Invite the employee, assign product access, and verify they land in Jira.",
    status: "reauth_required",
    last_error: "Session expired",
    updated_at: "2026-03-13T10:30:00Z",
  }),
]

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
}))

vi.mock("@/hooks/useServiceConnections", () => ({
  useServiceConnections: () => ({
    data: connectionsData,
    isPending: false,
    isError: false,
    refetch: refetchConnections,
  }),
  useCreateServiceConnection: () => ({
    mutateAsync: createConnectionMutateAsync,
  }),
  useStartServiceConnectionAuth: () => ({
    mutateAsync: startAuthMutateAsync,
  }),
  useCompleteServiceConnectionAuth: () => ({
    mutateAsync: completeAuthMutateAsync,
  }),
  useDeleteServiceConnection: () => ({
    mutateAsync: deleteConnectionMutateAsync,
  }),
}))

const ConnectionsPage = Route as unknown as () => JSX.Element

function getServiceCard(serviceId: string): HTMLElement {
  const card = screen.getByTestId(`connected-service-card-${serviceId}`)
  if (!card) {
    throw new Error(`Could not find service card for ${serviceId}`)
  }
  return card
}

describe("ConnectionsPage", () => {
  beforeEach(() => {
    connectionsData = [
      buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "ready",
        browser_profile_id: "profile-1",
        last_verified_at: "2026-03-13T10:00:00Z",
        updated_at: "2026-03-13T10:00:00Z",
      }),
      buildService({
        id: "service-2",
        name: "Jira",
        base_url: "https://acme.atlassian.net/",
        instruction_prompt: "Invite the employee, assign product access, and verify they land in Jira.",
        status: "reauth_required",
        last_error: "Session expired",
        updated_at: "2026-03-13T10:30:00Z",
      }),
    ]
    createConnectionMutateAsync.mockReset()
    startAuthMutateAsync.mockReset()
    completeAuthMutateAsync.mockReset()
    deleteConnectionMutateAsync.mockReset()
    refetchConnections.mockReset()
  })

  it("lists existing connected services with service-first status and prompt context", () => {
    render(<ConnectionsPage />)

    expect(screen.getByRole("heading", { name: "Connected Services" })).toBeTruthy()
    expect(within(getServiceCard("service-1")).getByText("WorkOS")).toBeTruthy()
    expect(within(getServiceCard("service-2")).getByText("Jira")).toBeTruthy()
    expect(within(getServiceCard("service-1")).getByText(/Invite the employee and verify/i)).toBeTruthy()
    expect(within(getServiceCard("service-2")).getByText(/Session expired/i)).toBeTruthy()
  })

  it("creates a connected service and completes auth for that service", async () => {
    createConnectionMutateAsync.mockImplementationOnce(async (payload) => {
      const created = buildService({
        id: "service-3",
        name: payload.name,
        base_url: payload.base_url,
        instruction_prompt: payload.instruction_prompt,
      })
      connectionsData = [...connectionsData, created]
      return created
    })
    startAuthMutateAsync.mockImplementationOnce(async () => {
      connectionsData = connectionsData.map((service) =>
        service.id === "service-3" ? { ...service, status: "auth_required" } : service,
      )
      return {
        service: connectionsData.find((service) => service.id === "service-3")!,
        auth_session: {
          id: "auth-session-3",
          service_id: "service-3",
          start_url: "https://acme.atlassian.net/",
          profile_path: "/tmp/jira-admin",
          status: "awaiting_admin",
          last_error: null,
          created_at: "2026-03-13T09:01:00Z",
          updated_at: "2026-03-13T09:01:00Z",
        },
      }
    })
    completeAuthMutateAsync.mockResolvedValueOnce({
      service: buildService({
        id: "service-3",
        name: "Jira",
        base_url: "https://acme.atlassian.net/",
        instruction_prompt: "Invite the employee, assign access, and verify they appear in Jira.",
        status: "ready",
        browser_profile_id: "profile-3",
        last_verified_at: "2026-03-13T09:02:00Z",
        updated_at: "2026-03-13T09:02:00Z",
      }),
      browser_profile: {
        id: "profile-3",
        provider: "filesystem",
        profile_path: "/tmp/jira-admin",
        remote_profile_id: null,
        status: "ready",
        last_verified_at: "2026-03-13T09:02:00Z",
        created_at: "2026-03-13T09:02:00Z",
        updated_at: "2026-03-13T09:02:00Z",
      },
    })

    render(<ConnectionsPage />)

    fireEvent.change(screen.getByLabelText("Service name"), { target: { value: "Jira" } })
    fireEvent.change(screen.getByLabelText("Service URL"), { target: { value: "https://acme.atlassian.net/" } })
    fireEvent.change(screen.getByLabelText("What should Nova do here?"), {
      target: { value: "Invite the employee, assign access, and verify they appear in Jira." },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save service" }))

    await waitFor(() => {
      expect(createConnectionMutateAsync).toHaveBeenCalledWith({
        name: "Jira",
        base_url: "https://acme.atlassian.net/",
        instruction_prompt: "Invite the employee, assign access, and verify they appear in Jira.",
      })
    })

    fireEvent.click(within(getServiceCard("service-3")).getByRole("button", { name: "Authenticate service" }))

    await waitFor(() => {
      expect(startAuthMutateAsync).toHaveBeenCalledWith("service-3")
    })

    expect(screen.getByText(/Selected service: Jira/i)).toBeTruthy()
    expect(screen.getByText(/Sign in in the opened browser/i)).toBeTruthy()

    fireEvent.click(screen.getByRole("button", { name: "Finish setup" }))

    await waitFor(() => {
      expect(completeAuthMutateAsync).toHaveBeenCalledWith({
        connectionId: "service-3",
        payload: { profile_path: null, remote_profile_id: null },
      })
    })
  })

  it("shows recovery actions when auth falls back to a blank page", async () => {
    startAuthMutateAsync.mockResolvedValueOnce({
      service: buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "auth_required",
        updated_at: "2026-03-13T09:01:00Z",
      }),
      auth_session: {
        id: "auth-session-1",
        service_id: "service-1",
        start_url: "about:blank",
        profile_path: "/tmp/workos-admin",
        status: "awaiting_admin",
        last_error: "The service page did not stay open automatically. Use the opened browser window to navigate to the service URL and sign in.",
        created_at: "2026-03-13T09:01:00Z",
        updated_at: "2026-03-13T09:01:00Z",
      },
    })

    render(<ConnectionsPage />)

    fireEvent.click(within(getServiceCard("service-1")).getByRole("button", { name: "Authenticate service" }))

    await waitFor(() => {
      expect(startAuthMutateAsync).toHaveBeenCalledWith("service-1")
    })

    expect(screen.getByRole("link", { name: "Open service URL" }).getAttribute("href")).toBe("https://dashboard.workos.com/")
    expect(screen.getAllByRole("button", { name: "Retry auth" }).length).toBeGreaterThan(0)
  })

  it("keeps live auth state scoped to the service that started it", async () => {
    startAuthMutateAsync.mockResolvedValueOnce({
      service: buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "auth_required",
        updated_at: "2026-03-13T09:01:00Z",
      }),
      auth_session: {
        id: "auth-session-1",
        service_id: "service-1",
        start_url: "https://dashboard.workos.com/",
        profile_path: "/tmp/workos-admin",
        status: "awaiting_admin",
        last_error: null,
        created_at: "2026-03-13T09:01:00Z",
        updated_at: "2026-03-13T09:01:00Z",
      },
    })
    completeAuthMutateAsync.mockResolvedValueOnce({
      service: buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "ready",
        browser_profile_id: "profile-1",
        last_verified_at: "2026-03-13T09:03:00Z",
        updated_at: "2026-03-13T09:03:00Z",
      }),
      browser_profile: {
        id: "profile-1",
        provider: "filesystem",
        profile_path: "/tmp/workos-admin",
        remote_profile_id: null,
        status: "ready",
        last_verified_at: "2026-03-13T09:03:00Z",
        created_at: "2026-03-13T09:03:00Z",
        updated_at: "2026-03-13T09:03:00Z",
      },
    })

    render(<ConnectionsPage />)

    fireEvent.click(within(getServiceCard("service-1")).getByRole("button", { name: "Authenticate service" }))

    await waitFor(() => {
      expect(startAuthMutateAsync).toHaveBeenCalledWith("service-1")
    })

    expect(screen.getByText(/Selected service: WorkOS/i)).toBeTruthy()
    expect(screen.getByRole("button", { name: "Finish setup" })).toBeTruthy()

    fireEvent.click(within(getServiceCard("service-2")).getByText("Jira"))

    expect(screen.getByText(/Selected service: Jira/i)).toBeTruthy()
    expect(screen.queryByRole("button", { name: "Finish setup" })).toBeNull()

    fireEvent.click(within(getServiceCard("service-1")).getByText("WorkOS"))
    fireEvent.click(screen.getByRole("button", { name: "Finish setup" }))

    await waitFor(() => {
      expect(completeAuthMutateAsync).toHaveBeenCalledWith({
        connectionId: "service-1",
        payload: { profile_path: null, remote_profile_id: null },
      })
    })
  })

  it("lets an auth_required service finish setup after the page loses local auth-session state", async () => {
    connectionsData = [
      buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "auth_required",
        updated_at: "2026-03-13T10:00:00Z",
      }),
    ]
    completeAuthMutateAsync.mockResolvedValueOnce({
      service: buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "ready",
        browser_profile_id: "profile-1",
        last_verified_at: "2026-03-13T10:03:00Z",
        updated_at: "2026-03-13T10:03:00Z",
      }),
      browser_profile: {
        id: "profile-1",
        provider: "filesystem",
        profile_path: "/tmp/workos-admin",
        remote_profile_id: null,
        status: "ready",
        last_verified_at: "2026-03-13T10:03:00Z",
        created_at: "2026-03-13T10:03:00Z",
        updated_at: "2026-03-13T10:03:00Z",
      },
    })

    render(<ConnectionsPage />)

    expect(screen.getByRole("button", { name: "Finish setup" })).toBeTruthy()
    fireEvent.click(screen.getByRole("button", { name: "Finish setup" }))

    await waitFor(() => {
      expect(completeAuthMutateAsync).toHaveBeenCalledWith({
        connectionId: "service-1",
        payload: { profile_path: null, remote_profile_id: null },
      })
    })
  })

  it("refreshes service state when finish setup verification fails", async () => {
    connectionsData = [
      buildService({
        id: "service-1",
        name: "WorkOS",
        base_url: "https://dashboard.workos.com/",
        instruction_prompt: "Invite the employee and verify they appear in the admin directory.",
        status: "auth_required",
        updated_at: "2026-03-13T10:00:00Z",
      }),
    ]
    completeAuthMutateAsync.mockRejectedValueOnce(new Error("verification failed"))

    render(<ConnectionsPage />)

    fireEvent.click(screen.getByRole("button", { name: "Finish setup" }))

    await waitFor(() => {
      expect(completeAuthMutateAsync).toHaveBeenCalledWith({
        connectionId: "service-1",
        payload: { profile_path: null, remote_profile_id: null },
      })
    })
    await waitFor(() => {
      expect(refetchConnections).toHaveBeenCalled()
    })
  })

  it("deletes a connected service from the workspace", async () => {
    deleteConnectionMutateAsync.mockImplementationOnce(async (connectionId: string) => {
      connectionsData = connectionsData.filter((service) => service.id !== connectionId)
    })

    render(<ConnectionsPage />)

    fireEvent.click(screen.getByRole("button", { name: "Delete service" }))

    await waitFor(() => {
      expect(deleteConnectionMutateAsync).toHaveBeenCalledWith("service-1")
    })
  })
})
