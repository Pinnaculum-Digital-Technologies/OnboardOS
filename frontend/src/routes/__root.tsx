import { Link, Outlet, createRootRouteWithContext } from "@tanstack/react-router"
import type { QueryClient } from "@tanstack/react-query"

import { buttonVariants } from "@/components/ui/button"
import { ThemeToggle } from "@/components/ui/theme-toggle"
import { Toaster } from "@/components/ui/sonner"
import { useThemePreference } from "@/hooks/useThemePreference"
import { cn } from "@/lib/utils"

export interface RouterContext {
  queryClient: QueryClient
}

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
})

function RootLayout() {
  const { theme, toggleTheme } = useThemePreference()

  return (
    <div className="min-h-screen bg-[hsl(var(--background))]">
      <header
        className="sticky top-0 z-20 border-b"
        style={{ borderColor: "hsl(var(--border-soft))", background: "hsl(var(--card) / 0.96)" }}
      >
        <div className="flex w-full items-center gap-4 px-4 py-3 sm:px-6 xl:px-10 2xl:px-14">
          <Link className="flex items-center gap-3 text-[hsl(var(--foreground))]" to="/">
            <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] text-xs font-semibold uppercase tracking-[0.2em] text-[hsl(var(--primary))]">
              HR
            </span>
            <div>
              <p className="app-eyebrow">People Ops Console</p>
              <p className="text-base font-semibold">OnboardOS</p>
            </div>
          </Link>
          <nav className="ml-2 hidden items-center gap-1 rounded-lg border border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] p-1 text-sm md:flex">
            <NavLink label="Onboard Employee" to="/onboard" />
            <NavLink label="Connected Services" to="/connections" />
            <NavLink label="Dashboard" to="/dashboard" />
            <NavLink label="History" to="/history" />
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <ThemeToggle onToggle={toggleTheme} theme={theme} />
            <Link className={cn(buttonVariants({ size: "sm" }))} to="/onboard">
              Start onboarding
            </Link>
          </div>
        </div>
      </header>
      <main className="w-full px-4 py-8 sm:px-6 lg:py-10 xl:px-10 2xl:px-14">
        <Outlet />
      </main>
      <Toaster />
    </div>
  )
}

interface NavLinkProps {
  label: string
  to: "/onboard" | "/connections" | "/dashboard" | "/history"
}

function NavLink({ label, to }: NavLinkProps) {
  return (
    <Link
      activeProps={{
        className:
          "bg-[hsl(var(--card))] text-[hsl(var(--foreground))]",
      }}
      className="rounded-md px-4 py-2 text-[hsl(var(--muted-foreground))] transition hover:bg-[hsl(var(--card))] hover:text-[hsl(var(--foreground))]"
      to={to}
    >
      {label}
    </Link>
  )
}
