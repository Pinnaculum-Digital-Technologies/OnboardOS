import { useEffect, useState } from "react"

export type AppTheme = "light" | "midnight"

const STORAGE_KEY = "onboardos-theme"

function readStoredTheme(): AppTheme {
  if (typeof window === "undefined") {
    return "light"
  }

  const value = window.localStorage.getItem(STORAGE_KEY)
  return value === "midnight" || value === "light" ? value : "light"
}

export function useThemePreference() {
  const [theme, setTheme] = useState<AppTheme>(readStoredTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    window.localStorage.setItem(STORAGE_KEY, theme)
  }, [theme])

  return {
    theme,
    setTheme,
    toggleTheme: () => setTheme((current) => (current === "light" ? "midnight" : "light")),
  }
}
