"use client"

import React, { createContext, useContext, ReactNode, useState, useEffect, useCallback } from "react"
import { API_CONFIG } from "@/config/api"

export interface ModelConfiguration {
  provider: "groq" | "gemini" | "openai" | ""
  modelName: string
  apiKey: string
}

interface ModelConfigurationContextType {
  modelConfig: ModelConfiguration
  setModelConfig: (config: ModelConfiguration) => void
  saveModelConfig: (config: ModelConfiguration) => void
  resetModelConfig: () => void
  isConfigured: boolean
}

const ModelConfigurationContext = createContext<ModelConfigurationContextType | undefined>(undefined)

const STORAGE_KEY = "model_configuration"

const defaultConfig: ModelConfiguration = {
  provider: "",
  modelName: "",
  apiKey: "",
}

interface ModelConfigurationProviderProps {
  children: ReactNode
}

export function ModelConfigurationProvider({ children }: ModelConfigurationProviderProps) {
  const [modelConfig, setModelConfigState] = useState<ModelConfiguration>(defaultConfig)

  // Load from localStorage on mount
  useEffect(() => {
    // Add small delay to ensure localStorage is ready after navigation
    const loadConfig = () => {
      try {
        let stored = localStorage.getItem(STORAGE_KEY)
        console.log('[ModelConfig] Loading from localStorage:', stored ? 'Found' : 'NULL')

        if (stored) {
          const parsed = JSON.parse(stored)
          console.log('[ModelConfig] Parsed config:', {
            provider: parsed.provider,
            modelName: parsed.modelName,
            hasApiKey: !!parsed.apiKey
          })
          setModelConfigState(parsed)
        } else {
          console.warn('[ModelConfig] No config found in localStorage')

          // Try to recover from sessionStorage backup
          const backup = sessionStorage.getItem('model_configuration_backup')
          if (backup) {
            console.log('[ModelConfig] 🔄 Recovering from sessionStorage backup!')
            try {
              const parsed = JSON.parse(backup)
              // Restore to localStorage
              localStorage.setItem(STORAGE_KEY, backup)
              setModelConfigState(parsed)
              console.log('[ModelConfig] ✅ Config recovered successfully')
              return
            } catch (e) {
              console.error('[ModelConfig] Failed to parse backup:', e)
            }
          }

          // Retry once after a short delay (handles race condition on page load)
          setTimeout(() => {
            const retryStored = localStorage.getItem(STORAGE_KEY)
            if (retryStored) {
              console.log('[ModelConfig] Config found on retry!')
              const retryParsed = JSON.parse(retryStored)
              setModelConfigState(retryParsed)
            } else {
              console.error('[ModelConfig] ❌ Still no config after retry')
              console.error('[ModelConfig] ❌ localStorage appears to be cleared or disabled')

              // Final attempt: check if localStorage is working at all
              try {
                localStorage.setItem('test_key', 'test_value')
                const testRead = localStorage.getItem('test_key')
                if (testRead === 'test_value') {
                  console.log('[ModelConfig] ✅ localStorage is working')
                  localStorage.removeItem('test_key')
                } else {
                  console.error('[ModelConfig] ❌ localStorage read/write mismatch!')
                }
              } catch (e) {
                console.error('[ModelConfig] ❌ localStorage is disabled or blocked:', e)
              }
            }
          }, 150)  // Increased delay
        }
      } catch (error) {
        console.error("Failed to load model configuration from localStorage:", error)
      }
    }

    // Increased delay to ensure DOM and storage are ready
    const timer = setTimeout(loadConfig, 100)  // Increased from 50ms
    return () => clearTimeout(timer)
  }, [])

  const setModelConfig = useCallback((config: ModelConfiguration) => {
    setModelConfigState(config)
  }, [])

  const saveModelConfig = useCallback(async (config: ModelConfiguration) => {
    try {
      console.log('[ModelConfig] Tokenizing AI Key...')

      // If we have an API key, tokenize it!
      let apiKeyToSave = config.apiKey

      if (config.apiKey && !config.apiKey.startsWith("ey")) { // Simple check to see if it's already a token (JWTs start with ey)
        try {
          const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.TOKENIZE_AI}`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              provider: config.provider,
              api_key: config.apiKey,
              model_name: config.modelName
            })
          })

          if (response.ok) {
            const data = await response.json()
            if (data.ai_token) {
              console.log('[ModelConfig] ✅ Key tokenized successfully')
              apiKeyToSave = data.ai_token
            } else {
              console.warn('[ModelConfig] ⚠️ No token in response, backend will use raw key')
            }
          } else {
            console.warn('[ModelConfig] ⚠️ Tokenization failed (HTTP error), backend will use raw key')
          }
        } catch (e) {
          console.warn('[ModelConfig] ⚠️ Tokenization request failed, backend will use raw key:', e)
        }
      }

      const configToSave = {
        ...config,
        apiKey: apiKeyToSave
      }

      console.log('[ModelConfig] Saving to localStorage:', {
        provider: configToSave.provider,
        modelName: configToSave.modelName,
        hasApiKey: !!configToSave.apiKey,
        isTokenized: configToSave.apiKey.startsWith("ey")
      })

      localStorage.setItem(STORAGE_KEY, JSON.stringify(configToSave))
      setModelConfigState(configToSave)
      console.log('[ModelConfig] Save successful')
    } catch (error) {
      console.error("Failed to save model configuration to localStorage:", error)
      throw error
    }
  }, [])

  const resetModelConfig = useCallback(() => {
    try {
      localStorage.removeItem(STORAGE_KEY)
      setModelConfigState(defaultConfig)
    } catch (error) {
      console.error("Failed to reset model configuration:", error)
    }
  }, [])

  const isConfigured = modelConfig.provider !== "" && modelConfig.modelName !== "" && modelConfig.apiKey !== ""

  const contextValue: ModelConfigurationContextType = {
    modelConfig,
    setModelConfig,
    // We cast to any here because the interface expects void but we are async
    // This is fine for React event handlers
    saveModelConfig: saveModelConfig as any,
    resetModelConfig,
    isConfigured,
  }

  return (
    <ModelConfigurationContext.Provider value={contextValue}>
      {children}
    </ModelConfigurationContext.Provider>
  )
}

export function useModelConfigurationContext() {
  const context = useContext(ModelConfigurationContext)
  if (context === undefined) {
    throw new Error("useModelConfigurationContext must be used within a ModelConfigurationProvider")
  }
  return context
}
