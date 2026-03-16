import { render, screen } from "@testing-library/react"
import { CompletionPanel } from "./CompletionPanel"
import { CompletionSummary, WelcomeHandoff } from "@/api/types"
import { describe, it, expect } from "vitest"

describe("CompletionPanel", () => {
  it("renders pending state when non-terminal", () => {
    render(<CompletionPanel status="running" summary={null} handoff={null} />)
    expect(screen.getByText(/Completion and welcome handoff details will appear here/)).toBeTruthy()
  })

  it("renders success summary and mocked welcome handoff", () => {
    const summary: CompletionSummary = {
      terminal_status: "complete",
      finished_at: "2026-03-09T12:00:00Z",
      total_tools: 3,
      successful_tools: 3,
      failed_tools: 0,
      duration_seconds: 120,
    }
    const handoff: WelcomeHandoff = {
      status: "mocked",
      reason: null,
      message_preview: "Hi Alice, welcome!",
      created_at: "2026-03-09T12:00:00Z"
    }

    render(<CompletionPanel status="complete" summary={summary} handoff={handoff} />)
    expect(screen.getByText("All tools succeeded")).toBeTruthy()
    expect(screen.getByText("mocked")).toBeTruthy()
    expect(screen.getByText(/"Hi Alice, welcome!"/)).toBeTruthy()
  })

  it("renders partial completion and skipped handoff reason", () => {
    const summary: CompletionSummary = {
      terminal_status: "complete_with_errors",
      finished_at: "2026-03-09T12:00:00Z",
      total_tools: 3,
      successful_tools: 2,
      failed_tools: 1,
      duration_seconds: 120,
    }
    const handoff: WelcomeHandoff = {
      status: "skipped",
      reason: "run_not_fully_complete",
      message_preview: "Hi Alice...",
      created_at: "2026-03-09T12:00:00Z"
    }

    render(<CompletionPanel status="complete_with_errors" summary={summary} handoff={handoff} />)
    expect(screen.getByText("Partially completed")).toBeTruthy()
    expect(screen.getByText("skipped")).toBeTruthy()
    expect(screen.getByText(/Reason: run not fully complete/)).toBeTruthy()
  })
})
