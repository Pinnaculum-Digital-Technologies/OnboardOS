import type { ReactNode } from "react"

import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { Route } from "./__root"

vi.mock("@tanstack/react-router", () => ({
  createRootRouteWithContext: () => (config: { component: unknown }) => config.component,
  Link: ({ children }: { children: ReactNode }) => <a>{children}</a>,
  Outlet: () => <div>Outlet</div>,
}))

vi.mock("@/hooks/useThemePreference", () => ({
  useThemePreference: () => ({
    theme: "light",
    toggleTheme: vi.fn(),
  }),
}))

vi.mock("@/components/ui/theme-toggle", () => ({
  ThemeToggle: ({ theme }: { theme: string }) => <button>{theme}</button>,
}))

vi.mock("@/components/ui/sonner", () => ({
  Toaster: () => null,
}))

const RootLayout = Route as unknown as () => JSX.Element

describe("RootLayout", () => {
  it("uses a quieter enterprise shell without marketing filler", () => {
    render(<RootLayout />)

    expect(screen.getByText("OnboardOS")).toBeTruthy()
    expect(screen.getByText("Dashboard")).toBeTruthy()
    expect(screen.queryByText(/designed for HR teams/i)).toBeNull()
  })
})
