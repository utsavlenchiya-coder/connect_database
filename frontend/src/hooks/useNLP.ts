import { useState, useCallback } from "react"
import { useModelConfigurationContext } from "@/contexts/ModelConfigurationContext"
import type {
  NLPQueryRequest,
  QueryValidationRequest,
  QueryValidationResponse,
  QueryExplanationRequest,
  QueryExplanationResponse,
  QueryRefinementRequest,
  QueryRefinementResponse,
  NLPApiResponse,
  NLPCapabilities,
  NLPProcessingState,
  ConnectionFormData,
  ModelConfig
} from "@/types"
import { API_CONFIG } from "@/config/api"

// API Configuration
const API_BASE_URL = API_CONFIG.BASE_URL

/**
 * Custom hook for managing NLP operations
 * 
 * @returns Object containing NLP state and methods
 */
export function useNLP() {
  const { modelConfig, isConfigured } = useModelConfigurationContext()
  const [processingState, setProcessingState] = useState<NLPProcessingState>({
    isProcessing: false
  })
  const [capabilities, setCapabilities] = useState<NLPCapabilities | null>(null)
  const [lastResult, setLastResult] = useState<any>(null)

  /**
   * Get model_config from context if configured, otherwise return undefined
   */
  const getModelConfig = useCallback((): ModelConfig | undefined => {
    if (isConfigured && modelConfig.provider && modelConfig.modelName && modelConfig.apiKey) {
      return {
        provider: modelConfig.provider as "groq" | "gemini" | "openai",
        model_name: modelConfig.modelName,
        api_key: modelConfig.apiKey
      }
    }
    return undefined
  }, [isConfigured, modelConfig])

  /**
   * Helper function to fetch database schema using unified endpoint
   */
  const fetchSchema = useCallback(async (connectionData: ConnectionFormData, token?: string): Promise<Response> => {
    const formData = new FormData()

    // SQLite: Send file
    if (connectionData.channel === "sqlite" && connectionData.sqliteFile) {
      formData.append("file", connectionData.sqliteFile)
    }

    // Other DBs: No connection details in body, they are in token

    formData.append("table_name", "all") // Get all tables schema for context

    const headers: HeadersInit = {}
    if (token) {
      headers["Authorization"] = `Bearer ${token}`
    }

    return fetch(`${API_BASE_URL}/api/v1/connection/schema`, {
      method: "POST",
      headers,
      body: formData,
    })
  }, [])

  /**
   * Process natural language query
   */
  const processQuery = useCallback(async (
    request: NLPQueryRequest,
    token?: string
  ): Promise<NLPApiResponse> => {
    setProcessingState({
      isProcessing: true,
      currentOperation: "Processing query...",
      progress: 0
    })

    try {
      // Add model_config if not already present and if configured
      const model_config = request.model_config || getModelConfig()
      const requestWithConfig = {
        ...request,
        model_config
      }

      const headers: HeadersInit = {
        "Content-Type": "application/json",
      }

      // Auto-inject Database Token
      if (token) {
        headers["Authorization"] = `Bearer ${token}`
      }

      // Auto-inject AI Token (always send if present, regardless of format)
      if (model_config && model_config.api_key) {
        headers["X-AI-Token"] = model_config.api_key

        // Keep model_config in body but remove api_key.
        // Backend overrides api_key from token but uses provider/model_name from body.
        requestWithConfig.model_config = {
          ...model_config,
          api_key: undefined as any // Cast to satisfy type definition if strict
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/query-generation/generate-and-execute`, {
        method: "POST",
        headers,
        body: JSON.stringify(requestWithConfig),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result: NLPApiResponse = await response.json()

      setProcessingState({
        isProcessing: false,
        result: result.data
      })

      setLastResult(result.data)
      return result

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Unknown error occurred"
      setProcessingState({
        isProcessing: false,
        error: errorMessage
      })
      throw error
    }
  }, [modelConfig, isConfigured, getModelConfig])

  /**
   * Generate SQL from natural language
   */
  const generateSQL = useCallback(async (
    question: string,
    connectionData: ConnectionFormData,
    provider: "openai" | "claude" = "openai",
    token?: string
  ): Promise<string> => {
    setProcessingState({
      isProcessing: true,
      currentOperation: "Generating SQL...",
      progress: 25
    })

    try {
      // First get database schema using unified endpoint
      const schemaResponse = await fetchSchema(connectionData, token)


      if (!schemaResponse.ok) {
        throw new Error("Failed to fetch database schema")
      }

      const schemaData = await schemaResponse.json()
      setProcessingState(prev => ({ ...prev, progress: 50 }))

      // Extract schema data based on database type
      let schemaInfo = {}
      if (connectionData.channel === "sqlite") {
        // For SQLite, use all_schemas from the response
        schemaInfo = schemaData.data?.all_schemas || {}
      } else {
        // For other databases, use the standard schema format
        schemaInfo = schemaData.data || {}
      }

      // Generate SQL using NLP
      const model_config = getModelConfig()
      const request: NLPQueryRequest = {
        question,
        database_type: connectionData.channel,
        schema: schemaInfo,
        query_type: "sql_generation",
        provider,
        model_config,
        use_few_shot: true,
        max_retries: 3
      }

      const result = await processQuery(request, token)

      setProcessingState(prev => ({ ...prev, progress: 100 }))

      return result.data.sql_query || ""

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Failed to generate SQL"
      setProcessingState({
        isProcessing: false,
        error: errorMessage
      })
      throw error
    }
  }, [modelConfig, isConfigured, getModelConfig, fetchSchema, processQuery])

  /**
   * Validate SQL query
   */
  const validateQuery = useCallback(async (
    sqlQuery: string,
    connectionData: ConnectionFormData,
    provider: "openai" | "claude" = "openai",
    token?: string
  ): Promise<QueryValidationResponse> => {
    setProcessingState({
      isProcessing: true,
      currentOperation: "Validating query...",
      progress: 0
    })

    try {
      // Get database schema using unified endpoint
      const schemaResponse = await fetchSchema(connectionData, token)

      if (!schemaResponse.ok) {
        throw new Error("Failed to fetch database schema")
      }

      const schemaData = await schemaResponse.json()
      setProcessingState(prev => ({ ...prev, progress: 50 }))

      // Extract schema data based on database type
      let schemaInfo = {}
      if (connectionData.channel === "sqlite") {
        schemaInfo = schemaData.data?.all_schemas || {}
      } else {
        schemaInfo = schemaData.data || {}
      }

      const model_config = getModelConfig()
      const request: QueryValidationRequest = {
        sql_query: sqlQuery,
        database_type: connectionData.channel,
        schema: schemaInfo,
        provider,
        model_config
      }

      const headers: HeadersInit = {
        "Content-Type": "application/json",
      }

      // Auto-inject Database Token
      if (token) {
        headers["Authorization"] = `Bearer ${token}`
      }

      // Auto-inject AI Token (always send if present)
      if (model_config && model_config.api_key) {
        headers["X-AI-Token"] = model_config.api_key
        // Keep model_config in body but remove api_key so backend fills it from token
        request.model_config = {
          ...model_config,
          api_key: undefined as any
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/query-generation/validate-sql`, {
        method: "POST",
        headers,
        body: JSON.stringify(request),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result: QueryValidationResponse = await response.json()

      setProcessingState({
        isProcessing: false,
        result
      })

      return result

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Failed to validate query"
      setProcessingState({
        isProcessing: false,
        error: errorMessage
      })
      throw error
    }
  }, [modelConfig, isConfigured, getModelConfig, fetchSchema])

  /**
   * Explain SQL query
   */
  const explainQuery = useCallback(async (
    sqlQuery: string,
    connectionData: ConnectionFormData,
    provider: "openai" | "claude" = "openai",
    token?: string
  ): Promise<string> => {
    setProcessingState({
      isProcessing: true,
      currentOperation: "Explaining query...",
      progress: 0
    })

    try {
      // Get database schema using unified endpoint
      const schemaResponse = await fetchSchema(connectionData, token)

      if (!schemaResponse.ok) {
        throw new Error("Failed to fetch database schema")
      }

      const schemaData = await schemaResponse.json()
      setProcessingState(prev => ({ ...prev, progress: 50 }))

      // Extract schema data based on database type
      let schemaInfo = {}
      if (connectionData.channel === "sqlite") {
        schemaInfo = schemaData.data?.all_schemas || {}
      } else {
        schemaInfo = schemaData.data || {}
      }

      const model_config = getModelConfig()
      const request: QueryExplanationRequest = {
        sql_query: sqlQuery,
        database_type: connectionData.channel,
        schema: schemaInfo,
        provider,
        model_config
      }

      const headers: HeadersInit = {
        "Content-Type": "application/json",
      }

      // Auto-inject Database Token
      if (token) {
        headers["Authorization"] = `Bearer ${token}`
      }

      // Auto-inject AI Token (always send if present)
      if (model_config && model_config.api_key) {
        headers["X-AI-Token"] = model_config.api_key
        // Keep model_config in body but remove api_key so backend fills it from token
        request.model_config = {
          ...model_config,
          api_key: undefined as any
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/query-generation/explain-sql`, {
        method: "POST",
        headers,
        body: JSON.stringify(request),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result: QueryExplanationResponse = await response.json()

      setProcessingState({
        isProcessing: false,
        result
      })

      return result.explanation

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Failed to explain query"
      setProcessingState({
        isProcessing: false,
        error: errorMessage
      })
      throw error
    }
  }, [modelConfig, isConfigured, getModelConfig, fetchSchema])

  /**
   * Refine SQL query
   */
  const refineQuery = useCallback(async (
    originalSQL: string,
    refinementRequest: string,
    connectionData: ConnectionFormData,
    provider: "openai" | "claude" = "openai",
    token?: string
  ): Promise<QueryRefinementResponse> => {
    setProcessingState({
      isProcessing: true,
      currentOperation: "Refining query...",
      progress: 0
    })

    try {
      // Get database schema using unified endpoint
      const schemaResponse = await fetchSchema(connectionData, token)

      if (!schemaResponse.ok) {
        throw new Error("Failed to fetch database schema")
      }

      const schemaData = await schemaResponse.json()
      setProcessingState(prev => ({ ...prev, progress: 50 }))

      // Extract schema data based on database type
      let schemaInfo = {}
      if (connectionData.channel === "sqlite") {
        schemaInfo = schemaData.data?.all_schemas || {}
      } else {
        schemaInfo = schemaData.data || {}
      }

      const model_config = getModelConfig()
      const request: QueryRefinementRequest = {
        original_sql: originalSQL,
        refinement_request: refinementRequest,
        database_type: connectionData.channel,
        schema: schemaInfo,
        provider,
        model_config
      }

      const headers: HeadersInit = {
        "Content-Type": "application/json",
      }

      // Auto-inject Database Token
      if (token) {
        headers["Authorization"] = `Bearer ${token}`
      }

      // Auto-inject AI Token (always send if present)
      if (model_config && model_config.api_key) {
        headers["X-AI-Token"] = model_config.api_key
        // Keep model_config in body but remove api_key so backend fills it from token
        request.model_config = {
          ...model_config,
          api_key: undefined as any
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/query-generation/generate-and-execute`, {
        method: "POST",
        headers,
        body: JSON.stringify(request),
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result: QueryRefinementResponse = await response.json()

      setProcessingState({
        isProcessing: false,
        result
      })

      return result

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Failed to refine query"
      setProcessingState({
        isProcessing: false,
        error: errorMessage
      })
      throw error
    }
  }, [modelConfig, isConfigured, getModelConfig, fetchSchema])

  /**
   * Get NLP capabilities
   */
  const getCapabilities = useCallback(async (): Promise<NLPCapabilities> => {
    try {
      const response = await fetch(`${API_BASE_URL}/health`)

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const result = await response.json()
      setCapabilities(result)
      return result

    } catch (error) {
      console.error("Failed to get NLP capabilities:", error)
      return {
        nlp_enabled: false,
        available_providers: [],
        services_initialized: {},
        config_loaded: false
      }
    }
  }, [])

  /**
   * Reset processing state
   */
  const resetProcessingState = useCallback(() => {
    setProcessingState({
      isProcessing: false
    })
  }, [])

  /**
   * Clear last result
   */
  const clearLastResult = useCallback(() => {
    setLastResult(null)
  }, [])

  return {
    // State
    processingState,
    capabilities,
    lastResult,

    // Methods
    processQuery,
    generateSQL,
    validateQuery,
    explainQuery,
    refineQuery,
    getCapabilities,
    resetProcessingState,
    clearLastResult
  }
}
