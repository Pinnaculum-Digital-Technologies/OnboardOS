import { MoonStar, SunMedium } from "lucide-react"

import type { AppTheme } from "@/hooks/useThemePreference"
import { cn } from "@/lib/utils"

interface ThemeToggleProps {
  theme: AppTheme
  onToggle: () => void
}

export function ThemeToggle({ theme, onToggle }: ThemeToggleProps) {
  const isMidnight = theme === "midnight"

  return (
    <button
      className={cn(
        "inline-flex items-center gap-3 rounded-full border px-3 py-2 text-sm font-semibold transition hover:-translate-y-0.5",
        "border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] text-[hsl(var(--foreground))]",
      )}
      type="button"
      onClick={onToggle}
    >
      <span
        className={cn(
          "flex h-8 w-8 items-center justify-center rounded-full",
          isMidnight
            ? "bg-[hsl(var(--foreground))] text-[hsl(var(--background))]"
            : "bg-[hsl(var(--primary))] text-[hsl(var(--primary-foreground))]",
        )}
      >
        {isMidnight ? <MoonStar className="h-4 w-4" /> : <SunMedium className="h-4 w-4" />}
      </span>
      <span className="hidden sm:inline">{isMidnight ? "Midnight" : "Light"}</span>
    </button>
  )
}
