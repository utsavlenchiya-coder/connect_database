"use client"

import type React from "react"
import { useState, useEffect } from "react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { cn } from "@/lib/utils"
import { useAuthContext } from "@/contexts/AuthContext"
import { useDatabaseConnectionContext } from "@/contexts/DatabaseConnectionContext"
import { Database, Server, User, Lock, X, Eye, EyeOff, CheckCircle, AlertCircle, Upload, File, FileText, Clock3, PlugZap, Trash2 } from "lucide-react"
import { API_CONFIG } from "@/config/api"

import type { ConnectionFormData, SavedConnectionSummary, SQLiteFileInfo } from "@/types"

// API Configuration
const API_BASE_URL = API_CONFIG.BASE_URL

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
 * Helper component for SQLite file upload section
 */
interface SQLiteFileUploadProps {
  readonly file: File | null
  readonly fileInfo: SQLiteFileInfo | null
  readonly error: string | undefined
  readonly onFileUpload: (event: React.ChangeEvent<HTMLInputElement>) => Promise<void>
  readonly getFieldError: (field: string) => string | undefined
}

function SQLiteFileUploadSection({ file, fileInfo, error, onFileUpload, getFieldError }: SQLiteFileUploadProps) {
  return (
    <div className="space-y-3">
      <Label htmlFor="sqliteFile" className="text-sm font-medium flex items-center gap-2">
        <Upload className="w-4 h-4" />
        SQLite Database File
      </Label>
      <div className="relative">
        <input
          id="sqliteFile"
          type="file"
          accept=".db,.sqlite,.sqlite3"
          onChange={onFileUpload}
          className="hidden"
        />
        <label
          htmlFor="sqliteFile"
          className={cn(
            "flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-lg cursor-pointer",
            "bg-white/50 dark:bg-white/5 border-white/20 hover:border-white/30",
            "transition-all duration-200 hover:bg-white/70 dark:hover:bg-white/10",
            error && "border-red-500"
          )}
        >
          <div className="flex flex-col items-center justify-center pt-5 pb-6">
            <Upload className="w-8 h-8 mb-4 text-muted-foreground" />
            <p className="mb-2 text-sm text-muted-foreground">
              <span className="font-semibold">Click to upload</span> SQLite database file
            </p>
            <p className="text-xs text-muted-foreground">
              .db, .sqlite, .sqlite3 files only
            </p>
          </div>
        </label>
      </div>
      
      {file && (
        <div className="p-3 bg-white/20 dark:bg-white/5 rounded-lg border border-white/10">
          <div className="flex items-center gap-2 text-sm">
            <File className="w-4 h-4 text-green-500" />
            <span className="font-medium">{file.name}</span>
            <span className="text-muted-foreground">
              ({(file.size / 1024).toFixed(1)} KB)
            </span>
          </div>
          
          {fileInfo && (
            <div className="mt-2 text-xs">
              {fileInfo.validation.valid ? (
                <div className="flex items-center gap-1 text-green-600 dark:text-green-400">
                  <CheckCircle className="w-3 h-3" />
                  Valid SQLite database
                  {fileInfo.validation.version && (
                    <span>(v{fileInfo.validation.version})</span>
                  )}
                  {fileInfo.validation.table_count !== undefined && (
                    <span>- {fileInfo.validation.table_count} tables</span>
                  )}
                </div>
              ) : (
                <div className="flex items-center gap-1 text-red-600 dark:text-red-400">
                  <AlertCircle className="w-3 h-3" />
                  {fileInfo.validation.error}
                </div>
              )}
            </div>
          )}
        </div>
      )}
      
      <FieldError error={getFieldError("sqliteFile")} />
    </div>
  )
}

/**
 * Helper component for connection status messages
 */
interface ConnectionStatusProps {
  readonly status: "idle" | "connecting" | "success" | "error"
  readonly message?: string
  readonly error?: string
}

function ConnectionStatus({ status, message, error }: ConnectionStatusProps) {
  if (status === "connecting") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-blue-600 dark:text-blue-400 animate-pulse">
        <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
        Connecting to database...
      </div>
    )
  }
  
  if (status === "success") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-green-600 dark:text-green-400 animate-fade-in">
        <CheckCircle className="w-4 h-4" />
        {message || "Connection established successfully!"}
      </div>
    )
  }
  
  if (status === "error") {
    return (
      <div className="flex items-center justify-center gap-2 text-sm text-red-600 dark:text-red-400 animate-fade-in">
        <AlertCircle className="w-4 h-4" />
        {error || "Connection failed. Please try again."}
      </div>
    )
  }
  
  return null
}

/**
 * DatabaseConnectionCard Component
 * 
 * A modern, accessible database connection form with enhanced UI design.
 * Features:
 * - Glass morphism design with backdrop blur
 * - Smooth animations and transitions
 * - Password visibility toggle
 * - Form validation states
 * - Responsive design
 * - Accessibility features
 * - Production-ready error handling
 */
interface DatabaseConnectionCardProps {
  onConnectionSuccess?: () => void
  onBackToLogin?: () => void
}

export function DatabaseConnectionCard({ onConnectionSuccess, onBackToLogin }: DatabaseConnectionCardProps = {}) {
  const { isAuthenticated } = useAuthContext()
  const [formData, setFormData] = useState<ConnectionFormData>({
    channel: "",
    host: "",
    port: "",
    username: "",
    password: "",
    database: "",
    sqliteFile: null,
    certificatePath: "",
  })
  const [showPassword, setShowPassword] = useState(false)
  const [defaultParams, setDefaultParams] = useState<Record<string, any>>({})
  const [isApplyingSavedConnection, setIsApplyingSavedConnection] = useState<string | null>(null)
  const [savedConnectionError, setSavedConnectionError] = useState<string | null>(null)

  const {
    connectionState,
    connectToDatabase,
    resetConnection,
    getFieldError,
    sqliteFileInfo,
    validateSQLiteFile,
    savedConnections,
    savedConnectionsLoading,
    fetchSavedConnections,
    getSavedConnection,
    deleteSavedConnection,
    markSavedConnectionUsed,
  } = useDatabaseConnectionContext()

  // Fetch default connection parameters on component mount
  useEffect(() => {
    const fetchDefaultParams = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/connection/defaults`)
        const result = await response.json()
        if (result.success && result.data && result.data.defaults) {
          setDefaultParams(result.data.defaults)
        }
      } catch (error) {
        // Failed to fetch default parameters
      }
    }
    
    fetchDefaultParams()
  }, [])

  useEffect(() => {
    if (!isAuthenticated) {
      return
    }

    fetchSavedConnections().catch(() => {
      setSavedConnectionError("Unable to load your previous database connections.")
    })
  }, [fetchSavedConnections, isAuthenticated])

  // Watch for successful connection and trigger callback
  useEffect(() => {
    if (connectionState.status === "success" && onConnectionSuccess) {
      onConnectionSuccess()
    }
  }, [connectionState.status, onConnectionSuccess])

  /**
   * Handles form submission with connection simulation
   * @param e - Form event
   */
  function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    connectToDatabase(formData)
  }

  /**
   * Handles close button click
   */
  function handleClose() {
    resetConnection()
    // Reset form data
    setFormData({
      channel: "",
      host: "",
      port: "",
      username: "",
      password: "",
      database: "",
      sqliteFile: null,
      certificatePath: "",
    })
    // In a real app, this would close a dialog or navigate away
  }

  /**
   * Updates form data for a specific field
   * @param field - Field name
   * @param value - New value
   */
  function updateFormData(field: keyof ConnectionFormData, value: string | File | null) {
    setFormData(prev => ({ ...prev, [field]: value }))
  }

  async function applySavedConnection(savedConnection: SavedConnectionSummary, shouldConnect: boolean) {
    setIsApplyingSavedConnection(savedConnection.id)
    setSavedConnectionError(null)

    try {
      const savedConnectionDetail = await getSavedConnection(savedConnection.id)
      if (!savedConnectionDetail) {
        throw new Error("Saved connection details could not be loaded.")
      }

      const nextFormData: ConnectionFormData = {
        channel: savedConnectionDetail.database_type,
        host: savedConnectionDetail.host,
        port: savedConnectionDetail.port ? String(savedConnectionDetail.port) : "",
        username: savedConnectionDetail.username ?? "",
        password: savedConnectionDetail.password ?? "",
        database: savedConnectionDetail.database ?? "",
        sqliteFile: null,
        ssl: savedConnectionDetail.ssl,
        certificatePath: savedConnectionDetail.certificate_path ?? "",
      }

      setFormData(nextFormData)
      await markSavedConnectionUsed(savedConnection.id)
      await fetchSavedConnections()

      if (shouldConnect) {
        await connectToDatabase(nextFormData)
      }
    } catch (error) {
      setSavedConnectionError(error instanceof Error ? error.message : "Unable to reuse that database connection.")
    } finally {
      setIsApplyingSavedConnection(null)
    }
  }

  async function handleDeleteSavedConnection(connectionId: string) {
    try {
      setSavedConnectionError(null)
      await deleteSavedConnection(connectionId)
    } catch (error) {
      setSavedConnectionError(error instanceof Error ? error.message : "Unable to remove saved connection.")
    }
  }

  /**
   * Handles database type selection and populates form with default values
   * @param databaseType - Selected database type
   */
  function handleDatabaseTypeChange(databaseType: string) {
    // Get default parameters for the selected database type
    const defaults = defaultParams[databaseType] || {}
    
    // Update form data with default values
    setFormData(prev => ({
      ...prev,
      channel: databaseType,
      host: defaults.host || "",
      port: defaults.port?.toString() || "",
      username: defaults.username || "",
      password: defaults.password || "",
      database: defaults.database || "",
      certificatePath: defaults.certificate_path || "",
    }))
  }

  /**
   * Handles SQLite file upload
   * @param event - File input change event
   */
  async function handleSQLiteFileUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file) {
      updateFormData("sqliteFile", file)
      // Validate the file
      await validateSQLiteFile(file)
    }
  }

  /**
   * Gets default port placeholder for database type
   */
  function getPortPlaceholder(channel: string): string {
    const portMap: Record<string, string> = {
      postgresql: "5432",
      mysql: "3306",
      elasticsearch: "9200"
    }
    return portMap[channel] || "5432"
  }

  return (
    <div className="relative">
      <section
        className={cn(
          "relative glass-effect w-full max-w-md rounded-2xl shadow-2xl",
          "p-6 sm:p-8 animate-fade-in",
          "border border-white/20 dark:border-slate-700/60 dark:bg-slate-950/82 dark:shadow-[0_30px_100px_rgba(2,6,23,0.78)]"
        )}
        role="dialog"
        aria-labelledby="db-connection-title"
        aria-describedby="db-connection-description"
      >
        {/* Header with logo and close button */}
        <header className="mb-6 flex items-center justify-between">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white shadow-lg shadow-blue-500/30 dark:bg-cyan-500 dark:text-slate-950 dark:shadow-cyan-500/20">
            <Database className="w-5 h-5" />
          </div>
          
          <div className="text-center flex-1">
            <span className="text-2xl font-bold text-blue-600 dark:text-cyan-300">
              AskYourDB
            </span>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              type="button"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 transition-colors duration-200 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
              aria-label="Reset"
              onClick={handleClose}
              title="Reset form"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Title and description */}
        <div className="text-center space-y-2 mb-8">
          <h1 id="db-connection-title" className="font-semibold text-xl text-slate-950 dark:text-slate-100">
            Database Connection
          </h1>
          <p id="db-connection-description" className="text-sm leading-relaxed text-slate-600 dark:text-slate-300">
            Connect AskYourDB to your database and start exploring tables, generating queries, and managing data with confidence.
          </p>
        </div>

        {isAuthenticated && (
          <div className="mb-6 rounded-2xl border border-slate-200 bg-slate-50/90 p-4 dark:border-slate-800 dark:bg-slate-900/70">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
              <Clock3 className="h-4 w-4 text-blue-600 dark:text-cyan-300" />
              Previous databases
            </div>
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
              Reuse a recent connection or load it into the form with one click.
            </p>

            {savedConnectionError && (
              <p className="mt-3 text-xs text-red-600 dark:text-red-400">{savedConnectionError}</p>
            )}

            <div className="mt-3 space-y-2">
              {savedConnectionsLoading ? (
                <div className="rounded-xl border border-dashed border-slate-300 px-3 py-4 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  Loading your saved connections...
                </div>
              ) : savedConnections.length > 0 ? (
                savedConnections.slice(0, 5).map((savedConnection) => (
                  <div
                    key={savedConnection.id}
                    className="rounded-xl border border-slate-200 bg-white/90 p-3 dark:border-slate-800 dark:bg-slate-950/80"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                          {savedConnection.name}
                        </p>
                        <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                          {savedConnection.database_type} • {savedConnection.host}:{savedConnection.port}
                          {savedConnection.database ? ` • ${savedConnection.database}` : ""}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleDeleteSavedConnection(savedConnection.id)}
                        className="rounded-md p-1 text-slate-400 transition-colors hover:bg-slate-100 hover:text-red-600 dark:hover:bg-slate-800 dark:hover:text-red-400"
                        aria-label={`Delete ${savedConnection.name}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <div className="mt-3 flex gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        className="flex-1"
                        disabled={isApplyingSavedConnection === savedConnection.id || connectionState.status === "connecting"}
                        onClick={() => applySavedConnection(savedConnection, false)}
                      >
                        Load
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        className="flex-1"
                        disabled={isApplyingSavedConnection === savedConnection.id || connectionState.status === "connecting"}
                        onClick={() => applySavedConnection(savedConnection, true)}
                      >
                        <PlugZap className="mr-2 h-4 w-4" />
                        Quick connect
                      </Button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="rounded-xl border border-dashed border-slate-300 px-3 py-4 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  Your successful non-SQLite connections will appear here for easy reuse.
                </div>
              )}
            </div>
          </div>
        )}

        <form onSubmit={onSubmit} className="space-y-6">
          {/* Connection Channel Selection */}
          <div className="space-y-3">
            <Label htmlFor="channel" className="text-sm font-medium flex items-center gap-2">
              <Server className="w-4 h-4" />
              Connection Channel
            </Label>
            <Select value={formData.channel} onValueChange={handleDatabaseTypeChange}>
              <SelectTrigger 
                id="channel" 
                className={cn(
                  "h-12 border-slate-300 bg-white text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                  getFieldError("channel") && "border-red-500 focus:border-red-500"
                )}
              >
                <SelectValue placeholder="Select database type" />
              </SelectTrigger>
              <SelectContent className="glass-effect border-slate-300 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100">
                <SelectItem value="postgresql" className="hover:bg-slate-100 dark:hover:bg-slate-900">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-blue-500"></div>
                    PostgreSQL
                  </div>
                </SelectItem>
                <SelectItem value="mysql" className="hover:bg-slate-100 dark:hover:bg-slate-900">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-orange-500"></div>
                    MySQL
                  </div>
                </SelectItem>
                <SelectItem value="sqlite" className="hover:bg-slate-100 dark:hover:bg-slate-900">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-green-500"></div>
                    SQLite
                  </div>
                </SelectItem>
                <SelectItem value="neo4j" className="hover:bg-slate-100 dark:hover:bg-slate-900">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-cyan-500"></div>
                    Neo4j
                  </div>
                </SelectItem>
                <SelectItem value="elasticsearch" className="hover:bg-slate-100 dark:hover:bg-slate-900">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-yellow-500"></div>
                    Elasticsearch
                  </div>
                </SelectItem>
              </SelectContent>
            </Select>
            <FieldError error={getFieldError("channel")} />
          </div>

          {/* SQLite File Upload */}
          {formData.channel === "sqlite" && (
            <SQLiteFileUploadSection
              file={formData.sqliteFile ?? null}
              fileInfo={sqliteFileInfo ?? null}
              error={getFieldError("sqliteFile")}
              onFileUpload={handleSQLiteFileUpload}
              getFieldError={getFieldError}
            />
          )}

          {/* Connection Details Grid - Hidden for SQLite */}
          {formData.channel !== "sqlite" && (
            <div className="space-y-4">
              {/* First Row: Host and Database Name (or Certificate Path for Elasticsearch) */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Host Input */}
                <div className="space-y-3">
                  <Label htmlFor="host" className="text-sm font-medium">Host Address</Label>
                  <div className="relative">
                    <Input
                      id="host"
                      type="text"
                      value={formData.host}
                      onChange={(e) => updateFormData("host", e.target.value)}
                      className={cn(
                        "h-12 border-slate-300 bg-white pl-10 text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                        getFieldError("host") && "border-red-500 focus:border-red-500"
                      )}
                      placeholder={formData.channel === "neo4j" ? "neo4j://localhost:7687 or e0f2920e.databases.neo4j.io" : "localhost"}
                      autoComplete="off"
                    />
                    <Server className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-slate-400 dark:text-slate-500" />
                  </div>
                  <FieldError error={getFieldError("host")} />
                </div>

                {/* Database Name Input (Hidden for Elasticsearch) */}
                {formData.channel !== "elasticsearch" && (
                  <div className="space-y-3">
                    <Label htmlFor="database" className="text-sm font-medium flex items-center gap-2">
                      <Database className="w-4 h-4" />
                      Database Name {formData.channel === "neo4j" && <span className="text-xs text-muted-foreground font-normal">(optional)</span>}
                    </Label>
                    <Input
                      id="database"
                      type="text"
                      value={formData.database}
                      onChange={(e) => updateFormData("database", e.target.value)}
                      className={cn(
                        "h-12 border-slate-300 bg-white text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                        getFieldError("database") && "border-red-500 focus:border-red-500"
                      )}
                      placeholder="Enter database name"
                      autoComplete="off"
                    />
                    <FieldError error={getFieldError("database")} />
                  </div>
                )}

                {/* Certificate Path Input (For Elasticsearch) */}
                {formData.channel === "elasticsearch" && (
                  <div className="space-y-3">
                    <Label htmlFor="certificatePath" className="text-sm font-medium flex items-center gap-2">
                      <FileText className="w-4 h-4" />
                      Certificate Path <span className="text-xs text-gray-900 dark:text-white font-bold">(required for local login)</span>
                    </Label>
                    <Input
                      id="certificatePath"
                      type="text"
                      value={formData.certificatePath || ""}
                      onChange={(e) => updateFormData("certificatePath", e.target.value)}
                      className={cn(
                        "h-12 border-slate-300 bg-white text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                        getFieldError("certificatePath") && "border-red-500 focus:border-red-500"
                      )}
                      placeholder="/path/to/http_ca.crt (e.g., /home/user/elasticsearch/config/certs/http_ca.crt)"
                      autoComplete="off"
                    />
                    <FieldError error={getFieldError("certificatePath")} />
                  </div>
                )}
              </div>

              {/* Second Row: Username and Password */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Username Input */}
                <div className="space-y-3">
                  <Label htmlFor="username" className="text-sm font-medium flex items-center gap-2">
                    <User className="w-4 h-4" />
                    Username
                  </Label>
                  <Input
                    id="username"
                    type="text"
                    value={formData.username}
                    onChange={(e) => updateFormData("username", e.target.value)}
                    className={cn(
                      "h-12 border-slate-300 bg-white text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                      getFieldError("username") && "border-red-500 focus:border-red-500"
                    )}
                    placeholder="Enter your username"
                    autoComplete="username"
                  />
                  <FieldError error={getFieldError("username")} />
                </div>

                {/* Password Input */}
                <div className="space-y-3">
                  <Label htmlFor="password" className="text-sm font-medium flex items-center gap-2">
                    <Lock className="w-4 h-4" />
                    Password
                  </Label>
                  <div className="relative">
                    <Input
                      id="password"
                      type={showPassword ? "text" : "password"}
                      value={formData.password}
                      onChange={(e) => updateFormData("password", e.target.value)}
                      className={cn(
                        "h-12 border-slate-300 bg-white pr-10 text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                        getFieldError("password") && "border-red-500 focus:border-red-500"
                      )}
                      placeholder="Enter your password"
                      autoComplete="current-password"
                    />
                    <button
                      type="button"
                      className="absolute right-3 top-1/2 transform -translate-y-1/2 text-slate-400 transition-colors duration-200 hover:text-slate-700 dark:text-slate-500 dark:hover:text-slate-200"
                      onClick={() => setShowPassword(!showPassword)}
                      aria-label={showPassword ? "Hide password" : "Show password"}
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  <FieldError error={getFieldError("password")} />
                </div>
              </div>

              {/* Third Row: Port (Hidden for Neo4j) */}
              {formData.channel !== "neo4j" && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Port Input */}
                  <div className="space-y-3">
                    <Label htmlFor="port" className="text-sm font-medium">Port</Label>
                    <Input
                      id="port"
                      type="number"
                      value={formData.port}
                      onChange={(e) => updateFormData("port", e.target.value)}
                      className={cn(
                        "h-12 border-slate-300 bg-white text-slate-900 hover:border-slate-400 transition-all duration-200 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-cyan-400/60",
                        getFieldError("port") && "border-red-500 focus:border-red-500"
                      )}
                      placeholder={getPortPlaceholder(formData.channel)}
                      autoComplete="off"
                      min="1"
                      max="65535"
                    />
                    <FieldError error={getFieldError("port")} />
                  </div>
                  
                  {/* Empty div for spacing */}
                  <div></div>
                </div>
              )}
            </div>
          )}

          {/* Connection Status */}
          <ConnectionStatus
            status={connectionState.status}
            message={connectionState.message}
            error={connectionState.error}
          />

          {/* Connect Button */}
          <Button 
            type="submit" 
            variant="gradient"
            size="lg"
            className="h-12 w-full bg-blue-600 text-base font-semibold text-white shadow-lg transition-all duration-200 hover:scale-[1.02] hover:bg-blue-700 hover:shadow-xl dark:bg-cyan-500 dark:text-slate-950 dark:hover:bg-cyan-400"
            disabled={connectionState.status === "connecting"}
          >
            {connectionState.status === "connecting" ? (
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                Connecting...
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4" />
                Connect to Database
              </div>
            )}
          </Button>
        </form>

        <div className="mt-6 flex items-center justify-between border-t border-slate-200 pt-4 dark:border-slate-800">
          <p className="text-center text-xs text-slate-500 dark:text-slate-400">
            Secure connection with end-to-end encryption
          </p>
          <div className="text-right">
            <Link
              href="/login"
              onClick={onBackToLogin}
              className="text-xs font-medium text-blue-600 transition hover:text-blue-700 dark:text-cyan-300 dark:hover:text-cyan-200"
            >
              Back to login
            </Link>
          </div>
        </div>
      </section>
    </div>
  )
}
