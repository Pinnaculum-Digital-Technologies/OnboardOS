import type { ReactNode } from "react"

import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { Route } from "./index"

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (config: { component: unknown }) => config.component,
  Link: ({ children }: { children: ReactNode }) => <a>{children}</a>,
}))

const HomePage = Route as unknown as () => JSX.Element

describe("HomePage", () => {
  it("uses a compact enterprise-style landing summary", () => {
    render(<HomePage />)

    expect(screen.getByText(/HR onboarding operations/i)).toBeTruthy()
    expect(screen.getByText(/Launch and monitor onboarding runs/i)).toBeTruthy()
    expect(screen.queryByText(/How the demo works/i)).toBeNull()
  })
})
