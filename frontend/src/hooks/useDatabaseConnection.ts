import { useState, useCallback, useEffect } from "react"
import type {
  ConnectionFormData,
  ConnectionState,
  SavedConnectionDetail,
  SavedConnectionSummary,
  ValidationError,
  SQLiteFileInfo,
} from "@/types"
import { API_CONFIG } from "@/config/api"
import { useAuthContext } from "@/contexts/AuthContext"
import { encryptCredentialsForRequest, isEncryptionAvailable } from "@/utils/encryption"

// Storage keys for session persistence
const ACCESS_TOKEN_KEY = 'db_access_token'
const REFRESH_TOKEN_KEY = 'db_refresh_token'
const CONNECTION_STATE_KEY = 'db_connection_state'
const CONNECTION_DATA_KEY = 'db_connection_data'

// API Configuration
const API_BASE_URL = API_CONFIG.BASE_URL

/**
 * Pre-fetch schema in background after successful connection.
 * This runs asynchronously and doesn't block the UI.
 * Schema will be cached for fast query generation.
 */
async function prefetchSchemaInBackground(token: string, file?: File): Promise<void> {
  try {
    const formData = new FormData()

    // If SQLite, handle file
    if (file) {
      formData.append("file", file)
    }

    // No request payload needed - token has it all

    // Call pre-fetch endpoint in background (don't await - fire and forget)
    // Unified endpoint handles both
    fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.CONNECTION.PREFETCH_SCHEMA}`, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${token}`
      },
      body: file ? formData : undefined,
    }).then(response => {
      if (response.ok) {
        console.debug("✅ Schema pre-fetched and cached successfully")
      } else {
        console.debug("Schema pre-fetch completed with status:", response.status)
      }
    }).catch(error => {
      // Silent failure - will fetch on-demand
      console.debug("Schema pre-fetch error (non-critical):", error)
    })
    // Don't await - let it run in background
  } catch (error) {
    // Silent failure
    console.debug("Schema pre-fetch error:", error)
  }
}


// Helper function to detect serverless Elasticsearch hosts
const isServerlessHost = (host: string): boolean => {
  const serverlessIndicators = [
    'bonsaisearch.net',
    'elastic-cloud.com',
    'es.amazonaws.com',
    'opensearch',
    'cloud.elastic.co',
    'found.io',
    'elasticcloud',
    'azure.com',
    'gcp.com'
  ]

  const hostLower = host.toLowerCase()
  return serverlessIndicators.some(indicator => hostLower.includes(indicator))
}

// Table interface
interface DatabaseTable {
  name: string
  type: string
  estimated_rows: number
  size: string
  icon: string
}

/**
 * Neo4j URI parsing result interface
 */
interface Neo4jUriParseResult {
  host: string
  port: number
  ssl: boolean | undefined
}

/**
 * Utility function to parse Neo4j URI and extract hostname, port, and SSL settings
 * 
 * Supports formats:
 * - neo4j://hostname:port
 * - neo4j+s://hostname:port (SSL enabled)
 * - hostname (plain hostname, defaults to port 7687)
 * - e0f2920e.databases.neo4j.io (cloud instance, auto-detects SSL)
 * 
 * @param uri - Neo4j URI or hostname
 * @param channel - Database channel type
 * @returns Parsed connection details
 */
function parseNeo4jUri(uri: string, channel: string): Neo4jUriParseResult {
  let hostValue = uri.trim()
  let portValue = channel === "neo4j" ? 7687 : 0
  let sslValue: boolean | undefined = undefined

  if (channel === "neo4j" && hostValue.includes("://")) {
    try {
      // Parse Neo4j URI format: neo4j://host:port or neo4j+s://host:port
      const uriRegex = /^(neo4j(\+s)?):\/\/([^:/]+)(?::(\d+))?/
      const uriMatch = uriRegex.exec(hostValue)
      if (uriMatch) {
        const hasSsl = uriMatch[2] === '+s'
        const hostname = uriMatch[3]
        const port = uriMatch[4]

        hostValue = hostname
        portValue = port ? parseInt(port, 10) : 7687
        sslValue = hasSsl
      } else {
        // Fallback: try URL parsing for other formats
        const url = new URL(hostValue)
        hostValue = url.hostname
        portValue = url.port ? parseInt(url.port, 10) : 7687
        sslValue = hostValue.includes('neo4j.io') || hostValue.includes('databases.neo4j')
      }
    } catch (uriError: unknown) {
      // If URL parsing fails, try to extract hostname manually
      // Log the error for debugging purposes
      console.debug("Failed to parse Neo4j URI:", uriError instanceof Error ? uriError.message : "Unknown error")
      const hostnameRegex = /(?:neo4j\+s?:\/\/)?([^:/]+)/
      const match = hostnameRegex.exec(hostValue)
      if (match) {
        hostValue = match[1]
        // Auto-detect SSL for cloud databases
        sslValue = hostValue.includes('neo4j.io') || hostValue.includes('databases.neo4j')
      }
    }
  }

  return { host: hostValue, port: portValue, ssl: sslValue }
}

/**
 * Helper function to validate port number
 */
function validatePort(port: string): ValidationError | null {
  if (!port.trim()) {
    return { field: "port", message: "Port is required" }
  }
  const portNum = parseInt(port)
  if (isNaN(portNum) || portNum < 1 || portNum > 65535) {
    return { field: "port", message: "Port must be a number between 1 and 65535" }
  }
  return null
}

/**
 * Helper function to check if database name is required
 */
function isDatabaseNameRequired(channel: string): boolean {
  return channel !== "elasticsearch" && channel !== "neo4j"
}

/**
 * Custom hook for managing database connection state and operations
 * 
 * @returns Object containing connection state and methods
 */
export function useDatabaseConnection() {
  const { accessToken: userAccessToken, isAuthenticated } = useAuthContext()
  const [connectionState, setConnectionState] = useState<ConnectionState>({
    status: "idle",
  })
  const [validationErrors, setValidationErrors] = useState<ValidationError[]>([])
  const [sqliteFileInfo, setSqliteFileInfo] = useState<SQLiteFileInfo | null>(null)
  const [databaseTables, setDatabaseTables] = useState<DatabaseTable[]>([])
  const [tablesLoading, setTablesLoading] = useState(false)
  const [tableData, setTableData] = useState<Record<string, any[]>>({})
  const [tableDataLoading, setTableDataLoading] = useState<Record<string, boolean>>({})
  const [tableSchema, setTableSchema] = useState<Record<string, any[]>>({})
  const [tableSchemaLoading, setTableSchemaLoading] = useState<Record<string, boolean>>({})
  const [tablePagination, setTablePagination] = useState<Record<string, { page: number; limit: number; total_rows: number; total_pages: number; has_next: boolean; has_previous: boolean }>>({})
  const [currentConnectionData, setCurrentConnectionData] = useState<ConnectionFormData | null>(null)
  const [connectionPassword, setConnectionPassword] = useState<string>("")

  const [connectionToken, setConnectionToken] = useState<string | null>(null)
  const [refreshToken, setRefreshToken] = useState<string | null>(null)
  const [sessionRestored, setSessionRestored] = useState<boolean>(false)
  const [savedConnections, setSavedConnections] = useState<SavedConnectionSummary[]>([])
  const [savedConnectionsLoading, setSavedConnectionsLoading] = useState<boolean>(false)

  // Restore session from sessionStorage on mount
  useEffect(() => {
    const storedAccessToken = sessionStorage.getItem(ACCESS_TOKEN_KEY)
    const storedRefreshToken = sessionStorage.getItem(REFRESH_TOKEN_KEY)
    const storedConnectionState = sessionStorage.getItem(CONNECTION_STATE_KEY)
    const storedConnectionData = sessionStorage.getItem(CONNECTION_DATA_KEY)

    if (storedAccessToken) {
      console.debug('[Auth] Restoring access token from sessionStorage')
      setConnectionToken(storedAccessToken)
    }
    if (storedRefreshToken) {
      console.debug('[Auth] Restoring refresh token from sessionStorage')
      setRefreshToken(storedRefreshToken)
    }
    if (storedConnectionState) {
      try {
        const parsedState = JSON.parse(storedConnectionState)
        console.debug('[Auth] Restoring connection state from sessionStorage')
        setConnectionState(parsedState)
      } catch (e) {
        console.error('[Auth] Failed to parse stored connection state:', e)
      }
    }
    if (storedConnectionData) {
      try {
        const parsedData = JSON.parse(storedConnectionData)
        console.debug('[Auth] Restoring connection data from sessionStorage')
        setCurrentConnectionData(parsedData)
      } catch (e) {
        console.error('[Auth] Failed to parse stored connection data:', e)
      }
    }

    // Mark session restoration as complete
    setSessionRestored(true)
  }, [])

  const saveConnectionForUser = useCallback(async (data: ConnectionFormData) => {
    if (!isAuthenticated || !userAccessToken || data.channel === "sqlite") {
      return
    }

    const connectionName =
      data.database.trim() ||
      data.host.trim() ||
      `${data.channel} connection`

    await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.SAVED_CONNECTIONS}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${userAccessToken}`,
      },
      body: JSON.stringify({
        name: connectionName,
        database_type: data.channel,
        host: data.host.trim(),
        port: data.channel === "neo4j" ? 7687 : parseInt(data.port || "0", 10) || 0,
        username: data.username.trim(),
        password: data.password,
        database: data.database.trim() || null,
        ssl: Boolean(data.ssl),
        certificate_path: data.certificatePath?.trim() || null,
      }),
    })
  }, [isAuthenticated, userAccessToken])

  const fetchSavedConnections = useCallback(async (): Promise<SavedConnectionSummary[]> => {
    if (!isAuthenticated || !userAccessToken) {
      setSavedConnections([])
      return []
    }

    setSavedConnectionsLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.SAVED_CONNECTIONS}`, {
        headers: {
          Authorization: `Bearer ${userAccessToken}`,
        },
      })

      if (!response.ok) {
        throw new Error("Failed to load saved connections")
      }

      const data = await response.json()
      const entries = (data ?? []) as SavedConnectionSummary[]
      setSavedConnections(entries)
      return entries
    } catch (error) {
      console.error("Failed to fetch saved connections:", error)
      setSavedConnections([])
      return []
    } finally {
      setSavedConnectionsLoading(false)
    }
  }, [isAuthenticated, userAccessToken])

  const getSavedConnection = useCallback(async (connectionId: string): Promise<SavedConnectionDetail | null> => {
    if (!userAccessToken) {
      return null
    }

    try {
      const response = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.SAVED_CONNECTIONS}/${connectionId}`, {
        headers: {
          Authorization: `Bearer ${userAccessToken}`,
        },
      })

      if (!response.ok) {
        throw new Error("Failed to load saved connection")
      }

      return await response.json() as SavedConnectionDetail
    } catch (error) {
      console.error("Failed to load saved connection:", error)
      return null
    }
  }, [userAccessToken])

  const deleteSavedConnection = useCallback(async (connectionId: string): Promise<void> => {
    if (!userAccessToken) {
      return
    }

    const response = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.SAVED_CONNECTIONS}/${connectionId}`, {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${userAccessToken}`,
      },
    })

    if (!response.ok) {
      throw new Error("Failed to delete saved connection")
    }

    setSavedConnections((prev) => prev.filter((entry) => entry.id !== connectionId))
  }, [userAccessToken])

  const markSavedConnectionUsed = useCallback(async (connectionId: string): Promise<void> => {
    if (!userAccessToken) {
      return
    }

    try {
      await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.SAVED_CONNECTIONS}/${connectionId}/touch`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${userAccessToken}`,
        },
      })
    } catch (error) {
      console.error("Failed to update saved connection usage:", error)
    }
  }, [userAccessToken])

  useEffect(() => {
    fetchSavedConnections().catch((error: unknown) => {
      console.error("Saved connection bootstrap failed:", error)
    })
  }, [fetchSavedConnections])

  // Save tokens to sessionStorage whenever they change
  useEffect(() => {
    if (connectionToken) {
      sessionStorage.setItem(ACCESS_TOKEN_KEY, connectionToken)
      console.debug('[Auth] Access token saved to sessionStorage')
    } else {
      sessionStorage.removeItem(ACCESS_TOKEN_KEY)
      console.debug('[Auth] Access token removed from sessionStorage')
    }
  }, [connectionToken])

  useEffect(() => {
    if (refreshToken) {
      sessionStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
      console.debug('[Auth] Refresh token saved to sessionStorage')
    } else {
      sessionStorage.removeItem(REFRESH_TOKEN_KEY)
      console.debug('[Auth] Refresh token removed from sessionStorage')
    }
  }, [refreshToken])

  // Save connection state to sessionStorage whenever it changes
  useEffect(() => {
    if (connectionState.status === 'success') {
      sessionStorage.setItem(CONNECTION_STATE_KEY, JSON.stringify(connectionState))
      console.debug('[Auth] Connection state saved to sessionStorage')
    } else if (connectionState.status === 'idle' || connectionState.status === 'error') {
      sessionStorage.removeItem(CONNECTION_STATE_KEY)
      console.debug('[Auth] Connection state removed from sessionStorage')
    }
  }, [connectionState])

  // Save connection data to sessionStorage whenever it changes
  useEffect(() => {
    if (currentConnectionData) {
      sessionStorage.setItem(CONNECTION_DATA_KEY, JSON.stringify(currentConnectionData))
      console.debug('[Auth] Connection data saved to sessionStorage')
    } else {
      sessionStorage.removeItem(CONNECTION_DATA_KEY)
      console.debug('[Auth] Connection data removed from sessionStorage')
    }
  }, [currentConnectionData])

  /**
   * Validates connection form data
   * @param data - Form data to validate
   * @returns Array of validation errors
   */
  const validateConnectionData = useCallback((data: ConnectionFormData): ValidationError[] => {
    const errors: ValidationError[] = []

    if (!data.channel.trim()) {
      errors.push({ field: "channel", message: "Database type is required" })
    }

    // For SQLite, only file upload is required
    if (data.channel === "sqlite") {
      if (!data.sqliteFile) {
        errors.push({ field: "sqliteFile", message: "SQLite database file is required" })
      }
      return errors
    }

    // For other databases, validate standard fields
    if (!data.host.trim()) {
      errors.push({ field: "host", message: "Host is required" })
    }

    // Port validation - Skip for Neo4j as it uses a default port (7687)
    if (data.channel !== "neo4j") {
      const portError = validatePort(data.port)
      if (portError) {
        errors.push(portError)
      }
    }

    if (!data.username.trim()) {
      errors.push({ field: "username", message: "Username is required" })
    }

    if (!data.password.trim()) {
      errors.push({ field: "password", message: "Password is required" })
    }

    // Database field is optional for Elasticsearch (uses indices) and Neo4j
    if (isDatabaseNameRequired(data.channel) && !data.database.trim()) {
      errors.push({ field: "database", message: "Database name is required" })
    }

    // Certificate path validation removed - backend now handles this intelligently
    // Local Elasticsearch can work without certificate (driver handles SSL gracefully)
    // Certificate is recommended but not required

    return errors
  }, [])

  /**
   * Tests database connection using the backend API
   * @param data - Connection form data
   * @returns Promise that resolves when connection is complete
   */
  const connectToDatabase = useCallback(async (data: ConnectionFormData): Promise<void> => {
    // Validate form data
    const errors = validateConnectionData(data)
    if (errors.length > 0) {
      setValidationErrors(errors)
      setConnectionState({ status: "error", error: "Validation failed" })
      return
    }

    setValidationErrors([])
    setConnectionState({ status: "connecting" })

    // Variables to store parsed connection values
    let parsedHost = data.host.trim()
    let parsedPort = data.port
    let finalSslValue: boolean | undefined = data.ssl // Default to form data, will be overridden for auto-detection

    try {
      // ---------------------------------------------------------
      // STEP 1: PREPARE PAYLOAD
      // ---------------------------------------------------------
      let requestPayload: any = {}

      // Handle SQLite connection
      if (data.channel === "sqlite") {
        if (!data.sqliteFile) {
          setConnectionState({ status: "error", error: "SQLite database file is required" })
          setValidationErrors([{ field: "sqliteFile", message: "SQLite database file is required" }])
          return
        }

        requestPayload = {
          database_type: "sqlite",
          host: data.sqliteFile.name,
          port: 0,
          username: "",
          password: "",
          database: "",
          ssl: false,
          timeout: 10
        }
      } else {
        // Prepare request payload for other databases
        const parsedUri = parseNeo4jUri(data.host, data.channel)
        const hostValue = parsedUri.host
        const portValue = data.channel === "neo4j" ? parsedUri.port : parseInt(data.port)
        const sslValue = parsedUri.ssl

        // Auto-detect SSL for Elasticsearch
        finalSslValue = sslValue
        if (data.channel === "elasticsearch") {
          if (isServerlessHost(hostValue)) {
            finalSslValue = true
          } else if (portValue === 443) {
            finalSslValue = true
          } else {
            finalSslValue = undefined
          }
        }

        parsedHost = hostValue
        parsedPort = portValue.toString()

        requestPayload = {
          database_type: data.channel,
          host: hostValue,
          port: portValue,
          username: data.username.trim(),
          password: data.password,
          ...(data.channel !== "elasticsearch" && { database: data.database.trim() || "" }),
          ssl: finalSslValue,
          timeout: 5,
          ...(data.channel === "elasticsearch" && data.certificatePath?.trim() ? { certificate_path: data.certificatePath.trim() } : {})
        }
      }

      // ---------------------------------------------------------
      // STEP 2: HANDSHAKE (GET TOKEN) - WITH RSA ENCRYPTION
      // ---------------------------------------------------------
      console.debug("Initiating Auth Handshake...")

      let tokenResponse: Response

      // Try RSA encryption if available
      if (isEncryptionAvailable()) {
        try {
          console.debug("🔐 Using RSA encryption for credentials")

          // Encrypt credentials client-side
          const encryptedPayload = await encryptCredentialsForRequest(requestPayload)

          // Send encrypted credentials
          tokenResponse = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.TOKEN}`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(encryptedPayload)
          })
        } catch (encryptionError) {
          console.warn("RSA encryption failed, falling back to plaintext over HTTPS:", encryptionError)

          // Fallback to plaintext (still over HTTPS)
          tokenResponse = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.TOKEN}`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(requestPayload)
          })
        }
      } else {
        console.debug("RSA encryption not available, using plaintext over HTTPS")

        // Plaintext over HTTPS (legacy mode)
        tokenResponse = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.TOKEN}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(requestPayload)
        })
      }

      if (!tokenResponse.ok) {
        throw new Error(`Authentication Failed: ${tokenResponse.statusText}`)
      }

      const tokenData = await tokenResponse.json()
      const accessToken = tokenData.access_token
      const newRefreshToken = tokenData.refresh_token

      if (!accessToken) {
        throw new Error("Authentication Failed: No access token received")
      }

      console.debug("✅ Auth Handshake Successful. Token received.")
      setConnectionToken(accessToken)
      if (newRefreshToken) {
        setRefreshToken(newRefreshToken)
      }


      // ---------------------------------------------------------
      // STEP 3: CONNECT (USE TOKEN)
      // ---------------------------------------------------------
      const formData = new FormData()

      // We do NOT send 'request' JSON body anymore for connection info
      // BUT if it's SQLite, we still need to send the file
      if (data.channel === "sqlite" && data.sqliteFile) {
        formData.append("file", data.sqliteFile)
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/connection/test`, {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${accessToken}`
          // Note: When using FormData, fetch automatically sets Content-Type to multipart/form-data with boundary
          // DO NOT manually set Content-Type here
        },
        // IMPORTANT: Only send body if we actually have a file (SQLite).
        // Sending an empty FormData causes "Error parsing body" in some backend configurations.
        body: data.channel === "sqlite" ? formData : undefined,
      })

      const result = await response.json()

      if (response.ok && result.success) {
        setConnectionState({
          status: "success",
          message: result.message || "Connection established successfully!",
          connection_info: result.data?.connection_info,
        })

        // PERFORMANCE OPTIMIZATION: Pre-fetch schema in background after successful connection
        // This ensures schema is cached and ready when user generates queries
        // Runs in parallel, doesn't block UI
        if (data.channel === "sqlite") {
          // Start SQLite schema pre-fetch in background (non-blocking)
          if (data.sqliteFile) {
            prefetchSchemaInBackground(accessToken, data.sqliteFile).catch((error: unknown) => {
              // Silent failure - schema will be fetched on-demand if pre-fetch fails
              console.debug("SQLite schema pre-fetch failed (will fetch on-demand):", error)
            })
          }
        } else {
          // Start schema pre-fetch in background (non-blocking)
          prefetchSchemaInBackground(accessToken).catch((error: unknown) => {
            // Silent failure - schema will be fetched on-demand if pre-fetch fails
            console.debug("Schema pre-fetch failed (will fetch on-demand):", error)
          })
        }

        if (data.channel === "sqlite") {
          setCurrentConnectionData({
            ...data,
            host: result.data?.filename || data.sqliteFile?.name || "sqlite_file",
            port: "0",
            password: "",
            ssl: false
          })
        } else {
          const normalizedConnectionData = {
            ...data,
            host: parsedHost,
            port: parsedPort,
            password: "",
            ssl: finalSslValue
          }
          setCurrentConnectionData(normalizedConnectionData)
          await saveConnectionForUser({
            ...normalizedConnectionData,
            password: data.password,
          })
          await fetchSavedConnections()
        }

        setConnectionPassword(data.password)
      } else {
        const errorMessage = result.message || result.error || "Connection failed."
        setConnectionState({
          status: "error",
          error: errorMessage,
        })
      }

    } catch (error: unknown) {
      console.error("Connection error:", error)
      let errorMessage = "Connection failed."

      if (error instanceof Error) {
        if (error.name === "TypeError" && error.message.includes("fetch")) {
          errorMessage = "Unable to connect to the server."
        } else {
          errorMessage = error.message
        }
      }

      setConnectionState({
        status: "error",
        error: errorMessage,
      })
    }
  }, [fetchSavedConnections, saveConnectionForUser, validateConnectionData])

  /**
   * Resets connection state
   */
  const resetConnection = useCallback(() => {
    setConnectionState({ status: "idle" })
    setValidationErrors([])
    setSqliteFileInfo(null)
    setCurrentConnectionData(null)
    setConnectionPassword("") // Clear stored password
    setDatabaseTables([])
    setTableData({})
    setConnectionToken(null)
    setRefreshToken(null)
  }, [])

  /**
   * Refresh session using refresh token
   */
  const refreshSession = useCallback(async (): Promise<string | null> => {
    if (!refreshToken) return null

    try {
      console.debug("🔄 Attempting to refresh session...")
      const response = await fetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.REFRESH}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken })
      })

      if (response.ok) {
        const data = await response.json()
        const newAccessToken = data.access_token
        const newRefreshToken = data.refresh_token

        console.debug("✅ Session refreshed successfully")
        setConnectionToken(newAccessToken)
        if (newRefreshToken) setRefreshToken(newRefreshToken)
        return newAccessToken
      } else {
        console.warn("Refresh failed with status:", response.status)
      }
    } catch (error) {
      console.error("Token refresh error:", error)
    }

    // Refresh failed
    setConnectionState({ status: "error", error: "Session expired. Please reconnect." })
    setConnectionToken(null)
    setRefreshToken(null)
    return null
  }, [refreshToken])

  /**
   * Authenticated fetch wrapper with auto-refresh
   */
  const authenticatedFetch = useCallback(async (url: string, options: RequestInit = {}): Promise<Response> => {
    // Use current token from state
    const currentToken = connectionToken

    const makeRequest = async (token: string | null) => {
      const headers = {
        ...options.headers,
        ...(token ? { "Authorization": `Bearer ${token}` } : {})
      }
      return fetch(url, { ...options, headers })
    }

    let response = await makeRequest(currentToken)

    if (response.status === 401 && refreshToken) {
      console.debug("⚠️ 401 Unauthorized, attempting token refresh...")
      const newToken = await refreshSession()
      if (newToken) {
        console.debug("🔄 Retrying request with new token...")
        response = await makeRequest(newToken)
      }
    }

    return response
  }, [connectionToken, refreshToken, refreshSession])

  /**
   * Gets validation error for a specific field
   * @param field - Field name
   * @returns Error message or undefined
   */
  const getFieldError = useCallback(
    (field: string): string | undefined => {
      return validationErrors.find((error) => error.field === field)?.message
    },
    [validationErrors]
  )

  /**
   * Validates SQLite file without testing connection
   * @param file - SQLite database file
   * @returns Promise that resolves with validation result
   */
  const validateSQLiteFile = useCallback(async (file: File): Promise<SQLiteFileInfo | null> => {
    try {
      const formData = new FormData()
      formData.append("file", file)

      const response = await fetch(`${API_BASE_URL}/api/v1/connection/validate-sqlite-file`, {
        method: "POST",
        body: formData,
      })

      const result = await response.json()

      if (response.ok && result.success) {
        const fileInfo: SQLiteFileInfo = {
          filename: result.data.filename,
          fileSize: result.data.file_size,
          validation: result.data.validation
        }
        setSqliteFileInfo(fileInfo)
        // Clear any existing validation errors for sqliteFile when validation succeeds
        setValidationErrors((prev: ValidationError[]) => prev.filter((error: ValidationError) => error.field !== "sqliteFile"))
        return fileInfo
      } else {
        const fileInfo: SQLiteFileInfo = {
          filename: file.name,
          fileSize: file.size,
          validation: {
            valid: false,
            error: result.message || "Validation failed",
            error_code: result.error_code || "VALIDATION_ERROR"
          }
        }
        setSqliteFileInfo(fileInfo)
        // Clear any existing validation errors for sqliteFile when validation fails
        setValidationErrors((prev: ValidationError[]) => prev.filter((error: ValidationError) => error.field !== "sqliteFile"))
        return fileInfo
      }
    } catch (error: unknown) {
      // Log error for debugging purposes
      console.error("Failed to validate SQLite file:", error instanceof Error ? error.message : "Unknown error")

      const fileInfo: SQLiteFileInfo = {
        filename: file.name,
        fileSize: file.size,
        validation: {
          valid: false,
          error: "Failed to validate file",
          error_code: "NETWORK_ERROR"
        }
      }
      setSqliteFileInfo(fileInfo)
      // Clear any existing validation errors for sqliteFile when network error occurs
      setValidationErrors((prev: ValidationError[]) => prev.filter((error: ValidationError) => error.field !== "sqliteFile"))
      return fileInfo
    }
  }, [])

  /**
   * Fetches database tables from the connected database
   * @param data - Connection form data
   * @returns Promise<DatabaseTable[]> - List of database tables
   */
  const fetchDatabaseTables = useCallback(async (data: ConnectionFormData): Promise<DatabaseTable[]> => {
    // Ensure we have a token (should be set by connectToDatabase)
    if (!connectionToken) {
      console.error("Cannot fetch tables: No authentication token")
      return []
    }

    setTablesLoading(true)

    try {
      // UNIFIED REQUEST CONSTRUCTION
      const formData = new FormData()

      // Handle SQLite connection - file only
      if (data.channel === "sqlite" && data.sqliteFile) {
        formData.append("file", data.sqliteFile)
      }

      // We no longer send the 'request' payload with credentials
      // The token handles it

      const response = await authenticatedFetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.CONNECTION.TABLES}`, {
        method: "POST",
        body: data.channel === "sqlite" ? formData : undefined,
      })

      const result = await response.json()

      if (response.ok && result.success) {
        const tables: DatabaseTable[] = result.data.tables || []
        setDatabaseTables(tables)
        return tables
      } else {
        throw new Error(result.message || "Failed to fetch tables")
      }
    } catch (error: unknown) {
      console.error("Error fetching database tables:", error)
      setDatabaseTables([])
      return []
    } finally {
      setTablesLoading(false)
    }
  }, [connectionToken, authenticatedFetch])

  const fetchTableData = useCallback(async (data: ConnectionFormData, tableName: string, page: number = 1, limit: number = 10): Promise<any[]> => {
    // Validate tableName parameter
    if (!tableName || tableName.trim() === "") {
      console.error("Table name is required but was empty or undefined")
      throw new Error("Table name is required")
    }

    if (!connectionToken) {
      console.error("Cannot fetch table data: No authentication token")
      return []
    }

    setTableDataLoading((prev: Record<string, boolean>) => ({ ...prev, [tableName]: true }))

    try {
      // UNIFIED REQUEST CONSTRUCTION
      const formData = new FormData()

      // Handle SQLite connection - file only
      if (data.channel === "sqlite" && data.sqliteFile) {
        formData.append("file", data.sqliteFile)
      }

      // No request payload needed

      // Append params
      formData.append("table_name", tableName)
      formData.append("page", page.toString())
      formData.append("limit", limit.toString())

      // Use unified data endpoint (POST)
      const response = await authenticatedFetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.CONNECTION.DATA}`, {
        method: "POST",
        body: formData, // Data endpoint ALWAYS needs parameters (table_name, page, etc) in body
      })

      const result = await response.json()

      if (response.ok && result.success) {
        // Both SQLite and other databases use the same response format
        const tableData: any[] = result.data.data || []
        const paginationInfo: any = result.data.pagination || {
          page: 1,
          limit: 10,
          total_rows: 0,
          total_pages: 0,
          has_next: false,
          has_previous: false
        }

        // Replace data for the current page
        setTableData((prev: Record<string, any[]>) => ({ ...prev, [tableName]: tableData }))
        setTablePagination((prev: Record<string, { page: number; limit: number; total_rows: number; total_pages: number; has_next: boolean; has_previous: boolean }>) => ({ ...prev, [tableName]: paginationInfo }))
        return tableData
      } else {
        throw new Error(result.message || "Failed to fetch table data")
      }
    } catch (error: unknown) {
      console.error("Error fetching table data:", error)
      setTableData((prev: Record<string, any[]>) => ({ ...prev, [tableName]: [] }))
      return []
    } finally {
      setTableDataLoading((prev: Record<string, boolean>) => ({ ...prev, [tableName]: false }))
    }
  }, [connectionToken, authenticatedFetch])

  /**
   * Fetches table schema information from the connected database
   * @param data - Connection form data
   * @param tableName - Name of the table to fetch schema for
   * @returns Promise<any[]> - List of column schema information
   */
  const fetchTableSchema = useCallback(async (data: ConnectionFormData, tableName: string): Promise<any[]> => {
    if (!connectionToken) {
      console.error("Cannot fetch schema: No authentication token")
      return []
    }

    setTableSchemaLoading((prev: Record<string, boolean>) => ({ ...prev, [tableName]: true }))

    try {
      // UNIFIED REQUEST CONSTRUCTION
      const formData = new FormData()

      // Handle SQLite connection - file only
      if (data.channel === "sqlite" && data.sqliteFile) {
        formData.append("file", data.sqliteFile)
      }

      // No request payload

      // Append request payload as JSON string and table_name
      formData.append("table_name", tableName)

      // Use unified schema endpoint
      const response = await authenticatedFetch(`${API_BASE_URL}${API_CONFIG.ENDPOINTS.CONNECTION.SCHEMA}`, {
        method: "POST",
        body: formData, // Schema endpoint ALWAYS needs parameters (table_name) in body
      })

      const result = await response.json()

      if (response.ok && result.success) {
        const schema = result.data.schema || []
        setTableSchema((prev: Record<string, any[]>) => ({ ...prev, [tableName]: schema }))
        return schema
      } else {
        throw new Error(result.message || "Failed to fetch table schema")
      }
    } catch (error: unknown) {
      console.error("Error fetching table schema:", error)
      setTableSchema((prev: Record<string, any[]>) => ({ ...prev, [tableName]: [] }))
      return []
    } finally {
      setTableSchemaLoading((prev: Record<string, boolean>) => ({ ...prev, [tableName]: false }))
    }
  }, [connectionToken, authenticatedFetch])

  return {
    connectionState,
    validationErrors,
    sqliteFileInfo,
    databaseTables,
    tablesLoading,
    tableData,
    tableDataLoading,
    tableSchema,
    tableSchemaLoading,
    tablePagination,
    currentConnectionData,
    connectionPassword,
    savedConnections,
    savedConnectionsLoading,
    connectToDatabase,
    resetConnection,
    getFieldError,
    validateConnectionData,
    validateSQLiteFile,
    fetchDatabaseTables,
    fetchTableData,
    fetchTableSchema,
    connectionToken,
    sessionRestored,
    fetchSavedConnections,
    getSavedConnection,
    deleteSavedConnection,
    markSavedConnectionUsed,
  }
}
