import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { RuntimeConfigCard } from "./RuntimeConfigCard"

const useRuntimeConfig = vi.fn()
const useUpdateRuntimeConfig = vi.fn()

vi.mock("@/hooks/useRuntimeConfig", () => ({
  useRuntimeConfig: () => useRuntimeConfig(),
  useUpdateRuntimeConfig: () => useUpdateRuntimeConfig(),
}))

describe("RuntimeConfigCard", () => {
  it("starts as a compact settings summary and expands on demand", () => {
    useRuntimeConfig.mockReturnValue({
      isPending: false,
      isError: false,
      data: {
        app_env: "development",
        nova_act_available: true,
        nova_act_api_key_set: false,
        github_org: null,
        agent_execution_mode: "nova_act",
        nova_act_headless: true,
        sessions_dir: "./sessions",
        live_agent_ready: false,
        all_tools_live_ready: false,
        issues: [
          "NOVA_ACT_API_KEY is not configured for the backend.",
          "GitHub live automation needs GITHUB_ORG to be set.",
        ],
        tools: [
          {
            tool: "gsuite",
            label: "Google Workspace",
            live_enabled: false,
            mode: "not_ready",
            detail: "Set NOVA_ACT_API_KEY to enable live browser automation.",
          },
          {
            tool: "slack",
            label: "Slack",
            live_enabled: false,
            mode: "not_ready",
            detail: "Set NOVA_ACT_API_KEY to enable live browser automation.",
          },
          {
            tool: "github",
            label: "GitHub",
            live_enabled: false,
            mode: "not_ready",
            detail: "Set NOVA_ACT_API_KEY to enable live browser automation.",
          },
        ],
      },
    })
    useUpdateRuntimeConfig.mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
      isSuccess: false,
      isError: false,
      error: null,
    })

    render(<RuntimeConfigCard />)

    expect(screen.getByText("Runtime settings")).toBeTruthy()
    expect(screen.queryByText(/Mock only/i)).toBeNull()
    expect(screen.queryByText("Tool-by-tool readiness")).toBeNull()

    fireEvent.click(screen.getByRole("button", { name: /Runtime settings/i }))

    expect(screen.getByText("Tool-by-tool readiness")).toBeTruthy()
    expect(screen.queryByLabelText("Execution mode")).toBeNull()
  })
})
