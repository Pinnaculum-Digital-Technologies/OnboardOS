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
  Link: ({ children }: { children: ReactNode }) => <a>{children}</a>,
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

Route.useParams = () => ({ runId: "run-priority" }) as never
Route.useSearch = () => ({}) as never
Route.useNavigate = () => mockNavigate as never

const DashboardPage = Route as unknown as () => JSX.Element

function makeBlockedRun(): OnboardingRun {
  return {
    id: "run-priority",
    status: "blocked",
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
        id: "slack-1",
        tool: "slack",
        name: "Slack",
        icon: "🟣",
        status: "blocked",
        progress: 62,
        current_step: "Supervisor approval required",
        completed_steps: ["Workspace loaded", "Invite prepared"],
        error: null,
        duration_seconds: null,
        updated_at: "2026-03-10T12:00:00Z",
      },
      {
        id: "gsuite-1",
        tool: "gsuite",
        name: "Google Workspace",
        icon: "🔵",
        status: "complete",
        progress: 100,
        current_step: null,
        completed_steps: ["Open admin console", "Create user"],
        error: null,
        duration_seconds: 42,
        updated_at: "2026-03-10T12:00:00Z",
      },
    ],
    blockers: [
      {
        id: "blocker-1",
        agent_name: "Slack",
        blocker_type: "approval",
        description: "Review the Slack invite before sending it.",
        screenshot_url: null,
        step: 3,
        step_label: "Supervisor approval required",
        resolved: false,
        resolution: null,
        created_at: "2026-03-10T12:00:00Z",
      },
    ],
    audit_log: [],
    created_at: "2026-03-10T11:58:00Z",
    archived_at: null,
    completed_at: null,
    duration_seconds: null,
    completion_summary: null,
    welcome_handoff: null,
  }
}

function makeRunningRun(): OnboardingRun {
  return {
    ...makeBlockedRun(),
    status: "running",
    agents: [
      {
        id: "slack-1",
        tool: "slack",
        name: "Slack",
        icon: "🟣",
        status: "running",
        progress: 62,
        current_step: "Click action: Invite member button",
        completed_steps: ["Workspace loaded", "Invite prepared"],
        error: null,
        duration_seconds: null,
        updated_at: "2026-03-10T12:00:00Z",
      },
      {
        id: "gsuite-1",
        tool: "gsuite",
        name: "Google Workspace",
        icon: "🔵",
        status: "complete",
        progress: 100,
        current_step: null,
        completed_steps: ["Open admin console", "Create user"],
        error: null,
        duration_seconds: 42,
        updated_at: "2026-03-10T12:00:00Z",
      },
    ],
    blockers: [],
  }
}

describe("Dashboard priority", () => {
  it("promotes the current action and removes narrative framing", () => {
    mockRun = makeBlockedRun()

    render(<DashboardPage />)

    expect(screen.getByText("Nova activity")).toBeTruthy()
    expect(screen.getAllByText("Nova needs review").length).toBeGreaterThan(0)
    expect(screen.getByText("Needs review")).toBeTruthy()
    expect(screen.getByText("Current service")).toBeTruthy()
    expect(screen.getAllByText("Slack").length).toBeGreaterThan(0)
    expect(screen.getAllByText("Supervisor approval required").length).toBeGreaterThan(0)
    expect(screen.queryByText("Current story")).toBeNull()
  })

  it("renders the semantic focus message without lowercasing it", () => {
    mockRun = makeRunningRun()

    render(<DashboardPage />)

    expect(screen.getByText("The workspace is focused on Click action: Invite member button.")).toBeTruthy()
  })
})
