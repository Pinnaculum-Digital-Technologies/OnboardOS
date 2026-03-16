import type { ReactNode } from "react"

import axios from "axios"
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"

import { Route } from "./dashboard.$runId"

const mockNavigate = vi.fn()

vi.mock("@tanstack/react-query", () => ({
  useQuery: () => ({
    isPending: false,
    isError: true,
    data: null,
    error: axios.AxiosError.from(new Error("Not found"), undefined, undefined, undefined, {
      status: 404,
      statusText: "Not Found",
      headers: {},
      config: {} as never,
      data: {},
    }),
  }),
}))

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
  Link: ({ children }: { children: ReactNode }) => <a>{children}</a>,
}))

vi.mock("@/hooks/useOnboardingRun", () => ({
  runQueryOptions: () => ({}),
  useArchiveRun: () => ({ archiveRun: vi.fn(), isPending: false }),
  useRestartRun: () => ({ restartRun: vi.fn(), isPending: false }),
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
  mockNavigate.mockReset()
})

Route.useParams = () => ({ runId: "missing-run" }) as never
Route.useSearch = () => ({}) as never
Route.useNavigate = () => mockNavigate as never

const DashboardPage = Route as unknown as () => JSX.Element

describe("Dashboard missing run", () => {
  it("renders a recoverable missing-run state instead of crashing", () => {
    render(<DashboardPage />)

    expect(screen.getByText("Run not found")).toBeTruthy()
    expect(screen.getByText(/may have expired after a backend restart/i)).toBeTruthy()

    fireEvent.click(screen.getByRole("button", { name: /go to onboarding/i }))
    expect(mockNavigate).toHaveBeenCalledWith({ to: "/onboard" })
  })
})
