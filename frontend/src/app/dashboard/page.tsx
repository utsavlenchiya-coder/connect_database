"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"

import { DatabaseDashboard } from "@/components/database-dashboard"
import { useAuthContext } from "@/contexts/AuthContext"

/**
 * Dashboard Page Component
 * 
 * The main dashboard page that displays the database management interface
 * with integrated AI-powered natural language query generation.
 * This page is accessed after a successful database connection.
 * 
 * Features:
 * - Full-screen dashboard layout
 * - Database table management
 * - Real-time data visualization
 * - AI-powered query generation
 * - Natural language to SQL conversion
 * - Modern responsive design
 * - Production-ready performance
 */
export default function Page() {
  const router = useRouter()
  const { initialized, isAuthenticated } = useAuthContext()

  useEffect(() => {
    if (initialized && !isAuthenticated) {
      router.push("/login")
    }
  }, [initialized, isAuthenticated, router])

  if (!initialized || !isAuthenticated) {
    return null
  }

  return (
    <div className="min-h-screen">
      {/* Main Database Dashboard with integrated NLP */}
      <DatabaseDashboard />
    </div>
  )
}
