import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { Route } from "./onboard"

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
  useNavigate: () => vi.fn(),
}))

vi.mock("@/components/onboarding/IntakeForm", () => ({
  IntakeForm: () => <div>IntakeForm</div>,
}))

vi.mock("@/components/runtime/RuntimeConfigCard", () => ({
  RuntimeConfigCard: () => <div>RuntimeConfigCard</div>,
}))

const OnboardPage = Route as unknown as () => JSX.Element

describe("OnboardPage", () => {
  it("uses a compact operational header instead of a demo explainer", () => {
    render(<OnboardPage />)

    expect(screen.getByText(/New onboarding run/i)).toBeTruthy()
    expect(screen.getByText(/Prepare the employee record and confirm system readiness/i)).toBeTruthy()
    expect(screen.queryByText(/Demo sequence/i)).toBeNull()
  })
})
