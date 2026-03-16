import type { ReactNode } from "react"

import { cleanup, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import type { OnboardingRun } from "@/api/types"
import { Route } from "./dashboard.$runId"

let mockRun: OnboardingRun | null = null
const { mockArchiveAsync, mockRestartAsync } = vi.hoisted(() => ({
  mockArchiveAsync: vi.fn(),
  mockRestartAsync: vi.fn(),
}))
const mockNavigate = vi.fn()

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
    const href = `/dashboard/${params?.runId ?? "run-focus"}${query.size ? `?${query.toString()}` : ""}`
    return <a href={href}>{children}</a>
  },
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
  mockArchiveAsync.mockReset()
  mockRestartAsync.mockReset()
  mockNavigate.mockReset()
})

Route.useParams = () => ({ runId: "run-focus" }) as never
Route.useSearch = () => ({ agent: "gsuite" }) as never
Route.useNavigate = () => mockNavigate as never

const DashboardPage = Route as unknown as () => JSX.Element

function makeRun(): OnboardingRun {
  return {
    id: "run-focus",
    status: "running",
    employee: {
      full_name: "Ada Lovelace",
      email: "ada@example.com",
      role: "software_engineer",
      department: "Engineering",
      start_date: "2026-03-17",
      manager_name: "Grace Hopper",
      phone_number: "+15550100",
      tools_requested: ["gsuite", "slack"],
      connected_service_ids: [],
    },
    restart_of_run_id: null,
    connected_services: [],
    agents: [
      {
        id: "gsuite-1",
        tool: "gsuite",
        name: "Google Workspace",
        icon: "🔵",
        status: "running",
        progress: 35,
        current_step: "Enter employee name",
        completed_steps: ["Starting", "Bootstrapping browser", "Open Add User flow"],
        error: null,
        duration_seconds: null,
        updated_at: "2026-03-10T12:00:00Z",
      },
      {
        id: "slack-1",
        tool: "slack",
        name: "Slack",
        icon: "🟣",
        status: "queued",
        progress: 0,
        current_step: "Starting",
        completed_steps: [],
        error: null,
        duration_seconds: null,
        updated_at: "2026-03-10T12:00:00Z",
      },
    ],
    blockers: [],
    audit_log: [
      {
        id: "audit-1",
        timestamp: "2026-03-10T12:00:00Z",
        icon: "🟠",
        message: "Bootstrapping browser for Google Workspace",
        level: "info",
        agent: "gsuite",
      },
      {
        id: "audit-2",
        timestamp: "2026-03-10T12:00:10Z",
        icon: "•",
        message: "Entered the Add User flow",
        level: "info",
        agent: "gsuite",
      },
    ],
    created_at: "2026-03-10T11:58:00Z",
    archived_at: null,
    completed_at: null,
    duration_seconds: null,
    completion_summary: null,
    welcome_handoff: null,
  }
}

describe("Dashboard agent focus", () => {
  it("shows a focused detail panel for the requested agent", () => {
    mockRun = makeRun()

    render(<DashboardPage />)

    const detailPanel = screen.getByText("Agent details").closest("div[class*='app-panel']")
    expect(detailPanel).toBeTruthy()
    expect(screen.getAllByText("Google Workspace").length).toBeGreaterThan(0)
    expect(screen.getAllByText("Current stage").length).toBeGreaterThan(0)
    expect(screen.getAllByText("Enter employee name").length).toBeGreaterThan(0)
    const detailLinks = screen.getAllByRole("link", { name: /view details/i })
    expect(detailLinks.some((link) => link.getAttribute("href") === "/dashboard/run-focus?agent=gsuite")).toBe(true)
  }, 30000)
})
