import type { ReactNode } from "react"

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { OnboardingRun, RunStatus } from "@/api/types"
import { Route } from "./history"


const mockRuns: OnboardingRun[] = []
let searchStatus: "all" | "complete" | "complete_with_errors" | "failed" | "blocked" = "all"
const mockNavigate = vi.fn()
const { mockArchiveAsync, mockRestartAsync } = vi.hoisted(() => ({
  mockArchiveAsync: vi.fn(),
  mockRestartAsync: vi.fn(),
}))
const confirmSpy = vi.spyOn(window, "confirm")

vi.mock("@/hooks/useOnboardingRun", () => ({
  runsListQueryOptions: {},
  useRuns: () => ({ data: mockRuns }),
  useArchiveRun: () => ({ archiveRun: mockArchiveAsync, isPending: false }),
  useRestartRun: () => ({ restartRun: mockRestartAsync, isPending: false }),
}))

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
  Link: ({ children }: { children: ReactNode }) => <a>{children}</a>,
}))

afterEach(() => {
  cleanup()
  mockRuns.length = 0
  searchStatus = "all"
  mockNavigate.mockReset()
  mockArchiveAsync.mockReset()
  mockRestartAsync.mockReset()
  confirmSpy.mockReset()
})

beforeEach(() => {
  confirmSpy.mockReturnValue(true)
})

Route.useSearch = () => ({ status: searchStatus }) as never
Route.useNavigate = () => mockNavigate as never

const HistoryPage = Route as unknown as () => JSX.Element

function makeRun(
  id: string,
  fullName: string,
  status: RunStatus,
  handoffStatus: NonNullable<OnboardingRun["welcome_handoff"]>["status"] | null,
): OnboardingRun {
  const isTerminal = ["complete", "complete_with_errors", "failed"].includes(status)

  return {
    id,
    status,
    employee: {
      full_name: fullName,
      email: `${id}@example.com`,
      role: "sales",
      department: "Sales",
      start_date: "2026-03-20",
      manager_name: "Manager Example",
      phone_number: "+15550101",
      tools_requested: [],
      connected_service_ids: [],
    },
    restart_of_run_id: null,
    connected_services: [],
    agents: [
      {
        id: `${id}-slack`,
        tool: "slack",
        name: "Slack",
        icon: "🟣",
        status: status === "complete" ? "complete" : status === "failed" ? "failed" : "running",
        progress: status === "complete" ? 100 : 80,
        current_step: status === "complete" ? "Confirm invite" : "Prepare invitation",
        completed_steps: [],
        error: status === "failed" ? "Invite failed" : null,
        duration_seconds: isTerminal ? 42 : null,
        updated_at: "2026-03-09T12:05:00Z",
      },
    ],
    blockers: [],
    audit_log: [],
    created_at: "2026-03-09T12:00:00Z",
    archived_at: null,
    completed_at: isTerminal ? "2026-03-09T12:10:00Z" : null,
    duration_seconds: isTerminal ? 600 : null,
    completion_summary: isTerminal
      ? {
          terminal_status: status,
          finished_at: "2026-03-09T12:10:00Z",
          total_tools: 1,
          successful_tools: status === "failed" ? 0 : 1,
          failed_tools: status === "failed" ? 1 : 0,
          duration_seconds: 600,
        }
      : null,
    welcome_handoff: handoffStatus
      ? {
          status: handoffStatus,
          reason: handoffStatus === "skipped" ? "run_not_fully_complete" : null,
          message_preview: "Hi teammate, welcome aboard.",
          created_at: "2026-03-09T12:11:00Z",
        }
      : null,
  }
}

describe("HistoryPage", () => {
  it("shows the complete_with_errors filter and only renders matching runs when selected", () => {
    mockRuns.push(
      makeRun("run-complete", "Complete User", "complete", "mocked"),
      makeRun("run-partial", "Partial User", "complete_with_errors", "skipped"),
    )
    searchStatus = "complete_with_errors"

    render(<HistoryPage />)

    expect(screen.getByText("Run history")).toBeTruthy()
    expect(screen.getByRole("button", { name: /complete with errors/i })).toBeTruthy()
    expect(screen.getByText("Partial User")).toBeTruthy()
    expect(screen.queryByText("Complete User")).toBeNull()
  }, 15000)

  it("renders the welcome handoff status alongside the run summary metrics", () => {
    mockRuns.push(makeRun("run-handoff", "Handoff User", "complete", "mocked"))

    render(<HistoryPage />)

    expect(screen.getByText("Handoff")).toBeTruthy()
    expect(screen.getByText("mocked")).toBeTruthy()
    expect(screen.getByText("Handoff User")).toBeTruthy()
    expect(screen.queryByText("Runs and follow-up")).toBeNull()
  }, 30000)

  it("navigates to the restarted run dashboard after restart succeeds", async () => {
    mockRuns.push(makeRun("run-restart", "Restart User", "failed", "skipped"))
    mockRestartAsync.mockResolvedValue({ id: "run-new" })

    render(<HistoryPage />)
    fireEvent.click(screen.getByRole("button", { name: /restart run/i }))

    await waitFor(() => {
      expect(mockRestartAsync).toHaveBeenCalledWith("run-restart")
      expect(mockNavigate).toHaveBeenCalledWith({
        params: { runId: "run-new" },
        to: "/dashboard/$runId",
      })
    })
  })
})
