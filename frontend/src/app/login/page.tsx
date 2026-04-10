"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { AuthGateCard } from "@/components/auth-gate-card"
import { DatabaseConnectionCard } from "@/components/database-connection-card"
import { ThemeToggle } from "@/components/theme-toggle"
import { useAuthContext } from "@/contexts/AuthContext"
import { useDatabaseConnectionContext } from "@/contexts/DatabaseConnectionContext"

/**
 * Login Page Component
 *
 * The primary landing page that displays the database connection interface.
 */
export default function Page() {
  const router = useRouter()
  const [showSuccess, setShowSuccess] = useState(false)
  const { initialized, isAuthenticated, logout } = useAuthContext()
  const { connectionState, currentConnectionData } = useDatabaseConnectionContext()

  const handleConnectionSuccess = () => {
    setShowSuccess(true)
    setTimeout(() => {
      router.push("/model-config")
    }, 500)
  }

  useEffect(() => {
    if (connectionState.status === "success" && currentConnectionData) {
      // Connection successful, redirect handled by onConnectionSuccess
    }
  }, [connectionState.status, currentConnectionData])

  if (!initialized) {
    return null
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[radial-gradient(circle_at_top,_rgba(59,130,246,0.28),_transparent_35%),linear-gradient(135deg,#eff6ff_0%,#ffffff_45%,#dbeafe_100%)] p-4 dark:bg-[radial-gradient(circle_at_top,_rgba(34,211,238,0.15),_transparent_30%),radial-gradient(circle_at_bottom_right,_rgba(59,130,246,0.12),_transparent_28%),linear-gradient(135deg,#020617_0%,#0b1120_45%,#111827_100%)]">
      <div className="absolute right-6 top-6 z-20">
        <ThemeToggle />
      </div>
      <div className="relative z-10 w-full max-w-md">
        {!isAuthenticated ? (
          <AuthGateCard />
        ) : showSuccess ? (
          <div className="text-center space-y-4 animate-fade-in">
            <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto" style={{ backgroundColor: '#2E7AF5' }}>
              <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-slate-900">Connection Successful!</h2>
            <p className="text-slate-700">Redirecting to model configuration...</p>
            <div className="w-full rounded-full h-2" style={{ backgroundColor: 'rgba(46, 122, 245, 0.2)' }}>
              <div className="h-2 rounded-full animate-pulse" style={{ width: '100%', backgroundColor: '#2E7AF5' }}></div>
            </div>
          </div>
        ) : (
          <DatabaseConnectionCard
            onConnectionSuccess={handleConnectionSuccess}
            onBackToLogin={logout}
          />
        )}
      </div>
    </main>
  )
}
