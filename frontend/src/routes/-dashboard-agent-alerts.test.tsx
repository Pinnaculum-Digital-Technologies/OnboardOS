import type { ReactNode } from "react"

import { cleanup, fireEvent, render, waitFor } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { OnboardingRun } from "@/api/types"
import { Route } from "./dashboard.$runId"

let mockRun: OnboardingRun | null = null
const { toastMock } = vi.hoisted(() => ({
  toastMock: Object.assign(vi.fn(), { error: vi.fn() }),
}))
const { mockArchiveAsync, mockRestartAsync } = vi.hoisted(() => ({
  mockArchiveAsync: vi.fn(),
  mockRestartAsync: vi.fn(),
}))
const mockNavigate = vi.fn()
const confirmSpy = vi.spyOn(window, "confirm")

vi.mock("@tanstack/react-query", () => ({
  useQuery: () => ({
    isPending: false,
    isError: false,
    data: mockRun,
  }),
}))

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
  Link: ({
    children,
    params,
    search,
  }: {
    children: ReactNode
    params?: { runId?: string }
    search?: { agent?: string }
  }) => {
    const query = new URLSearchParams()
    if (search?.agent) {
      query.set("agent", search.agent)
    }
    const href = `/dashboard/${params?.runId ?? "run-alerts"}${query.size ? `?${query.toString()}` : ""}`
    return <a href={href}>{children}</a>
  },
}))

vi.mock("sonner", () => ({
  toast: toastMock,
}))

vi.mock("@/hooks/useOnboardingRun", () => ({
  runQueryOptions: () => ({}),
  useArchiveRun: () => ({ archiveRun: mockArchiveAsync, isPending: false }),
  useRestartRun: () => ({ restartRun: mockRestartAsync, isPending: false }),
}))

vi.mock("@/hooks/useRunWebSocket", () => ({
  useRunWebSocket: () => undefined,
}))

vi.mock("@/hooks/useHITL", () => ({
  useHITL: () => ({
    proceed: vi.fn(),
    skip: vi.fn(),
    isProceedPending: false,
    isSkipPending: false,
  }),
}))

afterEach(() => {
  cleanup()
  mockRun = null
  toastMock.mockReset()
  toastMock.error.mockReset()
  mockArchiveAsync.mockReset()
  mockRestartAsync.mockReset()
  mockNavigate.mockReset()
  confirmSpy.mockReset()
})

beforeEach(() => {
  confirmSpy.mockReturnValue(true)
})

Route.useParams = () => ({ runId: "run-alerts" }) as never
Route.useSearch = () => ({}) as never
Route.useNavigate = () => mockNavigate as never

const DashboardPage = Route as unknown as () => JSX.Element

function toRequestedTools(agentTool: string): OnboardingRun["employee"]["tools_requested"] {
  return agentTool === "gsuite" || agentTool === "slack" || agentTool === "github" ? [agentTool] : []
}

function makeRun(agent: OnboardingRun["agents"][number]): OnboardingRun {
  return {
    id: "run-alerts",
    status: agent.status === "failed" ? "complete_with_errors" : "running",
    employee: {
      full_name: "Ada Lovelace",
      email: "ada@example.com",
      role: "software_engineer",
      department: "Engineering",
      start_date: "2026-03-17",
      manager_name: "Grace Hopper",
      phone_number: "+15550100",
      tools_requested: toRequestedTools(agent.tool),
      connected_service_ids: [],
    },
    restart_of_run_id: null,
    connected_services: [],
    agents: [agent],
    blockers: [],
    audit_log: [],
    created_at: "2026-03-10T11:58:00Z",
    archived_at: null,
    completed_at: null,
    duration_seconds: null,
    completion_summary: null,
    welcome_handoff: null,
  }
}

describe("Dashboard agent alerts", () => {
  it("shows a toast when a live agent stops reporting progress", async () => {
    mockRun = makeRun({
      id: "gsuite-1",
      tool: "gsuite",
      name: "Google Workspace",
      icon: "🔵",
      status: "running",
      progress: 15,
      current_step: "Bootstrapping browser",
      completed_steps: ["Starting"],
      error: null,
      duration_seconds: null,
      updated_at: "2026-03-10T12:00:00Z",
    })

    render(<DashboardPage />)

    await waitFor(() => {
      expect(toastMock).toHaveBeenCalledWith(expect.stringMatching(/taking longer than expected/i), expect.any(Object))
    })
  })

  it("shows an error toast when Nova Act bootstrap fails", async () => {
    mockRun = makeRun({
      id: "gsuite-1",
      tool: "gsuite",
      name: "Google Workspace",
      icon: "🔵",
      status: "failed",
      progress: 10,
      current_step: "Failed",
      completed_steps: ["Starting"],
      error: "Google Workspace browser bootstrap timed out",
      duration_seconds: 12,
      updated_at: "2026-03-10T12:00:00Z",
    })

    render(<DashboardPage />)

    await waitFor(() => {
      expect(toastMock.error).toHaveBeenCalledWith(
        expect.stringMatching(/could not start nova act/i),
        expect.objectContaining({
          description: expect.stringMatching(/bootstrap timed out/i),
        }),
      )
    })
  })

  it("redirects to history after archiving from the dashboard", async () => {
    mockRun = makeRun({
      id: "gsuite-1",
      tool: "gsuite",
      name: "Google Workspace",
      icon: "🔵",
      status: "failed",
      progress: 10,
      current_step: "Failed",
      completed_steps: ["Starting"],
      error: "Google Workspace browser bootstrap timed out",
      duration_seconds: 12,
      updated_at: "2026-03-10T12:00:00Z",
    })
    mockArchiveAsync.mockResolvedValue(undefined)

    const { getByRole } = render(<DashboardPage />)
    fireEvent.click(getByRole("button", { name: /archive run/i }))

    await waitFor(() => {
      expect(mockArchiveAsync).toHaveBeenCalledWith("run-alerts")
      expect(mockNavigate).toHaveBeenCalledWith({ to: "/history" })
    })
  }, 15000)
})
