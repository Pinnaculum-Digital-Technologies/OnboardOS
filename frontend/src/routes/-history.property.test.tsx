import { cleanup, render } from "@testing-library/react"
import fc from "fast-check"
import { describe, it, expect, vi, afterEach } from "vitest"
import { Route } from "./history"
import { OnboardingRun, RunStatus } from "@/api/types"
import { CompletionPanel } from "@/components/dashboard/CompletionPanel"

// Ensure cleanup
afterEach(() => cleanup())

const mockRuns: OnboardingRun[] = []
let searchStatus = "all"

vi.mock("@/hooks/useOnboardingRun", () => ({
  runsListQueryOptions: {},
  useRuns: () => ({ data: mockRuns }),
  useArchiveRun: () => ({ archiveRun: vi.fn(), isPending: false }),
  useRestartRun: () => ({ restartRun: vi.fn(), isPending: false }),
}))

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: any) => config.component,
  Link: ({ children }: any) => <a>{children}</a>
}))

// Mock hook return
Route.useSearch = () => ({ status: searchStatus } as any)
Route.useNavigate = () => vi.fn()
const HistoryPage = Route as any

describe("History Property Tests", () => {
  it("renders terminal handoff state and non-terminal pending completion messaging", () => {
    fc.assert(
      fc.property(
        fc.constantFrom("complete", "failed", "complete_with_errors", "running", "pending", "blocked"),
        fc.boolean(),
        (status, hasPhone) => {
          const isTerminal = ["complete", "failed", "complete_with_errors"].includes(status)
          
          mockRuns.length = 0
          searchStatus = "all"
          mockRuns.push({
            id: `run-${status}`,
            status: status as RunStatus,
            employee: {
              full_name: "Test User", email: "e@e", role: "sales", department: "S",
              start_date: "now", manager_name: "Boss", phone_number: hasPhone ? "+1" : null,
              tools_requested: [],
              connected_service_ids: [],
            },
            restart_of_run_id: null,
            connected_services: [],
            agents: [],
            blockers: [],
            audit_log: [],
            created_at: "2026-03-09T12:00:00Z",
            archived_at: null,
            completed_at: isTerminal ? "2026-03-09T12:10:00Z" : null,
            duration_seconds: isTerminal ? 600 : null,
            completion_summary: isTerminal ? { 
                terminal_status: status as any, finished_at: "2026", total_tools: 1, successful_tools: 1, failed_tools: 0, duration_seconds: 600
            } : null,
            welcome_handoff: isTerminal ? {
                status: status === "complete" ? "mocked" : "skipped",
                reason: status === "complete" ? null : "run_not_fully_complete",
                message_preview: "test", created_at: "2026"
            } : null
          })

          const historyRender = render(<HistoryPage />)
          const panelRender = render(
            <CompletionPanel
              status={status as RunStatus}
              summary={
                isTerminal
                  ? {
                      terminal_status: status as RunStatus,
                      finished_at: "2026-03-09T12:10:00Z",
                      total_tools: 1,
                      successful_tools: status === "failed" ? 0 : 1,
                      failed_tools: status === "failed" ? 1 : 0,
                      duration_seconds: 600,
                    }
                  : null
              }
              handoff={
                isTerminal
                  ? {
                      status: status === "complete" ? "mocked" : "skipped",
                      reason: status === "complete" ? null : "run_not_fully_complete",
                      message_preview: "test",
                      created_at: "2026-03-09T12:10:00Z",
                    }
                  : null
              }
            />
          )
          
          if (isTerminal) {
              const handoffText = status === "complete" ? "mocked" : "skipped"
              expect(historyRender.container.textContent).toContain(handoffText)
              expect(panelRender.container.textContent).toContain(handoffText)
          } else {
              expect(historyRender.container.textContent).not.toContain("mocked")
              expect(historyRender.container.textContent).not.toContain("skipped")
              expect(panelRender.container.textContent).toContain(
                "Completion and welcome handoff details will appear here once all tools finish provisioning.",
              )
          }
          
          cleanup()
        }
      ),
      { numRuns: 50 }
    )
  }, 15000)
})
