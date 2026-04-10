"use client"
import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card } from "@/components/ui/card"
import { Loader2, Database, PlayCircle, AlertCircle, CheckCircle2 } from "lucide-react"
import { useDatabaseConnectionContext } from "@/contexts/DatabaseConnectionContext"
import { useModelConfigurationContext } from "@/contexts/ModelConfigurationContext"
import { API_CONFIG } from "@/config/api"
import { RelationshipExplanationDisplay } from "@/components/relationship-explanation-display"
import type { RelationshipExplanationResponse } from "@/types"

const API_BASE_URL = API_CONFIG.BASE_URL

// Helper: Build connection params from context or env vars
function buildConnectionParams(currentConnectionData: any, connectionPassword: string, connectionState: any) {
  if (currentConnectionData && connectionState?.status === "success") {
    return {
      database_type: currentConnectionData.channel,
      host: currentConnectionData.host,
      port: parseInt(currentConnectionData.port) || 5432,
      username: currentConnectionData.username,
      password: connectionPassword || "",
      database: currentConnectionData.database || "",
      ssl: currentConnectionData.ssl,
      timeout: 5,
      ...(currentConnectionData.channel === "elasticsearch" && currentConnectionData.certificatePath && {
        certificate_path: currentConnectionData.certificatePath
      })
    }
  }

  // Fallback when no connection active
  return {
    database_type: "postgresql",
    host: process.env.NEXT_PUBLIC_DB_HOST || "ep-curly-bird-adg6e01y-pooler.c-2.us-east-1.aws.neon.tech",
    port: Number.parseInt(process.env.NEXT_PUBLIC_DB_PORT || "5432", 10),
    username: process.env.NEXT_PUBLIC_DB_USER || "neondb_owner",
    password: process.env.NEXT_PUBLIC_DB_PASSWORD || "npg_Stf6IYV2iKXT",
    database: process.env.NEXT_PUBLIC_DB_NAME || "neondb",
  }
}

// Helper: Process API response and update state
function processQueryResponse(
  data: any,
  setResult: (r: any) => void,
  setGeneratedQuery: (q: string | null) => void,
  setIsSafetyBlocked: (b: boolean) => void,
  setError: (e: string | null) => void,
  setIsRelationshipExplanation: (b: boolean) => void
) {
  if (data.success) {
    setResult(data.data)

    // Check if this is a relationship explanation response
    if (data.data.intent === "relationship_explanation") {
      setIsRelationshipExplanation(true)
      setIsSafetyBlocked(false)
      setError(null)
      return
    }

    setIsRelationshipExplanation(false)

    if (data.data.safety_warning || data.data.execution_blocked) {
      setGeneratedQuery(data.data.generated_query)
      setIsSafetyBlocked(true)
      setError(data.data.warning_message)
    } else {
      setIsSafetyBlocked(false)
      setError(null)
    }
  } else if (data.error_code === "SAFETY_RESTRICTION") {
    setError(`⚠️ Safety Warning: ${data.message}`)
    setIsSafetyBlocked(true)
    setIsRelationshipExplanation(false)
  } else {
    setError(data.message || "Failed to generate and execute query")
    setIsSafetyBlocked(false)
    setIsRelationshipExplanation(false)
  }
}

export default function QueryGeneratorPage() {
  const [question, setQuestion] = useState("")
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)
  const [generatedQuery, setGeneratedQuery] = useState<string | null>(null)
  const [isSafetyBlocked, setIsSafetyBlocked] = useState(false)
  const [isRelationshipExplanation, setIsRelationshipExplanation] = useState(false)

  // Get actual connection data from context
  const { currentConnectionData, connectionPassword, connectionState } = useDatabaseConnectionContext()
  const { modelConfig, isConfigured } = useModelConfigurationContext()

  // Build connection params (extracted to reduce complexity)
  const connectionParams = buildConnectionParams(
    currentConnectionData,
    connectionPassword,
    connectionState
  )

  const handleGenerateAndExecute = async () => {
    if (!question.trim()) {
      setError("Please enter a question")
      return
    }

    setLoading(true)
    setError(null)
    setResult(null)
    setGeneratedQuery(null)
    setIsSafetyBlocked(false)
    setIsRelationshipExplanation(false)

    // Performance timing
    const startTime = performance.now()
    console.log("🚀 Starting query generation...")
    console.log("📋 Connection:", connectionParams.host, connectionParams.database)

    try {

      // Build request body with optional model_config
      const requestBody: any = {
        connection: connectionParams,
        question: question,
        limit: 100,
      }

      // Add model_config if configured
      if (isConfigured && modelConfig.provider && modelConfig.modelName && modelConfig.apiKey) {
        requestBody.model_config = {
          provider: modelConfig.provider,
          model_name: modelConfig.modelName,
          api_key: modelConfig.apiKey
        }
      }

      const headers: any = {
        "Content-Type": "application/json",
      }

      // Add AI Token if configured
      if (modelConfig && modelConfig.apiKey) {
        headers["X-AI-Token"] = modelConfig.apiKey

        // Remove model_config from body entirely to avoid validation errors
        // Backend reconstructs it from token
        if (requestBody.model_config) {
          delete requestBody.model_config
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/v1/query-generation/generate-and-execute`, {
        method: "POST",
        headers,
        body: JSON.stringify(requestBody),
      })

      const data = await response.json()

      // Log performance
      const endTime = performance.now()
      const duration = ((endTime - startTime) / 1000).toFixed(2)
      console.log(`⏱️ Query generation completed in ${duration}s`)

      // Process response (extracted to reduce complexity)
      processQueryResponse(data, setResult, setGeneratedQuery, setIsSafetyBlocked, setError, setIsRelationshipExplanation)
    } catch (err: any) {
      setError(err.message || "An error occurred")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900 p-4 sm:p-8">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="text-center space-y-2">
          <div className="flex items-center justify-center gap-2">
            <Database className="w-8 h-8 text-blue-600" />
            <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              SQL Query Generator
            </h1>
          </div>
          <p className="text-muted-foreground">
            Ask a question in natural language and get SQL queries with results
          </p>
        </div>

        {/* Connection Info */}
        {currentConnectionData && connectionState?.status === "success" ? (
          <Card className="p-4 bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-800">
            <div className="flex items-center gap-2 text-sm text-green-700 dark:text-green-300">
              <CheckCircle2 className="w-4 h-4" />
              <span className="font-medium">Connected to:</span>
              <span>
                {connectionParams.database_type.toUpperCase()} - {connectionParams.database} @ {connectionParams.host}:{connectionParams.port}
              </span>
            </div>
            <div className="mt-2 text-xs text-green-600 dark:text-green-400">
              ✅ Using active connection - Schema pre-fetched and cached!
            </div>
          </Card>
        ) : (
          <Card className="p-4 bg-yellow-50 dark:bg-yellow-950/20 border-yellow-200 dark:border-yellow-800">
            <div className="flex items-center gap-2 text-sm text-yellow-700 dark:text-yellow-300">
              <AlertCircle className="w-4 h-4" />
              <span className="font-medium">Not Connected:</span>
              <span>Using environment variables (not recommended)</span>
            </div>
            <div className="mt-2 text-xs text-yellow-600 dark:text-yellow-400">
              ⚠️ Please connect to a database first for best performance and to benefit from schema caching.
            </div>
          </Card>
        )}

        {/* Input Section */}
        <Card className="p-6 space-y-4">
          <div className="space-y-2">
            <label htmlFor="query-input" className="text-sm font-medium">What do you want to do?</label>
            <div className="flex gap-2">
              <Input
                id="query-input"
                type="text"
                placeholder="e.g., show all student data, get users with email, list all tables..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleGenerateAndExecute()}
                className="flex-1 h-12"
                disabled={loading}
              />
              <Button
                onClick={handleGenerateAndExecute}
                disabled={loading || !question.trim()}
                className="h-12 px-6"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <PlayCircle className="w-4 h-4 mr-2" />
                    Generate Query
                  </>
                )}
              </Button>
            </div>
          </div>

          {/* Example Questions */}
          <div className="flex flex-wrap gap-2">
            <span className="text-xs text-muted-foreground">Try:</span>
            {["show all student data", "get users from customers", "list all products", "relationship between users and orders"].map((example) => (
              <button
                key={example}
                onClick={() => setQuestion(example)}
                className="text-xs px-3 py-1 rounded-full bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                disabled={loading}
              >
                {example}
              </button>
            ))}
          </div>
        </Card>

        {/* Error Display - Only for non-safety errors */}
        {error && !isSafetyBlocked && (
          <Card className="p-4 bg-red-50 dark:bg-red-950/20 border-red-200 dark:border-red-800">
            <div className="flex items-start gap-2 text-red-700 dark:text-red-300">
              <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium">Error</p>
                <p className="text-sm">{error}</p>
              </div>
            </div>
          </Card>
        )}

        {/* Relationship Explanation Display */}
        {isRelationshipExplanation && result && (
          <RelationshipExplanationDisplay data={result as RelationshipExplanationResponse} />
        )}

        {/* Generated Query Section - Only show for non-relationship queries */}
        {!isRelationshipExplanation && (result || generatedQuery) && (
          <>
            <Card className="p-6 space-y-4">
              <div className="space-y-2">
                <h2 className="text-lg font-semibold flex items-center gap-2">
                  <Database className="w-5 h-5 text-blue-600" />
                  Generated Query
                </h2>
                <div className="bg-gray-900 dark:bg-gray-950 rounded-lg p-4 overflow-x-auto">
                  <pre className="text-sm text-green-400 font-mono">{result?.generated_query || generatedQuery}</pre>
                </div>

                {/* Query Explanation for blocked queries */}
                {(isSafetyBlocked || result?.safety_warning || result?.execution_blocked) && (
                  <div className="mt-4 p-4 bg-amber-50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800 rounded-lg">
                    <div className="flex items-start gap-2">
                      <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                      <div>
                        <p className="font-medium text-amber-800 dark:text-amber-200">
                          📋 Query Explanation
                        </p>
                        <p className="text-sm mt-1 text-amber-700 dark:text-amber-300">
                          {result?.explanation || (() => {
                            const query = result?.generated_query?.toLowerCase() || '';
                            // Check for Elasticsearch DELETE queries
                            if (query.includes('delete_by_query')) return 'This query would delete data from your database, but it has been blocked for safety reasons.';
                            if (query.startsWith('delete')) return 'This query would delete data from your database, but it has been blocked for safety reasons.';
                            if (query.startsWith('update')) return 'This query would modify data in your database, but it has been blocked for safety reasons.';
                            return 'This query would perform operations on your database, but it has been blocked for safety reasons.';
                          })()}
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Query Results - Show right after the query for successful queries */}
                {!isSafetyBlocked && result && !result?.safety_warning && !result?.execution_blocked && result.rows && result.rows.length > 0 && (
                  <div className="mt-6">
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="text-lg font-semibold flex items-center gap-2">
                        <CheckCircle2 className="w-5 h-5 text-green-600" />
                        Query Result
                      </h3>
                      <span className="text-sm text-muted-foreground bg-blue-100 dark:bg-blue-900/20 px-3 py-1 rounded-full">
                        {result.row_count} {result.row_count === 1 ? "row" : "rows"}
                      </span>
                    </div>

                    <div className="border rounded-lg overflow-hidden bg-white dark:bg-gray-900">
                      <div className="overflow-x-auto">
                        <table className="w-full">
                          <thead className="bg-gray-50 dark:bg-gray-800">
                            <tr>
                              {result.columns.map((column: string) => (
                                <th
                                  key={column}
                                  className="px-6 py-3 text-left text-xs font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wider"
                                >
                                  {column.replace(/_/g, ' ')}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                            {result.rows.map((row: any) => {
                              const rowKey = (() => {
                                // Prefer a stable unique cell value from the first column, else stringify row
                                const primaryCol = result.columns?.[0]
                                const candidate = primaryCol ? row[primaryCol] : undefined
                                return typeof candidate === "string" || typeof candidate === "number"
                                  ? `row-${String(candidate)}`
                                  : `row-${JSON.stringify(row)}`
                              })()
                              return (
                                <tr
                                  key={rowKey}
                                  className="hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
                                >
                                  {result.columns.map((column: string) => (
                                    <td
                                      key={`${rowKey}-${column}`}
                                      className="px-6 py-4 text-sm text-gray-900 dark:text-gray-100"
                                    >
                                      {(() => {
                                        const value = row[column];
                                        if (value === null || value === undefined) {
                                          return <span className="text-gray-400">-</span>;
                                        }
                                        if (String(value).toLowerCase() === "active") {
                                          return (
                                            <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400">
                                              {String(value)}
                                            </span>
                                          );
                                        }
                                        return String(value);
                                      })()}
                                    </td>
                                  ))}
                                </tr>
                              )
                            })}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                )}

                {/* No Results Message */}
                {!isSafetyBlocked && result && !result?.safety_warning && !result?.execution_blocked && (!result.rows || result.rows.length === 0) && (
                  <div className="mt-6 p-6 text-center bg-gray-50 dark:bg-gray-800/50 rounded-lg">
                    <Database className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-2">No Results Found</h3>
                    <p className="text-gray-600 dark:text-gray-400">
                      The query executed successfully but returned no data.
                    </p>
                  </div>
                )}
              </div>
            </Card>


            {/* Safety Warning Section for Blocked Queries */}
            {(() => {
              const shouldShowWarning = isSafetyBlocked || result?.safety_warning || result?.execution_blocked;
              console.log('Warning display check:', {
                isSafetyBlocked,
                safety_warning: result?.safety_warning,
                execution_blocked: result?.execution_blocked,
                shouldShowWarning,
                warning_message: result?.warning_message
              });
              return shouldShowWarning;
            })() && (
                <Card className="p-6 space-y-4 bg-orange-50 dark:bg-orange-950/20 border-orange-200 dark:border-orange-800">
                  <div className="space-y-4">
                    <div className="flex items-center gap-2 text-orange-700 dark:text-orange-300">
                      <AlertCircle className="w-6 h-6" />
                      <h2 className="text-lg font-semibold">🛡️ Safety Warning - Query Blocked</h2>
                    </div>

                    <div className="bg-red-600 text-white p-4 rounded-lg">
                      <div className="flex items-start gap-2">
                        <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
                        <div>
                          <p className="font-medium">⚠️ Query Execution Blocked</p>
                          <div className="text-sm mt-1 whitespace-pre-line">
                            {result?.warning_message || result?.execution_blocked || error || "This operation was blocked for safety reasons."}
                          </div>
                          {/* Show impact analysis for Elasticsearch DELETE */}
                          {result?.impact_analysis && (
                            <div className="mt-3 text-xs bg-red-700/30 p-3 rounded">
                              <p className="font-semibold mb-1">Impact Analysis:</p>
                              <p>Affected Documents: {result.impact_analysis.estimated_affected || 0}</p>
                              <p>Safety Score: {result.impact_analysis.safety_score || 0}/100</p>
                              <p>Risk Level: <span className="font-bold">{result.impact_analysis.risk_level || 'HIGH'}</span></p>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="bg-yellow-100 dark:bg-yellow-900/20 p-4 rounded-lg border border-yellow-300 dark:border-yellow-700">
                      <div className="flex items-start gap-2">
                        <AlertCircle className="w-5 h-5 text-yellow-600 dark:text-yellow-400 flex-shrink-0 mt-0.5" />
                        <div>
                          <p className="font-medium text-yellow-800 dark:text-yellow-200">
                            🚫 Query NOT Executed
                          </p>
                          <p className="text-sm mt-1 text-yellow-700 dark:text-yellow-300">
                            Your data is protected. The query above was generated and displayed for review,
                            but was NOT executed against the database to prevent accidental data loss.
                          </p>
                        </div>
                      </div>
                    </div>

                    <div className="bg-blue-50 dark:bg-blue-900/20 p-4 rounded-lg border border-blue-200 dark:border-blue-700">
                      <div className="flex items-start gap-2">
                        <AlertCircle className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
                        <div>
                          <p className="font-medium text-blue-800 dark:text-blue-200">
                            💡 What This Means
                          </p>
                          <p className="text-sm mt-1 text-blue-700 dark:text-blue-300">
                            • DELETE operations are restricted to display-only mode<br />
                            • UPDATE operations are restricted to display-only mode<br />
                            • Your database data remains completely safe<br />
                            • You can review the generated query above
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                </Card>
              )}
          </>
        )}
      </div>
    </div>
  )
}

