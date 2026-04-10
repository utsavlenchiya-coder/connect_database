"use client"

import type React from "react"
import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { useModelConfigurationContext, type ModelConfiguration } from "@/contexts/ModelConfigurationContext"
import { Eye, EyeOff, CheckCircle, AlertCircle, Key, Brain, Settings } from "lucide-react"
import { API_CONFIG, buildApiUrl } from "@/config/api"

/**
 * Model options for each provider
 */
const MODEL_OPTIONS = {
  groq: [
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3-32b",
    "mistral-saba-24b",
    "llama-3.1-8b-instant",
    "whisper-large-v3-turbo",
  ],
  gemini: [
    "gemini-3-pro",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-pro",
    "gemini-2.0-flash",
  ],
  openai: [
    "gpt-5.1",
    "gpt-5",
    "gpt-4o",
    "gpt-4o-mini",
    "gpt-4-turbo",
  ],
}

/**
 * Default models for each provider
 */
const DEFAULT_MODELS = {
  groq: "meta-llama/llama-4-scout-17b-16e-instruct",
  gemini: "gemini-2.0-flash",
  openai: "gpt-4o",
}

/**
 * Helper component for displaying field errors
 */
function FieldError({ error }: { readonly error: string | undefined }) {
  if (!error) return null

  return (
    <p className="text-sm text-red-500 flex items-center gap-1">
      <AlertCircle className="w-3 h-3" />
      {error}
    </p>
  )
}

/**
 * Helper component for configuration status messages
 */
interface ConfigStatusProps {
  readonly status: "idle" | "saving" | "success" | "error"
  readonly message?: string
  readonly error?: string
}

function ConfigStatus({ status, message, error }: ConfigStatusProps) {
  if (status === "saving") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-blue-600 dark:text-blue-400 animate-pulse">
        <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
        Saving configuration...
      </div>
    )
  }

  if (status === "success") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-green-600 dark:text-green-400 animate-fade-in">
        <CheckCircle className="w-4 h-4" />
        {message || "Configuration saved successfully!"}
      </div>
    )
  }

  if (status === "error") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-red-600 dark:text-red-400 animate-fade-in">
        <AlertCircle className="w-4 h-4" />
        {error || "Failed to save configuration. Please try again."}
      </div>
    )
  }

  return null
}

/**
 * ModelConfigurationCard Component
 * 
 * A modern, accessible model configuration form with enhanced UI design.
 * Features:
 * - Glass morphism design with backdrop blur
 * - Smooth animations and transitions
 * - API key visibility toggle
 * - Form validation states
 * - Responsive design
 * - Dynamic model options based on provider
 */
interface ModelConfigurationCardProps {
  onConfigurationSuccess?: () => void
}

export function ModelConfigurationCard({ onConfigurationSuccess }: ModelConfigurationCardProps = {}) {
  const { modelConfig, saveModelConfig } = useModelConfigurationContext()

  const [formData, setFormData] = useState<ModelConfiguration>({
    provider: modelConfig.provider || "",
    modelName: modelConfig.modelName || "",
    apiKey: modelConfig.apiKey || "",
  })

  const [showApiKey, setShowApiKey] = useState(false)
  const [status, setStatus] = useState<"idle" | "saving" | "success" | "error">("idle")
  const [errorMessage, setErrorMessage] = useState<string>("")
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  // Update form data when context changes (including when reset to empty)
  useEffect(() => {
    setFormData({
      provider: modelConfig.provider || "",
      modelName: modelConfig.modelName || "",
      apiKey: modelConfig.apiKey || "",
    })
  }, [modelConfig])

  // Reset model name when provider changes
  useEffect(() => {
    if (formData.provider === "groq" || formData.provider === "gemini" || formData.provider === "openai") {
      const defaultModel = DEFAULT_MODELS[formData.provider]
      setFormData(prev => ({
        ...prev,
        modelName: defaultModel,
      }))
      // Clear validation error for modelName when provider changes
      setValidationErrors(prev => {
        const newErrors = { ...prev }
        delete newErrors.modelName
        return newErrors
      })
    }
  }, [formData.provider])

  /**
   * Validates the form data
   */
  function validateForm(): boolean {
    const errors: Record<string, string> = {}

    if (!formData.provider) {
      errors.provider = "Model provider is required"
    }

    if (!formData.modelName) {
      errors.modelName = "Model name is required"
    }

    if (!formData.apiKey || formData.apiKey.trim() === "") {
      errors.apiKey = "API key is required"
    } else if (formData.apiKey.length < 10) {
      errors.apiKey = "API key appears to be invalid (too short)"
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  /**
   * Handles form submission
   */
  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setStatus("idle")
    setErrorMessage("")

    if (!validateForm()) {
      setStatus("error")
      setErrorMessage("Please fix the errors above")
      return
    }

    try {
      // Step 1: Show validating status
      setStatus("saving")
      setErrorMessage("")

      // Step 2: Validate API key first
      const validationUrl = buildApiUrl(API_CONFIG.ENDPOINTS.QUERY_GENERATION.VALIDATE_MODEL_CONFIG)
      const validationResponse = await fetch(validationUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          provider: formData.provider,
          model_name: formData.modelName,
          api_key: formData.apiKey,
        }),
      })

      const validationResult = await validationResponse.json()

      // Step 3: Check validation result
      if (!validationResult.success || !validationResult.data?.valid) {
        setStatus("error")
        setErrorMessage(
          validationResult.data?.message ||
          validationResult.message ||
          "Invalid API key or model. Please check your credentials and try again."
        )
        return // Don't save if validation fails
      }

      // Step 4: If valid, save configuration
      console.log('[ModelConfigCard] Validation successful, saving config...')
      const configToSave = {
        provider: formData.provider as "groq" | "gemini" | "openai",
        modelName: formData.modelName,
        apiKey: formData.apiKey,
      }
      console.log('[ModelConfigCard] Config to save:', {
        provider: configToSave.provider,
        modelName: configToSave.modelName,
        hasApiKey: !!configToSave.apiKey
      })

      // Save to context (which saves to localStorage)
      await saveModelConfig(configToSave)
      console.log('[ModelConfigCard] saveModelConfig completed')

      // Step 5: CRITICAL - Verify localStorage was actually saved before proceeding
      // This prevents race condition where redirect happens before storage persists
      const verifyAttempts = 20
      let verified = false

      for (let i = 0; i < verifyAttempts; i++) {
        const stored = localStorage.getItem('model_configuration')
        if (stored) {
          try {
            const parsed = JSON.parse(stored)
            // Accept if provider/model match AND either apiKey matches exactly OR it's a token (starts with ey)
            // since the context tokenizes the key during save.
            const providerMatch = parsed.provider === configToSave.provider
            const modelMatch = parsed.modelName === configToSave.modelName
            const keyMatch = parsed.apiKey === configToSave.apiKey || parsed.apiKey?.startsWith('ey')

            if (providerMatch && modelMatch && keyMatch) {
              verified = true
              console.log('[ModelConfigCard] ✅ localStorage verified successfully after', i + 1, 'attempts')

              // FORCE a sync write by reading it multiple times
              for (let j = 0; j < 5; j++) {
                const recheck = localStorage.getItem('model_configuration')
                if (!recheck) {
                  console.error('[ModelConfigCard] ❌ localStorage disappeared on recheck', j)
                  verified = false
                  break
                }
              }

              if (verified) {
                console.log('[ModelConfigCard] ✅ localStorage stable after 5 rechecks')
                break
              }
            }
          } catch (e) {
            console.warn('[ModelConfigCard] Failed to parse stored config:', e)
          }
        }
        // Wait a bit before next attempt (total max wait: 200ms)
        await new Promise(resolve => setTimeout(resolve, 10))
      }


      if (!verified) {
        console.error('[ModelConfigCard] ❌ Failed to verify localStorage save!')
        setStatus("error")
        setErrorMessage("Failed to save configuration. Please check if your browser allows localStorage.")
        return
      }

      setStatus("success")
      console.log('[ModelConfigCard] Status set to success')

      // Call success callback after verification
      if (onConfigurationSuccess) {
        setTimeout(() => {
          console.log('[ModelConfigCard] Calling onConfigurationSuccess callback')
          onConfigurationSuccess()
        }, 500)
      }
    } catch (error) {
      setStatus("error")
      if (error instanceof Error && error.message.includes("fetch")) {
        setErrorMessage("Failed to validate API key. Please check your internet connection and try again.")
      } else {
        setErrorMessage(error instanceof Error ? error.message : "Failed to save configuration")
      }
    }
  }

  /**
   * Updates form data for a specific field
   */
  function updateField(field: keyof ModelConfiguration, value: string) {
    setFormData(prev => ({
      ...prev,
      [field]: value,
    }))

    // Clear validation error for this field
    setValidationErrors(prev => {
      const newErrors = { ...prev }
      delete newErrors[field]
      return newErrors
    })

    // Reset status when user makes changes
    if (status !== "idle") {
      setStatus("idle")
      setErrorMessage("")
    }
  }

  const getAvailableModels = (): string[] => {
    if (formData.provider === "groq") return MODEL_OPTIONS.groq
    if (formData.provider === "gemini") return MODEL_OPTIONS.gemini
    if (formData.provider === "openai") return MODEL_OPTIONS.openai
    return []
  }

  const availableModels = getAvailableModels()

  return (
    <div className="w-full max-w-md mx-auto">
      <div className={cn(
        "bg-white/80 dark:bg-slate-900/80 backdrop-blur-lg",
        "rounded-2xl shadow-2xl border border-white/20",
        "p-6 md:p-8 space-y-6",
        "animate-fade-in"
      )}>
        {/* Header */}
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Brain className="w-6 h-6 text-blue-600 dark:text-blue-400" />
            <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
              Model Configuration
            </h2>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Configure your AI model provider and API key
          </p>
        </div>

        {/* Form */}
        <form onSubmit={onSubmit} className="space-y-5">
          {/* Model Provider */}
          <div className="space-y-2">
            <Label htmlFor="provider" className="text-sm font-medium flex items-center gap-2">
              <Settings className="w-4 h-4" />
              Model Provider
            </Label>
            <Select
              value={formData.provider}
              onValueChange={(value) => updateField("provider", value)}
            >
              <SelectTrigger
                id="provider"
                className={cn(
                  "w-full bg-white/50 dark:bg-slate-800/50",
                  "border-white/20 focus:border-blue-500",
                  validationErrors.provider && "border-red-500"
                )}
              >
                <SelectValue placeholder="Select provider" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="groq">Groq</SelectItem>
                <SelectItem value="gemini">Gemini</SelectItem>
                <SelectItem value="openai">OpenAI</SelectItem>
              </SelectContent>
            </Select>
            <FieldError error={validationErrors.provider} />
          </div>

          {/* Model Name */}
          <div className="space-y-2">
            <Label htmlFor="modelName" className="text-sm font-medium flex items-center gap-2">
              <Brain className="w-4 h-4" />
              Model Name
            </Label>
            <Select
              value={formData.modelName}
              onValueChange={(value) => updateField("modelName", value)}
              disabled={!formData.provider || availableModels.length === 0}
            >
              <SelectTrigger
                id="modelName"
                className={cn(
                  "w-full bg-white/50 dark:bg-slate-800/50",
                  "border-white/20 focus:border-blue-500",
                  validationErrors.modelName && "border-red-500",
                  (!formData.provider || availableModels.length === 0) && "opacity-50 cursor-not-allowed"
                )}
              >
                <SelectValue placeholder={formData.provider ? "Select model" : "Select provider first"} />
              </SelectTrigger>
              <SelectContent>
                {availableModels.map((model) => (
                  <SelectItem key={model} value={model}>
                    {model}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <FieldError error={validationErrors.modelName} />
          </div>

          {/* API Key */}
          <div className="space-y-2">
            <Label htmlFor="apiKey" className="text-sm font-medium flex items-center gap-2">
              <Key className="w-4 h-4" />
              API Key
            </Label>
            <div className="relative">
              <Input
                id="apiKey"
                type={showApiKey ? "text" : "password"}
                value={formData.apiKey}
                onChange={(e) => updateField("apiKey", e.target.value)}
                placeholder="Enter your API key"
                className={cn(
                  "w-full bg-white/50 dark:bg-slate-800/50",
                  "border-white/20 focus:border-blue-500",
                  "pr-10",
                  validationErrors.apiKey && "border-red-500"
                )}
              />
              <button
                type="button"
                onClick={() => setShowApiKey(!showApiKey)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200"
                aria-label={showApiKey ? "Hide API key" : "Show API key"}
              >
                {showApiKey ? (
                  <EyeOff className="w-4 h-4" />
                ) : (
                  <Eye className="w-4 h-4" />
                )}
              </button>
            </div>
            <FieldError error={validationErrors.apiKey} />
          </div>

          {/* Status Message */}
          {status !== "idle" && (
            <ConfigStatus status={status} message={status === "success" ? "Configuration saved!" : undefined} error={errorMessage} />
          )}

          {/* Submit Button */}
          <Button
            type="submit"
            className={cn(
              "w-full bg-blue-600 hover:bg-blue-700",
              "text-white font-medium py-6",
              "transition-all duration-200",
              "shadow-lg hover:shadow-xl",
              status === "saving" && "opacity-50 cursor-not-allowed"
            )}
            disabled={status === "saving"}
          >
            {status === "saving" ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2"></div>
                Saving...
              </>
            ) : (
              "Save"
            )}
          </Button>
        </form>
      </div>
    </div>
  )
}

