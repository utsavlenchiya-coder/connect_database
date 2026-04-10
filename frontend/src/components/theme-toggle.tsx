"use client"

import { Moon, Sun } from "lucide-react"

import { Button } from "@/components/ui/button"
import { useThemeContext } from "@/contexts/ThemeContext"

export function ThemeToggle() {
  const { theme, toggleTheme, initialized } = useThemeContext()

  return (
    <Button
      type="button"
      variant="outline"
      size="icon"
      onClick={toggleTheme}
      disabled={!initialized}
      className="rounded-full border-white/40 bg-white/70 backdrop-blur dark:border-slate-700 dark:bg-slate-900/70"
      aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
    >
      {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
    </Button>
  )
}
