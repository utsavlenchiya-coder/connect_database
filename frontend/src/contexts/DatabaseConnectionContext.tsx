"use client"

import React, { createContext, useContext, ReactNode, useMemo } from "react"
import { useDatabaseConnection } from "@/hooks/useDatabaseConnection"
import { useNLP } from "@/hooks/useNLP"
import type {
  ConnectionFormData,
  DatabaseTable,
  NLPCapabilities,
  NLPProcessingState,
  SavedConnectionDetail,
  SavedConnectionSummary,
} from "@/types"

interface DatabaseConnectionContextType {
  // Connection state
  connectionState: any
  currentConnectionData: ConnectionFormData | null
  connectionPassword: string
  connectionToken: string | null
  savedConnections: SavedConnectionSummary[]
  savedConnectionsLoading: boolean

  // Tables state
  databaseTables: DatabaseTable[]
  tablesLoading: boolean
  tableData: Record<string, any[]>
  tableDataLoading: Record<string, boolean>
  tableSchema: Record<string, any[]>
  tableSchemaLoading: Record<string, boolean>
  tablePagination: Record<string, { page: number; limit: number; total_rows: number; total_pages: number; has_next: boolean; has_previous: boolean }>

  // NLP state
  nlpCapabilities: NLPCapabilities | null
  nlpProcessingState: NLPProcessingState

  // Methods
  connectToDatabase: (data: ConnectionFormData) => Promise<void>
  resetConnection: () => void
  fetchDatabaseTables: (data: ConnectionFormData) => Promise<DatabaseTable[]>
  fetchTableData: (data: ConnectionFormData, tableName: string, page?: number, limit?: number) => Promise<any[]>
  fetchTableSchema: (data: ConnectionFormData, tableName: string) => Promise<any[]>
  getFieldError: (field: string) => string | undefined
  validateSQLiteFile: (file: File) => Promise<any>
  fetchSavedConnections: () => Promise<SavedConnectionSummary[]>
  getSavedConnection: (connectionId: string) => Promise<SavedConnectionDetail | null>
  deleteSavedConnection: (connectionId: string) => Promise<void>
  markSavedConnectionUsed: (connectionId: string) => Promise<void>

  // NLP Methods
  processQuery: (request: any) => Promise<any>
  generateSQL: (question: string, connectionData: ConnectionFormData, provider?: "openai" | "claude") => Promise<string>
  validateQuery: (sqlQuery: string, connectionData: ConnectionFormData, provider?: "openai" | "claude") => Promise<any>
  explainQuery: (sqlQuery: string, connectionData: ConnectionFormData, provider?: "openai" | "claude") => Promise<string>
  getNLPCapabilities: () => Promise<NLPCapabilities>

  // Validation
  validationErrors: any[]
  sqliteFileInfo: any

  // Session state
  sessionRestored: boolean
}

const DatabaseConnectionContext = createContext<DatabaseConnectionContextType | undefined>(undefined)

interface DatabaseConnectionProviderProps {
  children: ReactNode
}

export function DatabaseConnectionProvider({ children }: DatabaseConnectionProviderProps) {
  const connectionHook = useDatabaseConnection()
  const nlpHook = useNLP()

  const contextValue: DatabaseConnectionContextType = useMemo(() => ({
    ...connectionHook,
    // NLP state
    nlpCapabilities: nlpHook.capabilities,
    nlpProcessingState: nlpHook.processingState,

    // NLP methods - Auto-inject token
    processQuery: (request) =>
      nlpHook.processQuery(request, connectionHook.connectionToken || undefined),
    generateSQL: (question, connectionData, provider) =>
      nlpHook.generateSQL(question, connectionData, provider, connectionHook.connectionToken || undefined),
    validateQuery: (sqlQuery, connectionData, provider) =>
      nlpHook.validateQuery(sqlQuery, connectionData, provider, connectionHook.connectionToken || undefined),
    explainQuery: (sqlQuery, connectionData, provider) =>
      nlpHook.explainQuery(sqlQuery, connectionData, provider, connectionHook.connectionToken || undefined),
    getNLPCapabilities: nlpHook.getCapabilities,
  }), [
    connectionHook,
    nlpHook.capabilities,
    nlpHook.processingState,
    nlpHook.processQuery,
    nlpHook.generateSQL,
    nlpHook.validateQuery,
    nlpHook.explainQuery,
    nlpHook.getCapabilities,
  ])

  return (
    <DatabaseConnectionContext.Provider value={contextValue}>
      {children}
    </DatabaseConnectionContext.Provider>
  )
}

export function useDatabaseConnectionContext() {
  const context = useContext(DatabaseConnectionContext)
  if (context === undefined) {
    throw new Error("useDatabaseConnectionContext must be used within a DatabaseConnectionProvider")
  }
  return context
}
