"use client"

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react"

import type { ThemeMode } from "@/types"

interface ThemeContextType {
  theme: ThemeMode
  setTheme: (theme: ThemeMode) => void
  toggleTheme: () => void
  initialized: boolean
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined)
const STORAGE_KEY = "queryverse-theme"

function applyThemeToDocument(theme: ThemeMode) {
  if (typeof document === "undefined") return
  document.documentElement.classList.toggle("dark", theme === "dark")
  document.documentElement.dataset.theme = theme
  document.documentElement.style.colorScheme = theme
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>("light")
  const [initialized, setInitialized] = useState(false)

  useEffect(() => {
    try {
      const storedTheme = localStorage.getItem(STORAGE_KEY) as ThemeMode | null
      const preferredTheme =
        storedTheme === "dark" || storedTheme === "light"
          ? storedTheme
          : window.matchMedia("(prefers-color-scheme: dark)").matches
            ? "dark"
            : "light"

      setThemeState(preferredTheme)
      applyThemeToDocument(preferredTheme)
    } catch {
      applyThemeToDocument("light")
    } finally {
      setInitialized(true)
    }
  }, [])

  const setTheme = useCallback((nextTheme: ThemeMode) => {
    setThemeState(nextTheme)
    applyThemeToDocument(nextTheme)
    localStorage.setItem(STORAGE_KEY, nextTheme)
  }, [])

  const toggleTheme = useCallback(() => {
    setTheme(theme === "light" ? "dark" : "light")
  }, [theme, setTheme])

  const value = useMemo(
    () => ({
      theme,
      setTheme,
      toggleTheme,
      initialized,
    }),
    [theme, initialized]
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export function useThemeContext() {
  const context = useContext(ThemeContext)
  if (!context) {
    throw new Error("useThemeContext must be used within a ThemeProvider")
  }
  return context
}
