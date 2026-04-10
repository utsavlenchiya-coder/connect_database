"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { ModelConfigurationCard } from "@/components/model-configuration-card"
import { ThemeToggle } from "@/components/theme-toggle"
import { useAuthContext } from "@/contexts/AuthContext"
import { useModelConfigurationContext } from "@/contexts/ModelConfigurationContext"

/**
 * Model Configuration Page Component
 * 
 * The model configuration page that displays the AI model setup interface.
 * Features:
 * - Centered layout with responsive design
 * - Gradient background with animated elements
 * - Full viewport height coverage
 * - Modern glass morphism design
 * - Automatic navigation to dashboard on successful configuration
 * - Production-ready performance optimizations
 */
export default function Page() {
  const router = useRouter()
  const [showSuccess, setShowSuccess] = useState(false)
  const { initialized, isAuthenticated } = useAuthContext()
  const { isConfigured } = useModelConfigurationContext()

  // Handle successful configuration and navigate to dashboard
  const handleConfigurationSuccess = () => {
    console.log('[ModelConfigPage] handleConfigurationSuccess called')
    
    // Double-check localStorage before showing success
    const stored = localStorage.getItem('model_configuration')
    if (!stored) {
      console.error('[ModelConfigPage] ❌ localStorage is empty! Cannot proceed.')
      return
    }
    
    console.log('[ModelConfigPage] ✅ localStorage verified:', stored.substring(0, 50) + '...')
    
    // Store in sessionStorage as backup
    try {
      sessionStorage.setItem('model_configuration_backup', stored)
      console.log('[ModelConfigPage] ✅ Backup saved to sessionStorage')
    } catch (e) {
      console.warn('[ModelConfigPage] Failed to save backup:', e)
    }
    
    setShowSuccess(true)
    
    // Redirect to dashboard after showing success message
    // Increased delay to ensure storage is flushed
    setTimeout(() => {
      // Final check before redirect
      const finalCheck = localStorage.getItem('model_configuration')
      if (!finalCheck) {
        console.error('[ModelConfigPage] ❌ localStorage was cleared! Aborting redirect.')
        setShowSuccess(false)
        return
      }
      console.log('[ModelConfigPage] ✅ Final check passed, redirecting to dashboard...')
      router.push("/dashboard")
    }, 800)  // Increased from 500ms
  }

  // Watch for configuration success
  useEffect(() => {
    if (isConfigured) {
      // Configuration is already set, but we still show the form
      // User can update if needed
    }
  }, [isConfigured])

  useEffect(() => {
    if (initialized && !isAuthenticated) {
      router.push("/login")
    }
  }, [initialized, isAuthenticated, router])

  if (!initialized || !isAuthenticated) {
    return null
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[radial-gradient(circle_at_top,_rgba(59,130,246,0.28),_transparent_35%),linear-gradient(135deg,#eff6ff_0%,#ffffff_45%,#dbeafe_100%)] p-4 dark:bg-[radial-gradient(circle_at_top,_rgba(37,99,235,0.22),_transparent_35%),linear-gradient(135deg,#020617_0%,#0f172a_50%,#111827_100%)]">
      <div className="absolute right-6 top-6 z-20">
        <ThemeToggle />
      </div>
      {/* Main content */}
      <div className="relative z-10 w-full max-w-md">
        {showSuccess ? (
          <div className="text-center space-y-4 animate-fade-in">
            <div className="w-16 h-16 rounded-full flex items-center justify-center mx-auto" style={{ backgroundColor: '#2E7AF5' }}>
              <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-slate-900">Configuration Saved!</h2>
            <p className="text-slate-700">Redirecting to dashboard...</p>
            <div className="w-full rounded-full h-2" style={{ backgroundColor: 'rgba(46, 122, 245, 0.2)' }}>
              <div className="h-2 rounded-full animate-pulse" style={{ width: '100%', backgroundColor: '#2E7AF5' }}></div>
            </div>
          </div>
        ) : (
          <ModelConfigurationCard onConfigurationSuccess={handleConfigurationSuccess} />
        )}
      </div>
    </main>
  )
}
