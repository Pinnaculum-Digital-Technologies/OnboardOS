import type { ReactNode } from "react"

import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { vi } from "vitest"

import type { AgentStatus } from "@/api/types"

import { AgentCard } from "./AgentCard"

vi.mock("@tanstack/react-router", () => ({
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
    const href = `/dashboard/${params?.runId ?? "run-1"}${query.size ? `?${query.toString()}` : ""}`
    return <a href={href}>{children}</a>
  },
}))

function makeAgent(overrides: Partial<AgentStatus> = {}): AgentStatus {
  return {
    id: "agent-1",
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
    ...overrides,
  }
}

describe("AgentCard", () => {
  it("marks running work as actively in progress", () => {
    const { container } = render(
      <AgentCard
        runId="run-1"
        agent={makeAgent({
          status: "running",
          progress: 45,
          current_step: "Prepare invitation",
          completed_steps: ["Starting", "Open workspace admin"],
        })}
      />,
    )

    expect(screen.getAllByText("Active now").length).toBeGreaterThan(0)
    expect(screen.getByText("Current stage")).toBeTruthy()
    expect(screen.getByText("Updated")).toBeTruthy()
    expect(screen.getByRole("link", { name: /view details/i }).getAttribute("href")).toBe("/dashboard/run-1?agent=slack")
    expect(container.querySelector('[data-agent-active="true"]')).toBeTruthy()
    expect(container.querySelector('[data-agent-visual-state="running"]')).toBeTruthy()
  }, 15000)

  it("prefers the semantic current step over the task rail label", () => {
    render(
      <AgentCard
        runId="run-1"
        agent={makeAgent({
          status: "running",
          progress: 45,
          current_step: "Click action: Invite member button",
          completed_steps: ["Starting", "Open workspace admin"],
        })}
      />,
    )

    expect(screen.getAllByText("Click action: Invite member button").length).toBeGreaterThan(0)
  })

  it("does not use the running marker when work is blocked", () => {
    const { container } = render(
      <AgentCard
        runId="run-1"
        agent={makeAgent({
          status: "blocked",
          progress: 60,
          current_step: "Supervisor approval required",
          completed_steps: ["Starting", "Open workspace admin", "Prepare invitation"],
        })}
      />,
    )

    expect(screen.queryByText("Active now")).toBeNull()
    expect(screen.getByText("Nova needs review")).toBeTruthy()
    expect(container.querySelector('[data-agent-active="true"]')).toBeNull()
    expect(container.querySelector('[data-agent-visual-state="blocked"]')).toBeTruthy()
  })

  it("uses clearer language when Nova cannot continue", () => {
    render(
      <AgentCard
        runId="run-1"
        agent={makeAgent({
          status: "failed",
          progress: 60,
          current_step: "Verify invite in members table",
          completed_steps: ["Starting", "Prepare invitation"],
          error: "Nova Act page capture timed out while waiting for fonts to load",
        })}
      />,
    )

    expect(screen.getByText("Nova could not continue")).toBeTruthy()
    expect(screen.getAllByText("Verify invite in members table").length).toBeGreaterThan(0)
    expect(screen.getByText("Nova Act page capture timed out while waiting for fonts to load")).toBeTruthy()
  })

  it("stops the active treatment after completion", () => {
    const { container } = render(
      <AgentCard
        runId="run-1"
        agent={makeAgent({
          status: "complete",
          progress: 100,
          current_step: "Provisioned",
          completed_steps: ["Starting", "Open workspace admin", "Prepare invitation", "Assign channels", "Confirm invite"],
          duration_seconds: 18.4,
        })}
      />,
    )

    expect(screen.queryByText("Active now")).toBeNull()
    expect(container.querySelector('[data-agent-active="true"]')).toBeNull()
    expect(container.querySelector('[data-agent-visual-state="complete"]')).toBeTruthy()
  })
})
