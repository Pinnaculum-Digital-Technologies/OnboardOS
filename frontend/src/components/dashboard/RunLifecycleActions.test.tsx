import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import type { OnboardingRun, RunStatus } from "@/api/types"
import { RunLifecycleActions } from "./RunLifecycleActions"


const mockArchiveAsync = vi.fn()
const mockRestartAsync = vi.fn()
const confirmSpy = vi.spyOn(window, "confirm")

vi.mock("@/hooks/useOnboardingRun", () => ({
  useArchiveRun: () => ({
    archiveRun: mockArchiveAsync,
    isPending: false,
  }),
  useRestartRun: () => ({
    restartRun: mockRestartAsync,
    isPending: false,
  }),
}))

afterEach(() => {
  cleanup()
  mockArchiveAsync.mockReset()
  mockRestartAsync.mockReset()
  confirmSpy.mockReset()
})

beforeEach(() => {
  confirmSpy.mockReturnValue(true)
})

function makeRun(status: RunStatus): OnboardingRun {
  const isTerminal = ["complete", "complete_with_errors", "failed"].includes(status)

  return {
    id: "run-123",
    status,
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
        status: isTerminal ? "complete" : "running",
        progress: isTerminal ? 100 : 35,
        current_step: isTerminal ? "Completed" : "Prepare invitation",
        completed_steps: [],
        error: null,
        duration_seconds: null,
        updated_at: "2026-03-10T12:00:00Z",
      },
    ],
    blockers: [],
    audit_log: [],
    created_at: "2026-03-10T11:58:00Z",
    archived_at: null,
    completed_at: isTerminal ? "2026-03-10T12:10:00Z" : null,
    duration_seconds: isTerminal ? 720 : null,
    completion_summary: null,
    welcome_handoff: null,
  }
}

describe("RunLifecycleActions", () => {
  it("shows restart and archive actions for terminal runs", () => {
    render(<RunLifecycleActions run={makeRun("failed")} />)

    expect(screen.getByRole("button", { name: /restart run/i })).toBeTruthy()
    expect(screen.getByRole("button", { name: /archive run/i })).toBeTruthy()
  })

  it("shows only archive for blocked runs", () => {
    render(<RunLifecycleActions run={makeRun("blocked")} />)

    expect(screen.queryByRole("button", { name: /restart run/i })).toBeNull()
    expect(screen.getByRole("button", { name: /archive run/i })).toBeTruthy()
  })

  it("hides lifecycle actions for active runs", () => {
    render(<RunLifecycleActions run={makeRun("running")} />)

    expect(screen.queryByRole("button", { name: /restart run/i })).toBeNull()
    expect(screen.queryByRole("button", { name: /archive run/i })).toBeNull()
  })

  it("archives the run after confirmation", async () => {
    const onArchived = vi.fn()
    mockArchiveAsync.mockResolvedValue(undefined)

    render(<RunLifecycleActions run={makeRun("failed")} onArchived={onArchived} />)
    fireEvent.click(screen.getByRole("button", { name: /archive run/i }))

    await waitFor(() => {
      expect(mockArchiveAsync).toHaveBeenCalledWith("run-123")
      expect(onArchived).toHaveBeenCalled()
    })
  })

  it("restarts the run and reports the new run id", async () => {
    const onRestarted = vi.fn()
    mockRestartAsync.mockResolvedValue({ id: "run-456" })

    render(<RunLifecycleActions run={makeRun("failed")} onRestarted={onRestarted} />)
    fireEvent.click(screen.getByRole("button", { name: /restart run/i }))

    await waitFor(() => {
      expect(mockRestartAsync).toHaveBeenCalledWith("run-123")
      expect(onRestarted).toHaveBeenCalledWith("run-456")
    })
  })
})
