"use client"

import React, { useState, useEffect, useRef, useCallback } from "react"
import { useRouter } from "next/navigation"
import Image from "next/image"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { API_CONFIG } from "@/config/api"
import {
  ChevronDown,
  ChevronUp,
  Search,
  Table,
  FileText,
  MessageCircle,
  Database,
  Activity,
  Zap,
  Shield,
  Loader2,
  Sparkles,
  CheckCircle,
  AlertCircle,
  AlertTriangle,
  User,
  LogOut,
  Play,
  X,
  RefreshCw,
  Moon,
  Sun,
  History,
  MoreHorizontal,
  PanelLeftClose,
  PanelLeftOpen
} from "lucide-react"
import { cn } from "@/lib/utils"
import { useAuthContext } from "@/contexts/AuthContext"
import { useDatabaseConnectionContext } from "@/contexts/DatabaseConnectionContext"
import { useModelConfigurationContext } from "@/contexts/ModelConfigurationContext"
import { useThemeContext } from "@/contexts/ThemeContext"
import { Neo4jGraphVisualization } from "@/components/neo4j-graph-visualization"
import { QueryAnalyticsPanel } from "@/components/query-analytics-panel"
import { RelationshipExplanationDisplay } from "@/components/relationship-explanation-display"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { ThemeMode, UserChatHistoryEntry } from "@/types"

/**
 * DatabaseDashboard Component
 * 
 * A comprehensive database management dashboard with modern design.
 * Features:
 * - Responsive layout with sidebar navigation
 * - Table data visualization with expandable sections
 * - Schema view toggle
 * - Search and filter capabilities
 * - Real-time status indicators
 * - Modern glass morphism design
 * - Production-ready performance optimizations
 */


/**
 * Helper function to extract cell value with proper formatting
 */
function formatCellValue(value: any): string {
  if (value === null || value === undefined) return "-"
  if (typeof value === "object") return JSON.stringify(value)
  return String(value)
}

function getUserInitials(name?: string | null): string {
  if (!name) return "QV"
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("")
}

function formatHistoryTimestamp(timestamp: string): string {
  try {
    return new Date(timestamp).toLocaleString([], {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    })
  } catch {
    return timestamp
  }
}

function isSafeReplayQuery(query?: string | null): boolean {
  if (!query) return false
  const normalized = query.trim().toLowerCase()
  if (!normalized) return false
  if (/^(insert|update|delete|drop|alter|truncate|create|merge|set|remove)\b/.test(normalized)) {
    return false
  }
  return /^(select|with|show|match)\b/.test(normalized)
}

/**
 * Helper function to format column headers with friendly, human-readable names
 * Fully dynamic - works with ANY variable names without hardcoded mappings
 * Examples:
 *   "c.name" → "C Name"
 *   "coach.name" → "Coach Name"
 *   "t1.team_name" → "T1 Team Name"
 *   "employee.first_name" → "Employee First Name"
 */
function formatColumnHeader(columnName: string): string {
  if (columnName.includes('.')) {
    const parts = columnName.split('.')
    const prefix = parts[0]
    const property = parts.slice(1).join('.')

    // Capitalize prefix (works for any variable name)
    const entityName = prefix.charAt(0).toUpperCase() + prefix.slice(1)

    // Capitalize and format property name (handle underscores)
    const propertyName = property
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ')

    return `${entityName} ${propertyName}`
  }

  // For non-dotted columns, just format nicely
  return columnName
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ')
}

/**
 * Helper function to check if a query is malformed (not valid SQL)
 */
function isMalformedQuery(sql: string | null): boolean {
  if (!sql) return false

  const sqlLower = sql.toLowerCase().trim()
  const sqlUpper = sql.toUpperCase().trim()

  // Check for common malformed query patterns
  const malformedPatterns = [
    "with the current database schema",
    "current database schema",
    "your question cannot be answered",
  ]

  if (malformedPatterns.some(pattern => sqlLower.includes(pattern))) {
    return true
  }

  // Check if it doesn't start with valid SQL keywords
  const validSqlStarters = /^(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|WITH\s+\w+\s+AS)/i
  if (!validSqlStarters.test(sqlUpper)) {
    return true
  }

  return false
}

/**
 * Helper function to determine if query result section should be shown
 */
function shouldShowQueryResults(
  generatedSQL: string | null,
  queryError: string | null,
  queryResult: any[],
  graphData: any,
  currentChannel: string | undefined,
  isProcessing: boolean,
  isVagueQuery: boolean = false,
  isNeo4jWriteBlocked: boolean = false
): boolean {
  if (!generatedSQL) {
    return false
  }

  // Hide for vague queries (not real SQL)
  if (isVagueQuery) {
    return false
  }

  // Hide for Neo4j write operations - they have their own inline warning
  if (currentChannel === 'neo4j' && isNeo4jWriteBlocked) {
    return false
  }

  const sqlUpper = generatedSQL.toUpperCase()
  const sqlLower = generatedSQL.toLowerCase()

  // Hide for DELETE queries
  if (sqlUpper.includes('DELETE')) {
    return false
  }

  // Hide for INSERT queries with errors
  const isInsert = sqlUpper.includes('INSERT')
  const isElasticsearchInsert = isInsert &&
    !sqlLower.includes('update_by_query') &&
    (sqlLower.includes('"doc"') || sqlLower.includes('"document"'))

  if (isInsert && queryError && !isElasticsearchInsert) {
    return false
  }
  if (isElasticsearchInsert && queryError) {
    return false
  }

  // Hide for UPDATE queries with errors
  if (sqlUpper.includes('UPDATE') && queryError) {
    return false
  }

  // Hide for DDL queries with errors
  const ddlKeywords = ['CREATE', 'DROP', 'ALTER', 'TRUNCATE']
  if (ddlKeywords.some(keyword => sqlUpper.startsWith(keyword)) && queryError) {
    return false
  }

  // Hide if empty result with graph showing for Neo4j
  if (queryResult.length === 0 &&
    graphData?.has_graph &&
    currentChannel === 'neo4j' &&
    !queryError &&
    !isProcessing) {
    return false
  }

  return true
}

/**
 * Helper function to extract columns from a key-value pair in Neo4j row
 * FIXED: Preserves full column names with dot notation to prevent collisions
 * Example: "c.name" and "t.name" are kept as separate columns, not merged into "name"
 */
function extractColumnsFromKeyValue(key: string, value: unknown, allColumns: Set<string>): void {
  if (key.startsWith('_')) {
    return
  }

  // ✅ FIXED: Keep full column name with dot notation to prevent collisions
  // This ensures "c.name" and "t.name" remain separate columns
  if (key.includes('.')) {
    allColumns.add(key)  // Keep full name like "c.name", "t.name", etc.
  } else if (typeof value === 'object' && value !== null) {
    for (const nestedKey of Object.keys(value)) {
      if (!nestedKey.startsWith('_')) {
        allColumns.add(nestedKey)
      }
    }
  } else {
    allColumns.add(key)
  }
}

/**
 * Helper function to extract columns from nested values in Neo4j row
 */
function extractColumnsFromNestedValues(row: Record<string, unknown>, allColumns: Set<string>): void {
  for (const value of Object.values(row)) {
    if (typeof value === 'object' && value !== null) {
      for (const nestedKey of Object.keys(value)) {
        if (!nestedKey.startsWith('_')) {
          allColumns.add(nestedKey)
        }
      }
    }
  }
}

/**
 * Helper function to extract Neo4j columns from query results
 */
function extractNeo4jColumns(queryResult: any[]): string[] {
  const allColumns = new Set<string>()

  for (const row of queryResult) {
    if (typeof row !== 'object' || row === null) {
      continue
    }

    for (const key of Object.keys(row)) {
      extractColumnsFromKeyValue(key, row[key], allColumns)
    }

    extractColumnsFromNestedValues(row as Record<string, unknown>, allColumns)
  }

  return Array.from(allColumns)
}

/**
 * Helper function to extract value from Neo4j row structure
 */
function extractNeo4jValue(row: any, columnName: string): unknown {
  if (typeof row !== 'object' || row === null) {
    return null
  }

  // Try flat structure with dot notation (e.g., "p.name")
  for (const key in row) {
    if (key.includes('.') && key.endsWith(`.${columnName}`) && row[key] !== null) {
      return row[key]
    }
  }

  // Try direct property
  if (columnName in row && typeof row === 'object' && row !== null && !Array.isArray(row)) {
    const rowRecord = row as Record<string, unknown>
    return rowRecord[columnName]
  }

  // Try nested structure
  for (const nestedValue of Object.values(row)) {
    if (typeof nestedValue === 'object' && nestedValue !== null && columnName in nestedValue) {
      const nestedRecord = nestedValue as Record<string, unknown>
      return nestedRecord[columnName]
    }
  }

  return null
}

/**
 * Helper function to update scroll indicator visibility
 */
function updateScrollIndicator(indicator: HTMLElement | null, shouldShow: boolean): void {
  if (!indicator) {
    return
  }

  if (shouldShow) {
    indicator.classList.remove('hidden')
  } else {
    indicator.classList.add('hidden')
  }
}

/**
 * Helper function to extract table headers from data
 */
function extractTableHeaders(tableData: any[], currentChannel?: string): string[] {
  if (currentChannel === 'neo4j' && tableData.length > 0) {
    // For Neo4j, collect headers from ALL rows, not just the first one
    // This ensures all columns are shown even if some rows have missing properties
    const allColumns: string[] = []
    for (const row of tableData) {
      if (typeof row === 'object' && row !== null && !Array.isArray(row)) {
        for (const key of Object.keys(row)) {
          const lowerKey = key.toLowerCase()
          // Filter out Neo4j metadata fields
          if (!key.startsWith('_') && lowerKey !== '_id' && lowerKey !== '_labels') {
            if (!allColumns.includes(key)) {
              allColumns.push(key)
            }
          }
        }
      }
    }
    return allColumns
  }

  const allColumns: string[] = []
  for (const row of tableData) {
    for (const key of Object.keys(row)) {
      if (!allColumns.includes(key)) {
        allColumns.push(key)
      }
    }
  }

  // Filter out Elasticsearch metadata fields (_id, _index, _score)
  if (currentChannel === 'elasticsearch') {
    return allColumns.filter(key => {
      const lowerKey = key.toLowerCase()
      return lowerKey !== '_id' && lowerKey !== '_index' && lowerKey !== '_score'
    })
  }

  return allColumns
}

/**
 * Helper function to render a table cell
 */
function renderTableCell(key: string, value: unknown): React.JSX.Element {
  const cellValue = formatCellValue(value)
  return (
    <td key={key} className="whitespace-nowrap px-6 py-4 text-sm text-slate-900 dark:text-slate-100">
      <div className="table-cell-content whitespace-nowrap overflow-hidden text-ellipsis" title={cellValue}>
        {cellValue}
      </div>
    </td>
  )
}

/**
 * Helper function to render table row cells
 */
function renderTableRowCells(
  row: any,
  isNeo4j: boolean,
  headers: string[]
): React.JSX.Element[] {
  if (isNeo4j) {
    // For Neo4j, ensure all headers are rendered, even if row doesn't have that property
    // This ensures consistent column alignment across all rows
    return headers.map((columnName: string) => {
      // Get value from row, or null if property doesn't exist
      const value = (typeof row === 'object' && row !== null && !Array.isArray(row))
        ? (row as Record<string, unknown>)[columnName]
        : null
      return renderTableCell(columnName, value)
    })
  }

  return headers.map((columnName: string) =>
    renderTableCell(columnName, row[columnName])
  )
}

/**
 * Helper function to create table row
 */
function createTableRow(
  tableName: string,
  row: any,
  index: number,
  isNeo4j: boolean,
  headers: string[]
): React.JSX.Element {
  const rowKey = generateRowKey(tableName, row, index)
  const cells = renderTableRowCells(row, isNeo4j, headers)

  return (
    <tr
      key={rowKey}
      className="transition-colors hover:bg-blue-50 dark:hover:bg-slate-800"
    >
      {cells}
    </tr>
  )
}

/**
 * Interface for pagination button props
 */
interface PaginationButtonProps {
  pageNum: string | number
  tableName: string
  currentPage: number
  tablePagination: any
  currentConnectionData: any
  fetchTableData: any
  tableDataLoading: any
  idx: number
}

/**
 * Helper function to create pagination page button
 */
function createPaginationPageButton(props: PaginationButtonProps): React.JSX.Element {
  const { pageNum, tableName, currentPage, tablePagination, currentConnectionData, fetchTableData, tableDataLoading, idx } = props

  if (pageNum === '...') {
    return (
      <span key={`${tableName}-ellipsis-${currentPage}-${idx}`} className="px-2 text-slate-900 dark:text-slate-100">
        ...
      </span>
    )
  }

  const page = pageNum as number
  const handlePageClick = async () => {
    if (!currentConnectionData) return
    const limit = tablePagination[tableName]?.limit || 10
    await fetchTableData(currentConnectionData, tableName, page, limit)
  }

  const isActive = page === currentPage
  return (
    <Button
      key={page}
      onClick={handlePageClick}
      disabled={tableDataLoading[tableName]}
      size="sm"
      variant={isActive ? "default" : "outline"}
      className={getPaginationButtonClassName(isActive)}
    >
      {page}
    </Button>
  )
}

/**
 * Helper function to generate page numbers for pagination
 */
function generatePageNumbersHelper(currentPage: number, totalPages: number): (number | string)[] {
  const pages: (number | string)[] = []

  // If total pages <= 10, show all pages
  if (totalPages <= 10) {
    for (let i = 1; i <= totalPages; i++) {
      pages.push(i)
    }
    return pages
  }

  // Always show first page
  pages.push(1)

  // Calculate range around current page
  const leftBound = Math.max(2, currentPage - 2)
  const rightBound = Math.min(totalPages - 1, currentPage + 2)

  // Add left ellipsis if needed
  if (leftBound > 2) {
    pages.push('...')
  }

  // Add pages around current page
  for (let i = leftBound; i <= rightBound; i++) {
    pages.push(i)
  }

  // Add right ellipsis if needed
  if (rightBound < totalPages - 1) {
    pages.push('...')
  }

  // Always show last page
  if (totalPages > 1) {
    pages.push(totalPages)
  }

  return pages
}

/**
 * Helper function to render pagination page numbers
 */
function renderPaginationPageNumbers(
  tableName: string,
  tablePagination: any,
  currentConnectionData: any,
  fetchTableData: any,
  tableDataLoading: any
): React.JSX.Element[] {
  const currentPage = tablePagination[tableName]?.page || 1
  const totalPages = tablePagination[tableName]?.total_pages || 1
  const pageNumbers = generatePageNumbersHelper(currentPage, totalPages)

  return pageNumbers.map((pageNum: string | number, idx: number) =>
    createPaginationPageButton({
      pageNum,
      tableName,
      currentPage,
      tablePagination,
      currentConnectionData,
      fetchTableData,
      tableDataLoading,
      idx
    })
  )
}


/**
 * Interface for table data view props
 */
interface TableDataViewProps {
  tableName: string
  tableData: any
  tableDataLoading: any
  currentConnectionData: any
  tablePagination: any
  table: any
  generateCSV: (data: any[]) => string
  downloadCSV: (content: string, filename: string) => void
  fetchTableData: any
  tableDataLoadingState: any
}

/**
 * Helper function to render table data view
 */
function renderTableDataView(props: TableDataViewProps): React.JSX.Element | null {
  const {
    tableName,
    tableData,
    tableDataLoading,
    currentConnectionData,
    tablePagination,
    table,
    generateCSV,
    downloadCSV,
    fetchTableData,
    tableDataLoadingState
  } = props
  if (tableDataLoading[tableName]) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
        <span className="ml-2 text-sm text-slate-700">Loading table data...</span>
      </div>
    )
  }

  if (!hasTableData(tableData, tableName)) {
    return (
      <div className="text-center py-8">
        <Database className="w-8 h-8 text-slate-400 mx-auto mb-2" />
        <p className="text-sm text-slate-700">No data found in this table</p>
      </div>
    )
  }

  const isNeo4j = currentConnectionData?.channel === 'neo4j'
  const isElasticsearch = currentConnectionData?.channel === 'elasticsearch'
  const headers = extractTableHeaders(tableData[tableName], currentConnectionData?.channel)
  const tableContainerClass = isElasticsearch ? 'w-full max-w-full max-h-[75vh]' : 'w-full max-w-full'

  return (
    <>
      <div className={`${tableContainerClass} overflow-x-auto overflow-y-auto`}>
        <table className="enhanced-table">
          <thead className="sticky top-0 z-10">
            <tr className="border-b border-slate-200 bg-blue-50/90 dark:border-slate-700 dark:bg-slate-800/95">
              {headers.map((columnName) => (
                <th key={columnName} className="whitespace-nowrap text-left">
                  <div className="table-cell-content whitespace-nowrap" title={columnName}>
                    {columnName}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {tableData[tableName].map((row: any, index: number) =>
              createTableRow(tableName, row, index, isNeo4j, headers)
            )}
          </tbody>
        </table>

        {/* Scroll Indicators */}
        <div className="scroll-indicator scroll-indicator-left hidden" id={`scroll-left-${tableName}`}>
          ←
        </div>
        <div className="scroll-indicator scroll-indicator-right hidden" id={`scroll-right-${tableName}`}>
          →
        </div>


      </div>
      <div className="border-t border-slate-200 bg-blue-50/80 px-6 py-3 dark:border-slate-700 dark:bg-slate-900/90">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div className="flex items-center gap-4">
            <p className="text-xs text-slate-900 dark:text-slate-100">
              Page {tablePagination[tableName]?.page || 1} of {tablePagination[tableName]?.total_pages || 1}
              ({tableData[tableName].length} of {tablePagination[tableName]?.total_rows || table.estimated_rows} records)
            </p>

            {/* Page Size Selector */}
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-900 dark:text-slate-100">Rows per page:</span>
              <Select
                value={(tablePagination[tableName]?.limit || 10).toString()}
                onValueChange={async (value) => {
                  if (!currentConnectionData) return
                  const newLimit = Number.parseInt(value, 10)
                  await fetchTableData(currentConnectionData, tableName, 1, newLimit)
                }}
              >
                <SelectTrigger className="h-8 w-20 border-slate-300 bg-white/80 text-xs dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100">
                  <SelectItem value="10">10</SelectItem>
                  <SelectItem value="25">25</SelectItem>
                  <SelectItem value="50">50</SelectItem>
                  <SelectItem value="100">100</SelectItem>
                  <SelectItem value="250">250</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Refresh Table Data Button */}
            <Button
              onClick={async () => {
                if (!currentConnectionData) return
                const currentPage = tablePagination[tableName]?.page || 1
                const currentLimit = tablePagination[tableName]?.limit || 10
                await fetchTableData(currentConnectionData, tableName, currentPage, currentLimit)
              }}
              disabled={tableDataLoading[tableName]}
              size="sm"
              variant="outline"
              className="border-slate-300 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
              title="Refresh table data"
            >
              <RefreshCw className={cn("w-3 h-3 mr-1", tableDataLoading[tableName] && "animate-spin")} />
              Refresh
            </Button>

            {/* Export Data Button */}
            <Button
              onClick={() => {
                const csvContent = generateCSV(tableData[tableName])
                downloadCSV(csvContent, `${tableName}_data.csv`)
              }}
              size="sm"
              variant="outline"
              className="border-slate-300 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
            >
              <FileText className="w-3 h-3 mr-1" />
              Export CSV
            </Button>
          </div>

          {/* Pagination Controls */}
          {tablePagination[tableName] && tablePagination[tableName].total_pages > 1 && (
            <div className="flex items-center gap-2">
              {/* Previous Button */}
              <Button
                onClick={async () => {
                  if (!currentConnectionData) return
                  const currentPage = tablePagination[tableName]?.page || 1
                  const limit = tablePagination[tableName]?.limit || 10
                  if (currentPage > 1) {
                    await fetchTableData(currentConnectionData, tableName, currentPage - 1, limit)
                  }
                }}
                disabled={tableDataLoadingState[tableName] || !tablePagination[tableName]?.has_previous}
                size="sm"
                variant="outline"
                className="border-slate-300 bg-white/70 font-bold text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
              >
                Previous
              </Button>

              {/* Page Numbers */}
              <div className="flex items-center gap-1 max-w-xl overflow-x-auto">
                {renderPaginationPageNumbers(
                  tableName,
                  tablePagination,
                  currentConnectionData,
                  fetchTableData,
                  tableDataLoadingState
                )}
              </div>

              {/* Next Button */}
              <Button
                onClick={async () => {
                  if (!currentConnectionData) return
                  const currentPage = tablePagination[tableName]?.page || 1
                  const limit = tablePagination[tableName]?.limit || 10
                  if (tablePagination[tableName]?.has_next) {
                    await fetchTableData(currentConnectionData, tableName, currentPage + 1, limit)
                  }
                }}
                disabled={tableDataLoadingState[tableName] || !tablePagination[tableName]?.has_next}
                size="sm"
                variant="outline"
                className="border-slate-300 bg-white/70 font-bold text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
              >
                Next
              </Button>
            </div>
          )}
        </div>
      </div>
    </>
  )
}

/**
 * Helper function to check if query is Elasticsearch CREATE INDEX from JSON structure
 */
function checkElasticsearchCreateIndexFromJson(queryJson: any): boolean {
  const hasMappings = queryJson.mappings !== undefined
  const hasSettings = queryJson.settings !== undefined
  const hasIndexKey = queryJson.index !== undefined
  const hasCreateKey = queryJson.create !== undefined
  const hasCreateIndex = queryJson.create_index !== undefined

  if (hasCreateKey) {
    const createValue = queryJson.create
    if ((typeof createValue === 'object' && createValue !== null && createValue.index !== undefined) ||
      typeof createValue === 'string') {
      return true
    }
  }

  if (hasMappings || hasSettings || hasCreateIndex) {
    return true
  }

  if (hasIndexKey) {
    const indexValue = queryJson.index
    if (typeof indexValue === 'string') {
      return true
    }
    if (typeof indexValue === 'object' && indexValue !== null) {
      if (indexValue.index !== undefined || indexValue.name !== undefined || Object.keys(indexValue).length > 0) {
        return true
      }
    }
  }

  return false
}

/**
 * Helper function to detect Elasticsearch query types
 */
function detectElasticsearchQueryTypes(generatedQuery: string) {
  const queryLower = generatedQuery.toLowerCase()
  const queryUpper = generatedQuery.toUpperCase().trim()

  // Check for UPDATE operations more precisely - avoid false positives like "description" containing "script"
  let isElasticsearchUpdate = false
  if (queryLower.includes('update_by_query')) {
    isElasticsearchUpdate = true
  } else {
    // Check for "script" key in JSON (not just the string "script" anywhere)
    try {
      const queryJson = JSON.parse(generatedQuery)
      // Check if script is a top-level key or nested under update_by_query
      if (queryJson.script || (queryJson.update_by_query && queryJson.update_by_query.script)) {
        isElasticsearchUpdate = true
      }
    } catch {
      // If not valid JSON, only check for explicit "script": pattern
      if (queryLower.includes('"script"') && (queryLower.includes('update') || queryLower.includes('ctx._source'))) {
        isElasticsearchUpdate = true
      }
    }
  }

  const isElasticsearchDelete = queryLower.includes('delete_by_query')

  const isElasticsearchInsert = !isElasticsearchUpdate &&
    (queryLower.includes('"doc"') ||
      queryLower.includes('"document"'))

  let isElasticsearchCreateIndex = false
  try {
    const queryJson = JSON.parse(generatedQuery)
    isElasticsearchCreateIndex = checkElasticsearchCreateIndexFromJson(queryJson)
  } catch (error: unknown) {
    // Not JSON, check text format
    if (queryUpper.includes('PUT') && (queryUpper.includes('MAPPING') || queryUpper.includes('INDEX'))) {
      isElasticsearchCreateIndex = true
    }
    // Log error for debugging if needed
    if (error instanceof Error) {
      console.debug('Failed to parse query as JSON:', error.message)
    }
  }

  return {
    isElasticsearchUpdate,
    isElasticsearchDelete,
    isElasticsearchInsert,
    isElasticsearchCreateIndex,
    queryUpper
  }
}

/**
 * Helper function to generate stable keys for array items
 */
function generateRowKey(tableName: string, row: any, index: number): string {
  // Try to use unique identifier from row data if available
  if (row && typeof row === 'object') {
    const idFields = ['id', '_id', 'ID', 'Id', 'uuid', 'UUID', 'key', 'Key']
    for (const field of idFields) {
      if (row[field] !== undefined && row[field] !== null) {
        return `${tableName}-row-${row[field]}-${index}`
      }
    }
    // Try to generate hash from row content for stable key
    const rowStr = JSON.stringify(row)
    const hash = rowStr.split('').reduce((acc, char) => {
      return ((acc << 5) - acc) + (char.codePointAt(0) ?? 0)
    }, 0)
    return `${tableName}-row-${Math.abs(hash)}-${index}`
  }
  // Fallback to table name and index (less ideal but stable)
  return `${tableName}-row-${index}`
}

/**
 * Helper function to generate stable keys for field items
 */
function generateFieldKey(tableName: string, field: any, index: number): string {
  // Use field name if available
  const fieldName = field?.field_name || field?.column_name || field?.name
  if (fieldName) {
    return `${tableName}-field-${fieldName}`
  }
  return `${tableName}-field-${index}`
}

/**
 * Helper function to generate stable keys for warning message lines
 */
function generateWarningLineKey(line: string, index: number): string {
  // Use line content hash for stable key
  if (line.trim()) {
    const hash = line.split('').reduce((acc, char) => {
      return ((acc << 5) - acc) + (char.codePointAt(0) ?? 0)
    }, 0)
    return `warning-line-${Math.abs(hash)}-${index}`
  }
  return `warning-line-empty-${index}`
}

/**
 * Helper function to handle Elasticsearch UPDATE queries
 */
function handleElasticsearchUpdate(data: any, setQueryExplanation: (msg: string) => void, setIsUpdateBlocked: (blocked: boolean) => void, setIsInsertBlocked: (blocked: boolean) => void, setQueryError: (error: string | null) => void, setQueryResult: (result: any[]) => void) {
  const backendWarningMessage = data.data.warning_message || "UPDATE operation detected - Only showing preview. No data will be updated for safety."
  setQueryExplanation("UPDATE query generated for Elasticsearch. Review the warning below and click 'Execute Query' to proceed.")
  setIsUpdateBlocked(true)
  setIsInsertBlocked(false)
  setQueryError(backendWarningMessage)
  setQueryResult([])
  return true
}

/**
 * Helper function to handle Elasticsearch INSERT queries
 */
function handleElasticsearchInsert(data: any, setQueryExplanation: (msg: string) => void, setIsInsertBlocked: (blocked: boolean) => void, setIsUpdateBlocked: (blocked: boolean) => void, setQueryError: (error: string | null) => void, setQueryResult: (result: any[]) => void) {
  const backendWarningMessage = data.data.warning_message || "INSERT operation detected - Showing preview. Click 'Execute Query' to insert the data."
  setQueryExplanation("INSERT query generated for Elasticsearch. Review the warning below and click 'Execute Query' to proceed.")
  setIsInsertBlocked(true)
  setIsUpdateBlocked(false)
  setQueryError(backendWarningMessage)
  setQueryResult([])
  return true
}

/**
 * Helper function to handle Elasticsearch CREATE INDEX queries
 */
function handleElasticsearchCreateIndex(data: any, setQueryExplanation: (msg: string) => void, setIsUpdateBlocked: (blocked: boolean) => void, setIsInsertBlocked: (blocked: boolean) => void, setQueryError: (error: string | null) => void, setQueryResult: (result: any[]) => void, setQueryExplanationDetail: (detail: string) => void, setIsExplanationExpanded: (expanded: boolean) => void) {
  const backendWarningMessage = data.data.warning_message ||
    "⚠️ CREATE INDEX operation detected. This query cannot be executed through the query executor. " +
    "Please use the Elasticsearch PUT API directly with the generated query: PUT /index_name with the mapping/settings JSON."
  const explanationMessage = "CREATE INDEX query generated for Elasticsearch."
  setQueryExplanation(explanationMessage)
  // Store detailed explanation from API if available
  if (data.data.explanation) {
    setQueryExplanationDetail(data.data.explanation)
  } else {
    setQueryExplanationDetail("")
  }
  setIsExplanationExpanded(false)
  setIsUpdateBlocked(false)
  setIsInsertBlocked(false)
  setQueryError(backendWarningMessage)
  setQueryResult([])
  return true
}

/**
 * Helper function to build DDL warning message
 * Returns simple one-line message for all DDL operations
 */
function buildDDLWarningMessage(_analysis: any, _operation: string, _getRiskIndicator: (level: string) => string): string {
  return `✅ This query was blocked for safety.`
}

/**
 * Helper function to extract table name from INSERT query
 */
function extractTableNameFromInsert(generatedQuery: string, impactAnalysis?: any): string {
  const regex = /INSERT\s+INTO\s+(\w+)/i
  const tableMatch = regex.exec(generatedQuery)
  if (tableMatch) {
    return tableMatch[1]
  }
  if (impactAnalysis?.target_index) {
    return impactAnalysis.target_index
  }
  return ""
}

/**
 * Helper function to check if column is auto-increment PK
 */
function isAutoIncrementPK(col: any): boolean {
  const columnDefault = String(col.column_default || '').toLowerCase()
  const columnKey = String(col.column_key || '').toUpperCase()
  const dataType = String(col.data_type || '').toLowerCase()
  const extra = String(col.extra || '').toLowerCase()

  // PostgreSQL: nextval sequences
  if (columnDefault.includes('nextval')) {
    return true
  }

  // MySQL: auto_increment
  if (columnDefault.includes('auto_increment') || extra.includes('auto_increment')) {
    return true
  }

  // SQLite: INTEGER PRIMARY KEY is auto-increment
  if (dataType === 'integer' && columnKey === 'PK') {
    return true
  }

  // PostgreSQL: serial types
  if (columnDefault.includes('serial')) {
    return true
  }

  return false
}

/**
 * Helper function to check if column is required (NOT NULL and not auto-increment)
 */
function isRequiredColumn(col: any): boolean {
  // Skip auto-increment PK (handled by database)
  if (isAutoIncrementPK(col)) {
    return false
  }

  // Include NOT NULL FK columns
  if ((col.column_key === 'FK' || col.is_foreign_key) && col.is_nullable === false) {
    return true
  }

  // Include manual PK (not auto-increment)
  if ((col.column_key === 'PK' || col.is_primary_key) && !isAutoIncrementPK(col)) {
    return true
  }

  // Include NOT NULL columns without defaults
  if (col.is_nullable === false && (!col.column_default || col.column_default === '')) {
    return true
  }

  return false
}

/**
 * Helper function to build INSERT template
 * 
 * Only includes required columns (NOT NULL, excluding auto-increment PK)
 * This matches the backend logic for consistency
 */
function buildInsertTemplate(tableName: string, allColumns: any[]): string {
  // Filter to only required columns (NOT NULL, excluding auto-increment PK)
  const requiredColumns = allColumns.filter(col => isRequiredColumn(col))
  const columnNames = requiredColumns.map((col: any) => col.column_name)
  const placeholders = columnNames.map(() => '?')
  return `INSERT INTO ${tableName} (${columnNames.join(', ')}) VALUES (${placeholders.join(', ')});`
}

/**
 * Helper function to format column info for INSERT warnings
 * 
 * Format: Shows PK/FK indicators always, but only shows NULL/NOT NULL for non-PK/FK columns
 */
function formatColumnInfo(col: any, index: number): string {
  const columnInfo = `${col.column_name} (${col.data_type})`
  const constraints: string[] = []

  // Determine if column is PK or FK
  const isPK = col.column_key === 'PK' || col.is_primary_key
  const isFK = col.column_key === 'FK' || col.is_foreign_key

  // Always show PK/FK indicators first
  if (isPK) {
    constraints.push('🔑 PRIMARY KEY')
  } else if (isFK) {
    constraints.push('🔗 FOREIGN KEY')
  }

  // Only show NULL/NOT NULL for non-PK/FK columns
  // PK/FK badges already indicate their importance, so we skip NULL/NOT NULL to avoid redundancy
  if (!isPK && !isFK) {
    // Show nullable/not null constraint for regular columns
    if (col.is_nullable !== false && col.is_nullable !== true) {
      // Check both is_nullable and nullable fields
      if (col.is_nullable === 'YES' || col.nullable === true) {
        constraints.push('NULLABLE')
      } else {
        constraints.push('NOT NULL')
      }
    } else if (col.is_nullable === false) {
      constraints.push('NOT NULL')
    } else {
      constraints.push('NULLABLE')
    }
  }

  // Show default value if present
  if (col.column_default && col.column_default !== '') {
    constraints.push(`DEFAULT: ${col.column_default}`)
  }

  return `${index}. ${columnInfo} - ${constraints.join(', ')}`
}

/**
 * Helper function to build DELETE warning message
 */
function buildDeleteWarningMessage(analysis: any, isElasticsearchDelete: boolean, getRiskIndicator: (level: string) => string): string {
  let warningMessage = `🛡️ Safety Warning - Query Blocked\n`
  warningMessage += `🚨 DELETE Operation Safety Analysis:\n\n`
  warningMessage += `📊 Impact Analysis:\n`
  warningMessage += `• Target Table: ${analysis?.target_table || 'undefined'}\n`
  warningMessage += `• Estimated Rows Affected: ${analysis?.estimated_rows_affected || 'undefined'}\n`
  warningMessage += `• Has WHERE Clause: ${analysis?.has_where_clause ? 'Yes' : 'No'}\n`
  warningMessage += `• Warning Level: ${analysis?.warning_level || 'undefined'} ${getRiskIndicator(analysis?.warning_level)}\n\n`

  if (analysis?.related_tables && !isElasticsearchDelete) {
    const related = analysis.related_tables
    const childTables = related.referenced_by && related.referenced_by.length > 0
      ? related.referenced_by.join(', ')
      : 'None'
    warningMessage += `🔗 Child Tables (Referenced by): ${childTables}\n`

    const parentTables = related.references && related.references.length > 0
      ? related.references.join(', ')
      : 'None'
    warningMessage += `🔗 Parent Tables (References): ${parentTables}\n`
    warningMessage += `\n`
  }

  if (analysis.cascade_effects) {
    const cascade = analysis.cascade_effects
    if (cascade.cascade_warning) {
      warningMessage += `⚠️ ${cascade.cascade_message}\n\n`
    }
  }

  if (!isElasticsearchDelete) {
    warningMessage += `💡 Safe Deletion Strategies:\n`
    warningMessage += `1. Safe Delete (Recommended): Delete child records first\n`
    warningMessage += `2. Cascade Delete: Use DELETE FROM table WHERE condition CASCADE\n`
    warningMessage += `3. Check Relationships: Understand dependencies before deletion\n\n`
    warningMessage += `✅ This query was blocked for safety. Please review the analysis above.`
  }

  return warningMessage
}



/**
 * Helper function to get pagination button className
 */
function getPaginationButtonClassName(isActive: boolean): string {
  if (isActive) {
    return 'bg-blue-600 hover:bg-blue-700 text-white min-w-[2rem]'
  }
  return 'min-w-[2rem] border-slate-300 bg-white/70 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700'
}

/**
 * Helper function to check if table has data
 */
function hasTableData(tableData: Record<string, any[]>, tableName: string): boolean {
  return !!(tableData[tableName] && tableData[tableName].length > 0)
}

/**
 * Helper function to check if table has schema
 */
function hasTableSchema(tableSchema: Record<string, any[]>, tableName: string): boolean {
  return !!(tableSchema[tableName] && tableSchema[tableName].length > 0)
}

/**
 * Helper function to get field or column label based on database type
 */
function getFieldOrColumnLabel(channel?: string): string {
  return channel === 'elasticsearch' ? 'Field Name' : 'Column'
}

/**
 * Helper function to get schema field name based on database type
 */
function getSchemaFieldName(field: any, channel?: string): string {
  return channel === 'elasticsearch' ? field.field_name : field.column_name
}

/**
 * Helper function to get schema field type based on database type
 */
function getSchemaFieldType(field: any, channel?: string): string {
  return channel === 'elasticsearch' ? field.field_type : field.data_type
}


/**
 * Interface for table expand handler props
 */
interface TableExpandHandlerProps {
  table: any
  expandedTables: Record<string, boolean>
  setExpandedTables: (fn: (prev: Record<string, boolean>) => Record<string, boolean>) => void
  currentConnectionData: any
  selectedElasticsearchIndex: string | undefined
  activeView: string
  tableData: any
  tableSchema: any
  fetchTableData: any
  fetchTableSchema: any
}

/**
 * Helper function to create table expand click handler
 */
function createTableExpandClickHandler(props: TableExpandHandlerProps): () => Promise<void> {
  const {
    table,
    expandedTables,
    setExpandedTables,
    currentConnectionData,
    selectedElasticsearchIndex,
    activeView,
    tableData,
    tableSchema,
    fetchTableData,
    fetchTableSchema
  } = props
  return async () => {
    const newExpandedState = !expandedTables[table.name]
    setExpandedTables(prev => ({ ...prev, [table.name]: newExpandedState }))

    if (!newExpandedState || !currentConnectionData) {
      return
    }

    const targetTableName = currentConnectionData.channel === 'elasticsearch' && selectedElasticsearchIndex
      ? selectedElasticsearchIndex
      : table.name

    if (activeView === "table" && !tableData[targetTableName]) {
      await fetchTableData(currentConnectionData, targetTableName, 1, 10)
    } else if (activeView === "schema" && !tableSchema[targetTableName]) {
      await fetchTableSchema(currentConnectionData, targetTableName)
    }
  }
}

/**
 * Helper function to render schema table row
 */
function renderSchemaTableRow(
  field: any,
  tableName: string,
  index: number,
  currentConnectionData: any
): React.JSX.Element {
  const fieldKey = generateFieldKey(tableName, field, index)
  const fieldName = getSchemaFieldName(field, currentConnectionData?.channel)
  const fieldType = getSchemaFieldType(field, currentConnectionData?.channel)
  const isElasticsearchOrNeo4j = currentConnectionData?.channel === 'elasticsearch' || currentConnectionData?.channel === 'neo4j'

  return (
    <tr key={fieldKey} className="border-b border-slate-200 transition-colors hover:bg-blue-50 dark:border-slate-700 dark:hover:bg-slate-800">
      <td className="bg-white px-6 py-4 text-sm font-bold text-slate-900 dark:bg-slate-900 dark:text-slate-100">
        {fieldName}
      </td>
      <td className="bg-white px-6 py-4 text-sm text-slate-900 dark:bg-slate-900 dark:text-slate-100">
        {fieldType}
      </td>
      {!isElasticsearchOrNeo4j && (
        <>
          <td className="bg-white px-6 py-4 text-sm text-slate-900 dark:bg-slate-900 dark:text-slate-100">
            {field.column_key ? (
              <span className="font-bold">
                {field.column_key}
              </span>
            ) : (
              <span className="text-slate-500 dark:text-slate-400">-</span>
            )}
          </td>
          <td className="bg-white px-6 py-4 text-sm text-slate-900 dark:bg-slate-900 dark:text-slate-100">
            {field.is_nullable ? (
              'NULLABLE'
            ) : (
              'NOT NULL'
            )}
          </td>
          <td className="bg-white px-6 py-4 text-sm text-slate-900 dark:bg-slate-900 dark:text-slate-100">
            {field.column_default || <span className="text-slate-500 dark:text-slate-400">-</span>}
          </td>
        </>
      )}
    </tr>
  )
}

/**
 * Helper function to render schema table body rows
 */
function renderSchemaTableBodyRows(
  tableSchema: any[],
  tableName: string,
  currentConnectionData: any
): React.JSX.Element[] {
  return tableSchema.map((field, index) =>
    renderSchemaTableRow(field, tableName, index, currentConnectionData)
  )
}

/**
 * Helper function to render complete schema table
 */
function renderSchemaTable(
  tableName: string,
  tableSchema: any[],
  currentConnectionData: any
): React.JSX.Element {
  const isElasticsearchOrNeo4j = currentConnectionData?.channel === 'elasticsearch' || currentConnectionData?.channel === 'neo4j'

  return (
    <table className="w-full">
      <thead>
        <tr className="border-b border-slate-200 bg-blue-50/90 dark:border-slate-700 dark:bg-slate-800/95">
          <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
            {getFieldOrColumnLabel(currentConnectionData?.channel)}
          </th>
          <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
            Type
          </th>
          {!isElasticsearchOrNeo4j && (
            <>
              <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
                Key
              </th>
              <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
                Nullable
              </th>
              <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wider text-slate-900 dark:text-slate-100">
                Default
              </th>
            </>
          )}
        </tr>
      </thead>
      <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
        {renderSchemaTableBodyRows(tableSchema, tableName, currentConnectionData)}
      </tbody>
    </table>
  )
}


/**
 * Helper function to enrich column with PK/FK info from schema
 */
function enrichColumnWithSchemaInfo(column: any, schemaColumns: any[]): any {
  if (!schemaColumns || schemaColumns.length === 0) {
    return column
  }

  // Find matching column in schema by name
  const schemaCol = schemaColumns.find((sc: any) => sc.column_name === column.column_name)
  if (schemaCol) {
    // Merge schema info (especially column_key) into column
    return {
      ...column,
      column_key: schemaCol.column_key || column.column_key || "",
      is_primary_key: schemaCol.column_key === 'PK' || column.is_primary_key,
      is_foreign_key: schemaCol.column_key === 'FK' || column.is_foreign_key,
      // Also merge other useful fields
      ordinal_position: schemaCol.ordinal_position || column.ordinal_position,
      column_default: schemaCol.column_default || column.column_default
    }
  }

  return column
}

/**
 * Helper function to process INSERT warning from backend
 */
function processInsertWarningFromBackend(
  data: any,
  allWarnings: string[],
  allRecommendations: string[],
  schemaColumns?: any[],
  useBackendMessage: boolean = false
): { insertTemplate: string; hasWarnings: boolean } {
  // If backend says no warning, return early (all required fields are present)
  if (!data.data?.insert_warning?.has_warning) {
    return { insertTemplate: "", hasWarnings: false }
  }

  const missingColumns = data.data.insert_warning.missing_columns || []

  // If has_warning is true but no missing columns, still no warnings to show
  // (This shouldn't happen, but handle it gracefully)
  if (missingColumns.length === 0) {
    return { insertTemplate: "", hasWarnings: false }
  }

  // Only add backend warning message if we're not building manually (to avoid duplication)
  if (useBackendMessage) {
    const advancedWarning = data.data.insert_warning.warning_message || ""
    if (advancedWarning) {
      allWarnings.push(advancedWarning)
    }
  } else {
    // When building manually, only add specific warnings, not the full backend message
    const warningType = data.data.insert_warning.warning_type || ""
    if (warningType === "incomplete_insert") {
      allWarnings.push("WARNING: Incomplete INSERT query. Missing required values.")
    }
  }

  // Enrich missing columns with PK/FK information from schema
  const enrichedMissingColumns = missingColumns.map((col: any) =>
    enrichColumnWithSchemaInfo(col, schemaColumns || [])
  )

  // Format missing columns with PK/FK information
  const missingColsFormatted = enrichedMissingColumns.map((col: any) => {
    let colInfo = col.column_name
    if (col.column_key === 'PK' || col.is_primary_key) {
      colInfo += ' (🔑 PRIMARY KEY)'
    } else if (col.column_key === 'FK' || col.is_foreign_key) {
      colInfo += ' (🔗 FOREIGN KEY)'
    }
    if (col.data_type) {
      colInfo += ` [${col.data_type}]`
    }
    return colInfo
  }).join(', ')
  allWarnings.push(`Missing required columns: ${missingColsFormatted}`)

  const insertTemplate = data.data.insert_warning.insert_template || ""

  allRecommendations.push(
    "Provide all required values for the INSERT operation",
    "Ensure NOT NULL columns have values provided"
  )

  return { insertTemplate, hasWarnings: true }
}

/**
 * Helper function to process impact analysis warnings for INSERT
 */
function processImpactAnalysisForInsert(
  data: any,
  allWarnings: string[],
  allRecommendations: string[]
): boolean {
  const impactAnalysis = data.data.impact_analysis || data.data.delete_analysis || data.data.update_analysis
  if (!impactAnalysis?.warnings?.length) {
    return false
  }

  for (const warning of impactAnalysis.warnings) {
    allWarnings.push(warning)
  }

  if (impactAnalysis.recommendations && impactAnalysis.recommendations.length > 0) {
    for (const rec of impactAnalysis.recommendations) {
      allRecommendations.push(rec)
    }
  }

  return true
}

/**
 * Helper function to build INSERT warning message manually
 */
function buildInsertWarningMessageManually(
  allWarnings: string[],
  allRecommendations: string[],
  insertTemplate: string,
  allColumns: any[],
  data: any
): string {
  let warningMessage = "⚠️ INSERT Query Warnings & Information:\n\n"

  if (allWarnings.length > 0) {
    warningMessage += "🚨 Issues Found:\n"
    let warnIndex = 0
    for (const warning of allWarnings) {
      warnIndex++
      warningMessage += `${warnIndex}. ${warning}\n`
    }
    warningMessage += "\n"
  }

  if (insertTemplate) {
    warningMessage += "📝 Complete INSERT Template:\n"
    warningMessage += "```sql\n"
    warningMessage += `${insertTemplate}\n`
    warningMessage += "```\n\n"

    // Add sample data if available (NEW FEATURE!)
    const sampleInsertQuery = data.data?.insert_warning?.sample_insert_query
    if (sampleInsertQuery) {
      warningMessage += "**📝 Sample Data (from first row):**\n"
      warningMessage += "```sql\n"
      warningMessage += `${sampleInsertQuery}\n`
      warningMessage += "```\n\n"
    }

    // Add natural language example query (NEW FEATURE!)
    const exampleQuery = data.data?.insert_warning?.example_query
    if (exampleQuery) {
      warningMessage += "**💬 Example Query (Natural Language):**\n"
      warningMessage += `${exampleQuery}\n\n`
    }

    if (allColumns.length > 0) {
      warningMessage += "**📋 All Table Columns (with PK/FK indicators):**\n\n"

      // Sort columns: PK first, then FK, then others
      const sortedColumns = [...allColumns].sort((a, b) => {
        const aIsPK = a.column_key === 'PK' || a.is_primary_key
        const bIsPK = b.column_key === 'PK' || b.is_primary_key
        const aIsFK = a.column_key === 'FK' || a.is_foreign_key
        const bIsFK = b.column_key === 'FK' || b.is_foreign_key

        if (aIsPK && !bIsPK) return -1
        if (!aIsPK && bIsPK) return 1
        if (aIsFK && !bIsFK) return -1
        if (!aIsFK && bIsFK) return 1
        return 0
      })

      let colIndex = 0
      for (const col of sortedColumns) {
        colIndex++
        warningMessage += `${formatColumnInfo(col, colIndex)}\n`
      }
      warningMessage += "\n"
    }
  }

  if (allRecommendations.length > 0) {
    warningMessage += "💡 Recommendations:\n"
    let recIndex = 0
    for (const rec of allRecommendations) {
      recIndex++
      warningMessage += `${recIndex}. ${rec}\n`
    }
    warningMessage += "\n"
  }

  const impactAnalysisForTables = data.data.impact_analysis || data.data.delete_analysis || data.data.update_analysis
  if (impactAnalysisForTables?.related_tables) {
    const relatedTables = impactAnalysisForTables.related_tables
    const childTables = relatedTables.referenced_by && relatedTables.referenced_by.length > 0
      ? relatedTables.referenced_by.join(', ')
      : 'None'
    warningMessage += `🔗 Child Tables (Referenced by): ${childTables}\n`

    const parentTables = relatedTables.references && relatedTables.references.length > 0
      ? relatedTables.references.join(', ')
      : 'None'
    warningMessage += `🔗 Parent Tables (References): ${parentTables}\n`
    warningMessage += `\n`
  }

  warningMessage += "✅ Click 'Execute Query' button below to insert the data."
  return warningMessage
}

/**
 * Helper function to process INSERT queries
 */
function processInsertQuery(
  generatedQuery: string,
  data: any,
  setQueryExplanation: (msg: string) => void,
  setIsInsertBlocked: (blocked: boolean) => void,
  setQueryError: (error: string | null) => void
): void {
  const allWarnings: string[] = []
  const allRecommendations: string[] = []
  let insertTemplate = ""
  let hasWarnings = false

  // Extract table name from query or use insert_warning.table_name as fallback
  let tableName = extractTableNameFromInsert(generatedQuery, data.data.impact_analysis)
  if (!tableName && data.data?.insert_warning?.table_name) {
    tableName = data.data.insert_warning.table_name
  }

  let allColumns: any[] = []

  // Try to get columns from schema first (this has PK/FK information)
  if (tableName && data.data?.schema?.tables?.[tableName]) {
    allColumns = data.data.schema.tables[tableName]
    insertTemplate = buildInsertTemplate(tableName, allColumns)
  }

  // Also check if columns are provided in insert_warning (as fallback or additional source)
  if (allColumns.length === 0 && data.data?.insert_warning?.required_columns) {
    allColumns = data.data.insert_warning.required_columns
  }

  // Also check for all_columns in insert_warning if available
  if (data.data?.insert_warning?.all_columns && data.data.insert_warning.all_columns.length > allColumns.length) {
    allColumns = data.data.insert_warning.all_columns
  }

  // Process backend INSERT warning, passing schema columns for PK/FK enrichment
  // useBackendMessage=false means we'll build the message manually with PK/FK info
  const useBackendMessage = allColumns.length === 0 // Only use backend message if no schema columns
  const backendWarning = processInsertWarningFromBackend(data, allWarnings, allRecommendations, allColumns, useBackendMessage)

  // IMPORTANT: Only show detailed warnings if there are MISSING REQUIRED COLUMNS
  // backendWarning.hasWarnings is only true when missing_columns.length > 0
  if (backendWarning.hasWarnings) {
    hasWarnings = true  // Only true if missing required columns
    if (backendWarning.insertTemplate) {
      insertTemplate = backendWarning.insertTemplate
    }
  }

  // Process impact analysis warnings (FK constraints, multiple inserts, etc.)
  // These are informational but don't require detailed warning view
  // Only show them in detailed view if we're already showing missing columns warnings
  const tempWarnings: string[] = []
  const tempRecommendations: string[] = []
  const impactWarnings = processImpactAnalysisForInsert(data, tempWarnings, tempRecommendations)

  if (impactWarnings) {
    // Filter out database type restriction warnings (MySQL INSERT is now supported)
    const filteredImpactWarnings = tempWarnings.filter(w =>
      !w.includes("INSERT only allowed for PostgreSQL") &&
      !w.includes("only allowed for PostgreSQL")
    )

    // Only add impact warnings if we're already showing detailed view (missing columns)
    // Impact warnings alone don't trigger detailed view - they're just informational
    if (hasWarnings && filteredImpactWarnings.length > 0) {
      allWarnings.push(...filteredImpactWarnings)
      allRecommendations.push(...tempRecommendations)
    }
  }

  // Build warning message - only when there are actual warnings about missing columns
  let warningMessage = ""
  if (hasWarnings) {
    // Always use manually built message when we have schema columns with PK/FK info
    // Backend warning_message doesn't include PK/FK indicators
    if (allColumns.length > 0 || !data.data?.insert_warning?.warning_message) {
      warningMessage = buildInsertWarningMessageManually(
        allWarnings,
        allRecommendations,
        insertTemplate,
        allColumns,
        data
      )
    } else {
      // Fallback to backend message if no schema columns available
      warningMessage = data.data.insert_warning.warning_message
    }

    setQueryExplanation("INSERT query generated with advanced warnings. Please review all information before execution.")
  } else {
    setQueryExplanation("INSERT query generated. Click 'Execute Query' to insert the data.")
  }

  setIsInsertBlocked(true)
  setQueryError(hasWarnings ? warningMessage : null)
}

function isSimpleInsertEligibleForAutoExecution(generatedQuery: string, data: any): boolean {
  const normalizedQuery = generatedQuery.trim()
  const queryUpper = normalizedQuery.toUpperCase()
  const databaseType = String(data?.data?.database_type || "").toLowerCase()
  const insertWarning = data?.data?.insert_warning

  if (!queryUpper.startsWith("INSERT")) {
    return false
  }

  // SQLite and Elasticsearch have their own dedicated insert handling flows.
  if (databaseType === "sqlite" || databaseType === "elasticsearch") {
    return false
  }

  // Keep manual review when backend found missing required values or other insert issues.
  if (insertWarning?.has_warning) {
    return false
  }

  // Only auto-run simple INSERT ... VALUES statements, not INSERT ... SELECT or multi-statement SQL.
  const withoutTrailingSemicolon = normalizedQuery.replace(/;\s*$/, "")
  if (withoutTrailingSemicolon.includes(";")) {
    return false
  }

  if (!/\bVALUES\s*\(/i.test(withoutTrailingSemicolon)) {
    return false
  }

  if (/\bINSERT\s+INTO\b[\s\S]*\bSELECT\b/i.test(withoutTrailingSemicolon)) {
    return false
  }

  return true
}

/**
 * Helper function to build UPDATE warning message
 */
function buildUpdateWarningMessage(analysis: any, getRiskIndicator: (level: string) => string): string {
  let warningMessage = `\n 📊 Impact Analysis:\n`
  warningMessage += `• Target Table: ${analysis.target_table}\n`
  warningMessage += `• Estimated Rows Affected: ${analysis.estimated_rows_affected}\n`
  warningMessage += `• Has WHERE Clause: ${analysis.has_where_clause ? 'Yes' : 'No'}\n`
  warningMessage += `• Warning Level: ${analysis.warning_level} ${getRiskIndicator(analysis.warning_level)}\n\n`

  if (analysis.updated_columns && analysis.updated_columns.length > 0) {
    warningMessage += `📝 Columns Being Updated: ${analysis.updated_columns.join(', ')}\n\n`
  }

  if (analysis.related_tables) {
    const related = analysis.related_tables
    const childTables = related.referenced_by && related.referenced_by.length > 0
      ? related.referenced_by.join(', ')
      : 'None'
    warningMessage += `🔗 Child Tables (Referenced by): ${childTables}\n`

    const parentTables = related.references && related.references.length > 0
      ? related.references.join(', ')
      : 'None'
    warningMessage += `🔗 Parent Tables (References): ${parentTables}\n`
    warningMessage += `\n`
  }

  warningMessage += `💡 Safe Update Strategies:\n`
  warningMessage += `1. Use WHERE clause to limit affected rows\n`
  warningMessage += `2. Test with SELECT first to verify conditions\n`
  warningMessage += `3. Check foreign key constraints\n\n`
  warningMessage += `✅ Click 'Execute Query' button below to update the data after reviewing.`

  return warningMessage
}

export function DatabaseDashboard() {
  const router = useRouter()

  const generateCSV = (data: any[]): string => {
    if (!data || data.length === 0) return ""

    const columns = new Set<string>()
    for (const row of data) {
      for (const key of Object.keys(row)) {
        columns.add(key)
      }
    }

    const columnArray = Array.from(columns)
    const header = columnArray.join(",")
    const rows = data.map((row) =>
      columnArray
        .map((column) => {
          const value = row[column]
          if (value === null || value === undefined) return ""
          if (typeof value === "object") return `"${JSON.stringify(value).replaceAll('"', '""')}"`
          return `"${String(value).replaceAll('"', '""')}"`
        })
        .join(",")
    )

    return [header, ...rows].join("\n")
  }

  const downloadCSV = (content: string, filename: string) => {
    const blob = new Blob([content], { type: "text/csv;charset=utf-8;" })
    const link = document.createElement("a")
    const url = URL.createObjectURL(blob)
    link.setAttribute("href", url)
    link.setAttribute("download", filename)
    link.style.visibility = "hidden"
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }


  // Always call hooks at the top level
  const {
    connectionState,
    databaseTables,
    tablesLoading,
    fetchDatabaseTables,
    tableData,
    tableDataLoading,
    fetchTableData,
    tableSchema,
    tableSchemaLoading,
    fetchTableSchema,
    tablePagination,
    currentConnectionData,
    nlpProcessingState,
    resetConnection,
    connectionToken,
    processQuery,
    sessionRestored
  } = useDatabaseConnectionContext()
  const { modelConfig, isConfigured, saveModelConfig, resetModelConfig } = useModelConfigurationContext()
  const { user, accessToken, isAuthenticated, logout: logoutUser, updateProfile, authLoading } = useAuthContext()
  const { theme, setTheme } = useThemeContext()
  const [activeView, setActiveView] = useState("table")
  const [sidebarSection, setSidebarSection] = useState<"tables" | "history">("tables")
  const [searchQuery, setSearchQuery] = useState("")
  const [visibleTables, setVisibleTables] = useState<Record<string, boolean>>({})
  const [expandedTables, setExpandedTables] = useState<Record<string, boolean>>({})
  const [showUserDropdown, setShowUserDropdown] = useState(false)
  const [showProfilePanel, setShowProfilePanel] = useState(false)
  const [profileError, setProfileError] = useState<string | null>(null)
  const [profileSuccess, setProfileSuccess] = useState<string | null>(null)
  const [profileForm, setProfileForm] = useState({
    full_name: "",
    email: "",
    password: "",
    theme_preference: "light" as ThemeMode,
  })
  const [chatHistory, setChatHistory] = useState<UserChatHistoryEntry[]>([])
  const [chatHistoryLoading, setChatHistoryLoading] = useState(false)
  const [chatHistoryError, setChatHistoryError] = useState<string | null>(null)
  const [selectedHistoryEntry, setSelectedHistoryEntry] = useState<UserChatHistoryEntry | null>(null)
  const [activeHistoryMenuId, setActiveHistoryMenuId] = useState<string | null>(null)
  const [deletingHistoryId, setDeletingHistoryId] = useState<string | null>(null)
  const [selectedElasticsearchIndex, setSelectedElasticsearchIndex] = useState<string>("")
  const [sandboxModeEnabled, setSandboxModeEnabled] = useState(false)
  const [isSidebarOpen, setIsSidebarOpen] = useState(true)

  // NLP state
  const [nlpQuery, setNlpQuery] = useState("")
  const [displayedQuestion, setDisplayedQuestion] = useState("") // Store the question that was asked
  const [generatedSQL, setGeneratedSQL] = useState("")
  const [queryResult, setQueryResult] = useState<any[]>([])
  const [queryExplanation, setQueryExplanation] = useState("")
  const [showNLPResults, setShowNLPResults] = useState(false)
  const [queryError, setQueryError] = useState<string | null>(null)
  const [queryResultPage, setQueryResultPage] = useState(1)
  const [queryResultLimit] = useState(10) // 10 rows per page
  const [graphData, setGraphData] = useState<any>(null) // For Neo4j graph visualization
  const [currentConnection, setCurrentConnection] = useState<any>(null) // Store current connection for expansion
  const [isInsertBlocked, setIsInsertBlocked] = useState(false) // Track if INSERT query was blocked
  const [isExecutingInsert, setIsExecutingInsert] = useState(false) // Track INSERT execution state
  const [isUpdateBlocked, setIsUpdateBlocked] = useState(false) // Track if UPDATE query was blocked
  const [isExecutingUpdate, setIsExecutingUpdate] = useState(false) // Track UPDATE execution state
  const [isGeneratingQuery, setIsGeneratingQuery] = useState(false) // Track query generation loading state
  const [isVagueQuery, setIsVagueQuery] = useState(false) // Track if query is vague (not real SQL)
  const [relationshipExplanation, setRelationshipExplanation] = useState<any>(null) // Store relationship explanation
  const [showRelationshipView, setShowRelationshipView] = useState(false) // Track if showing relationship view
  const [isNeo4jWriteBlocked, setIsNeo4jWriteBlocked] = useState(false) // Track if Neo4j write query was blocked (requires confirmation)
  const [isExecutingNeo4jWrite, setIsExecutingNeo4jWrite] = useState(false) // Track Neo4j write execution state
  const [clarificationOptions, setClarificationOptions] = useState<any>(null) // Store clarification options when intent is unclear
  const [showClarificationView, setShowClarificationView] = useState(false) // Track if showing clarification view
  const [queryExplanationDetail, setQueryExplanationDetail] = useState<string>("") // Store detailed explanation from API
  const [isExplanationExpanded, setIsExplanationExpanded] = useState(false) // Track if explanation section is expanded

  useEffect(() => {
    if (user) {
      setProfileForm({
        full_name: user.full_name,
        email: user.email,
        password: "",
        theme_preference: user.theme_preference ?? "light",
      })
    }
  }, [user])

  // Clear NLP state when Elasticsearch index changes
  useEffect(() => {
    if (currentConnectionData?.channel === 'elasticsearch') {
      setNlpQuery("")
      setDisplayedQuestion("")
      setShowNLPResults(false)
      setQueryResult([])
      setGeneratedSQL("")
      setQueryExplanation("")
      setQueryError(null)
    }
  }, [selectedElasticsearchIndex, currentConnectionData?.channel])

  // Ref for scrolling to results section
  const mainContentRef = useRef<HTMLElement>(null)

  /**
   * Helper function to scroll to bottom of the main content area
   * Used to automatically show generated query results to the user
   */
  const scrollToBottom = useCallback(() => {
    setTimeout(() => {
      if (mainContentRef.current) {
        // Scroll the main container to bottom
        mainContentRef.current.scrollTo({
          top: mainContentRef.current.scrollHeight,
          behavior: 'smooth'
        })
      } else {
        // Fallback: scroll window to bottom if ref is not available
        window.scrollTo({
          top: document.documentElement.scrollHeight,
          behavior: 'smooth'
        })
      }
    }, 100)
  }, [])

  const fetchChatHistory = useCallback(async () => {
    if (!accessToken) return
    setChatHistoryLoading(true)
    setChatHistoryError(null)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.CHAT_HISTORY}`, {
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      })
      if (!response.ok) {
        let message = "Failed to fetch chat history"
        try {
          const errorData = await response.json()
          message = errorData.detail || errorData.message || message
        } catch {
          // Ignore JSON parse errors for fallback message
        }
        throw new Error(message)
      }
      const data = await response.json()
      setChatHistory(data)
    } catch (error) {
      console.error("Chat history load error:", error)
      setChatHistoryError(error instanceof Error ? error.message : "Failed to load chat history")
    } finally {
      setChatHistoryLoading(false)
    }
  }, [accessToken])

  const saveChatHistoryEntry = useCallback(async (entry: {
    question: string
    generated_sql?: string | null
    response_summary?: string | null
    database_type?: string | null
    status: "success" | "error" | "warning" | "info"
  }) => {
    if (!accessToken) {
      setChatHistoryError("Sign in again to save chat history.")
      return
    }
    try {
      setChatHistoryError(null)
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.CHAT_HISTORY}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify(entry),
      })
      if (!response.ok) {
        let message = "Failed to save chat history"
        try {
          const errorData = await response.json()
          message = errorData.detail || errorData.message || message
        } catch {
          // Ignore JSON parse errors for fallback message
        }
        throw new Error(message)
      }
      const savedEntry = await response.json()
      setChatHistory((prev) => [savedEntry, ...prev.filter((existing) => existing.id !== savedEntry.id)].slice(0, 50))
    } catch (error) {
      console.error("Chat history save error:", error)
      setChatHistoryError(error instanceof Error ? error.message : "Failed to save chat history")
    }
  }, [accessToken])

  const deleteChatHistoryEntry = useCallback(async (entryId: string) => {
    if (!accessToken) return

    try {
      setDeletingHistoryId(entryId)
      setChatHistoryError(null)
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.CHAT_HISTORY}/${entryId}`, {
        method: "DELETE",
        headers: {
          Authorization: `Bearer ${accessToken}`,
        },
      })

      if (!response.ok) {
        let message = "Failed to delete chat history entry"
        try {
          const errorData = await response.json()
          message = errorData.detail || errorData.message || message
        } catch {
          // Ignore JSON parse errors for fallback message
        }
        throw new Error(message)
      }

      setChatHistory((prev) => prev.filter((entry) => entry.id !== entryId))
      if (selectedHistoryEntry?.id === entryId) {
        setSelectedHistoryEntry(null)
      }
      setActiveHistoryMenuId(null)
    } catch (error) {
      console.error("Chat history delete error:", error)
      setChatHistoryError(error instanceof Error ? error.message : "Failed to delete chat history entry")
    } finally {
      setDeletingHistoryId(null)
    }
  }, [accessToken, selectedHistoryEntry])

  const applyHistoryEntryToView = useCallback(async (entry: UserChatHistoryEntry) => {
    setSelectedHistoryEntry(entry)
    setDisplayedQuestion(entry.question)
    setNlpQuery(entry.question)
    setGeneratedSQL(entry.generated_sql ?? "")
    setQueryResult([])
    setQueryResultPage(1)
    setGraphData(null)
    setRelationshipExplanation(null)
    setShowRelationshipView(false)
    setClarificationOptions(null)
    setShowClarificationView(false)
    setIsInsertBlocked(false)
    setIsUpdateBlocked(false)
    setIsNeo4jWriteBlocked(false)
    setIsVagueQuery(false)
    setIsExplanationExpanded(false)

    if (entry.status === "error") {
      setQueryError(entry.response_summary ?? "This saved query returned an error.")
      setQueryExplanation("")
      setQueryExplanationDetail("")
    } else {
      setQueryError(null)
      setQueryExplanation(entry.response_summary ?? "Saved history entry loaded.")
      setQueryExplanationDetail(entry.response_summary ?? "")
    }

    setShowNLPResults(Boolean(entry.generated_sql || entry.response_summary || entry.question))
    if (!isSafeReplayQuery(entry.generated_sql) || !connectionToken) {
      return
    }

    try {
      const savedSql = entry.generated_sql ?? ""
      setIsGeneratingQuery(true)
      const response = await fetch(
        `${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.QUERY_EXECUTOR.EXECUTE}?sql_query=${encodeURIComponent(savedSql)}&limit=100`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${connectionToken}`,
          },
        }
      )

      const responseData = await response.json()
      if (!response.ok || !responseData.success) {
        throw new Error(responseData.detail || responseData.message || "Failed to load saved history result")
      }

      setQueryResult(responseData.data?.results || [])
      setGraphData(responseData.data?.graph_data || null)
      setQueryError(null)
      setQueryExplanation(entry.response_summary ?? responseData.message ?? "Saved history entry loaded.")
      setQueryExplanationDetail(entry.response_summary ?? "")
      setShowNLPResults(true)
    } catch (error) {
      console.error("History replay error:", error)
      setQueryResult([])
      setGraphData(null)
      setQueryError(error instanceof Error ? error.message : "Failed to load saved history result")
      setQueryExplanation("")
      setQueryExplanationDetail("")
    } finally {
      setIsGeneratingQuery(false)
    }
  }, [connectionToken])

  const handleThemeToggle = useCallback(async () => {
    const nextTheme: ThemeMode = theme === "dark" ? "light" : "dark"
    setTheme(nextTheme)
    setProfileForm((prev) => ({ ...prev, theme_preference: nextTheme }))

    if (!user) return

    try {
      await updateProfile({ theme_preference: nextTheme })
    } catch (error) {
      console.error("Theme preference sync error:", error)
    }
  }, [theme, setTheme, user, updateProfile])

  useEffect(() => {
    if (isAuthenticated && accessToken) {
      fetchChatHistory()
    }
  }, [isAuthenticated, accessToken, fetchChatHistory])

  useEffect(() => {
    if (chatHistory.length === 0) {
      setSelectedHistoryEntry(null)
      return
    }

    const stillExists = selectedHistoryEntry
      ? chatHistory.find((entry) => entry.id === selectedHistoryEntry.id)
      : null

    if (stillExists) {
      setSelectedHistoryEntry(stillExists)
      return
    }

    setSelectedHistoryEntry(chatHistory[0])
  }, [chatHistory, selectedHistoryEntry])

  useEffect(() => {
    const handleHistoryMenuClose = () => setActiveHistoryMenuId(null)

    if (!activeHistoryMenuId) {
      return
    }

    document.addEventListener("click", handleHistoryMenuClose)
    return () => document.removeEventListener("click", handleHistoryMenuClose)
  }, [activeHistoryMenuId])

  // Handle logout functionality
  const handleLogout = async () => {
    // 1. Call backend to revoke tokens (Secure Logout)
    if (connectionToken) {
      try {
        await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.LOGOUT}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${connectionToken}`
          },
          body: JSON.stringify({
            access_token: connectionToken,
            refresh_token: undefined // We'll add full refresh token support later
          })
        })
      } catch (e) {
        console.error("Logout warning: Failed to revoke token on server", e)
        // We continue with local logout anyway so user isn't stuck
      }
    }

    // 2. Client-side cleanup
    // Reset connection state
    resetConnection()
    // Reset model configuration (clear from localStorage and state)
    resetModelConfig()
    logoutUser()
    // Navigate back to connection page
    router.push("/login")
    setShowUserDropdown(false)
  }

  // Handle profile click
  const handleProfileClick = () => {
    setProfileError(null)
    setProfileSuccess(null)
    setShowProfilePanel(true)
    setShowUserDropdown(false)
  }

  const handleProfileSave = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setProfileError(null)
    setProfileSuccess(null)

    try {
      const updatedUser = await updateProfile({
        full_name: profileForm.full_name.trim(),
        email: profileForm.email.trim(),
        password: profileForm.password.trim() || undefined,
        theme_preference: profileForm.theme_preference,
      })

      setTheme(updatedUser.theme_preference)
      setProfileForm((prev) => ({ ...prev, password: "" }))
      setProfileSuccess("Profile updated successfully.")
    } catch (error) {
      setProfileError(error instanceof Error ? error.message : "Failed to update profile")
    }
  }

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (showUserDropdown) {
        const target = event.target as Element
        if (!target.closest('.user-dropdown-container')) {
          setShowUserDropdown(false)
        }
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [showUserDropdown])

  // Load tables when connection state changes or on component mount
  useEffect(() => {
    // Only fetch tables if we have a successful connection and connection data
    if (connectionState.status === "success" && currentConnectionData) {
      fetchDatabaseTables(currentConnectionData)
      setCurrentConnection(currentConnectionData) // Store connection for graph expansion
    }
    // Tables will be cleared automatically by the hook when connection is reset
  }, [connectionState.status, currentConnectionData, fetchDatabaseTables])

  // Update visible tables state when tables are loaded
  useEffect(() => {
    const initialVisibleState: Record<string, boolean> = {}
    const initialExpandedState: Record<string, boolean> = {}
    for (const table of databaseTables) {
      initialVisibleState[table.name] = true
      initialExpandedState[table.name] = false // Initially collapsed
    }
    setVisibleTables(initialVisibleState)
    setExpandedTables(initialExpandedState)

    // Set default Elasticsearch index based on connection data or first table
    if (currentConnectionData?.channel === 'elasticsearch' && databaseTables.length > 0) {
      // First, try to use the database field from connection data
      const desiredIndex = currentConnectionData.database
      const foundIndex = databaseTables.find(table => table.name === desiredIndex)

      if (foundIndex) {
        // Use the index specified in connection data
        setSelectedElasticsearchIndex(desiredIndex)
        console.log(`Selected Elasticsearch index from connection data: ${desiredIndex}`)
      } else {
        // Fallback to first table if desired index not found
        setSelectedElasticsearchIndex(prev => prev || databaseTables[0].name)
        console.log(`Desired index '${desiredIndex}' not found, using first table: ${databaseTables[0].name}`)
      }
    }
  }, [databaseTables, currentConnectionData])

  // Ensure activeView is set to "table" for Elasticsearch (no schema view for ES)
  useEffect(() => {
    if (currentConnectionData?.channel === 'elasticsearch' && activeView === 'schema') {
      setActiveView('table')
    }
  }, [currentConnectionData?.channel, activeView])

  // Check if we have valid connection data, if not redirect to home
  // IMPORTANT: Only redirect after session has been restored to avoid premature redirects on page reload
  useEffect(() => {
    // Wait for session restoration to complete
    if (!sessionRestored) return

    if (!isAuthenticated) {
      router.push("/login")
      return
    }

    // After restoration, if we still don't have valid connection, redirect
    if (connectionState.status !== "success" || !currentConnectionData) {
      console.log('[Dashboard] No valid connection after session restore, redirecting to home')
      // Reset model configuration when connection is lost
      resetModelConfig()
      router.push("/login")
    } else {
      console.log('[Dashboard] Valid connection found, staying on dashboard')
    }
  }, [connectionState.status, currentConnectionData, isAuthenticated, router, resetModelConfig, sessionRestored])

  // Handle scroll indicators for tables
  useEffect(() => {
    const handleScrollIndicators = () => {
      for (const table of databaseTables) {
        const container = document.querySelector(`[data-table="${table.name}"]`) as HTMLElement
        if (!container) {
          continue
        }

        const scrollLeft = container.scrollLeft
        const scrollWidth = container.scrollWidth
        const clientWidth = container.clientWidth

        const leftIndicator = document.getElementById(`scroll-left-${table.name}`)
        const rightIndicator = document.getElementById(`scroll-right-${table.name}`)

        updateScrollIndicator(leftIndicator, scrollLeft > 0)
        updateScrollIndicator(rightIndicator, scrollLeft < scrollWidth - clientWidth)
      }
    }

    // Add scroll listeners to all table containers
    for (const table of databaseTables) {
      const container = document.querySelector(`[data-table="${table.name}"]`) as HTMLElement
      if (container) {
        container.addEventListener('scroll', handleScrollIndicators)
      }
    }

    // Initial check
    handleScrollIndicators()

    // Cleanup
    return () => {
      for (const table of databaseTables) {
        const container = document.querySelector(`[data-table="${table.name}"]`) as HTMLElement
        if (container) {
          container.removeEventListener('scroll', handleScrollIndicators)
        }
      }
    }
  }, [databaseTables, expandedTables])

  // Sidebar tables - show all tables (for Elasticsearch, show all indices)
  const sidebarTables = databaseTables.filter(table =>
    table.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // Main content tables - for Elasticsearch, only show the selected index
  const filteredTables = databaseTables.filter(table => {
    const matchesSearch = table.name.toLowerCase().includes(searchQuery.toLowerCase())

    // For Elasticsearch, only show the selected index
    if (currentConnectionData?.channel === 'elasticsearch') {
      return matchesSearch && table.name === selectedElasticsearchIndex
    }

    return matchesSearch
  })

  // Show error state if context is not available
  if (!connectionState || !currentConnectionData) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4" style={{ backgroundColor: 'rgba(32, 34, 36, 0.3)' }}>
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl p-8 max-w-md w-full text-center">
          <h2 className="text-2xl font-bold text-white mb-4">Loading...</h2>
          <p className="text-white/80 mb-6">
            Setting up your database connection...
          </p>
        </div>
      </div>
    )
  }


  // Helper: Generate smart pagination page numbers - use the helper function
  const generatePageNumbers = generatePageNumbersHelper

  // Helper: Reset query state
  const resetQueryState = () => {
    setQueryResult([])
    setQueryError(null)
    setGeneratedSQL("")
    setQueryExplanation("")
    setQueryResultPage(1)
    setGraphData(null)
    setIsInsertBlocked(false)
    setIsExecutingInsert(false)
    setIsUpdateBlocked(false)
    setIsExecutingUpdate(false)
    setIsNeo4jWriteBlocked(false)
    setIsExecutingNeo4jWrite(false)
    setIsVagueQuery(false) // Reset vague query flag
    setRelationshipExplanation(null)
    setShowRelationshipView(false)
    // Clear clarification view when starting a new query
    setClarificationOptions(null)
    setShowClarificationView(false)
    setQueryExplanationDetail("") // Reset detailed explanation
    setIsExplanationExpanded(false) // Reset expansion state
  }

  // Helper: Build SQLite request (NOW USES LLM! ✅)
  const buildSQLiteRequest = async (formData: FormData) => {
    const API_BASE_URL = API_CONFIG.BASE_URL

    // Prepare headers
    const headers: Record<string, string> = {
      "Authorization": `Bearer ${connectionToken}`
    }

    // ✅ LLM API Key Token Injection
    if (modelConfig && modelConfig.apiKey) {
      headers["X-AI-Token"] = modelConfig.apiKey
    }

    // Use LLM-powered endpoint instead of pattern matching
    return await fetch(`${API_BASE_URL}/api/v1/query-generation/generate-and-execute-sqlite`, {
      method: "POST",
      headers,
      body: formData,
    })
  }

  // Helper: Build regular database request

  // Helper: Process DELETE analysis - REMOVED (using processSafetyWarning instead)

  // Helper function to get risk indicator - simple and clean
  const getRiskIndicator = (warningLevel: string) => {
    switch (warningLevel?.toUpperCase()) {
      case 'CRITICAL': return '🔴'
      case 'HIGH': return '🔴'
      case 'MEDIUM': return '🟡'
      case 'LOW': return '🟢'
      default: return '⚠️'
    }
  }

  // Helper: Process safety warning
  const processSafetyWarning = (data: any) => {
    console.log("🚨 processSafetyWarning called with data:", {
      hasData: !!data,
      hasDataData: !!data?.data,
      safetyWarning: data?.data?.safety_warning,
      executionBlocked: data?.data?.execution_blocked,
      generatedQuery: data?.data?.generated_query?.substring(0, 100),
      impactAnalysis: data?.data?.impact_analysis?.operation_type
    })

    const generatedQuery = data.data.generated_query || ""
    const esQueryTypes = detectElasticsearchQueryTypes(generatedQuery)
    const isElasticsearchUpdate = esQueryTypes.isElasticsearchUpdate
    const isElasticsearchDelete = esQueryTypes.isElasticsearchDelete
    const isElasticsearchInsert = esQueryTypes.isElasticsearchInsert
    const isElasticsearchCreateIndex = esQueryTypes.isElasticsearchCreateIndex
    const queryUpper = esQueryTypes.queryUpper


    console.log("🔍 Elasticsearch Operation Detection:", {
      isElasticsearchUpdate,
      isElasticsearchDelete,
      isElasticsearchInsert,
      isElasticsearchCreateIndex,
      hasImpactAnalysis: !!data.data.impact_analysis,
      operationType: data.data.impact_analysis?.operation_type
    })

    // If this is an Elasticsearch UPDATE query, handle it specially
    console.log("🔍 Checking for Elasticsearch UPDATE query...")
    console.log("isElasticsearchUpdate:", isElasticsearchUpdate)
    console.log("Has impact_analysis:", !!data.data.impact_analysis)
    console.log("Generated query:", generatedQuery.substring(0, 100))

    if (isElasticsearchUpdate && data.data?.impact_analysis?.operation_type === 'UPDATE') {
      console.log("✅ Elasticsearch UPDATE detected! Using backend warning message...")
      handleElasticsearchUpdate(data, setQueryExplanation, setIsUpdateBlocked, setIsInsertBlocked, setQueryError, setQueryResult)
      console.log('Elasticsearch UPDATE Warning Set:', {
        backend_warning: data.data.warning_message,
        operation_type: data.data.impact_analysis?.operation_type
      })
      return // Exit early for Elasticsearch UPDATE
    }

    // If this is an Elasticsearch INSERT query, handle it specially
    // Fall back to handling even if impact_analysis is missing to prevent auto-execution
    if (isElasticsearchInsert) {
      console.log("✅ Elasticsearch INSERT detected! Using backend warning message...")
      handleElasticsearchInsert(data, setQueryExplanation, setIsInsertBlocked, setIsUpdateBlocked, setQueryError, setQueryResult)
      console.log('Elasticsearch INSERT Warning Set:', {
        backend_warning: data.data.warning_message,
        operation_type: data.data.impact_analysis?.operation_type
      })
      return // Exit early for Elasticsearch INSERT
    }

    // If this is an Elasticsearch CREATE INDEX query, handle it specially
    if (isElasticsearchCreateIndex) {
      console.log("✅ Elasticsearch CREATE INDEX detected! Showing query with warnings...")
      handleElasticsearchCreateIndex(data, setQueryExplanation, setIsUpdateBlocked, setIsInsertBlocked, setQueryError, setQueryResult, setQueryExplanationDetail, setIsExplanationExpanded)
      console.log('Elasticsearch CREATE INDEX Handled:', {
        has_warning: !!data.data.warning_message,
        warning_message: data.data.warning_message,
        execution_blocked: data.data.execution_blocked,
        safety_warning: data.data.safety_warning
      })
      return // Exit early for Elasticsearch CREATE INDEX
    }

    // Handle UPDATE queries with requires_confirmation (new flow)
    const isUpdateQuery = generatedQuery.toUpperCase().trim().startsWith("UPDATE")
    if (isUpdateQuery && data.data.requires_confirmation) {
      console.log("✅ UPDATE query requires confirmation - showing inline warning")
      const warningMsg = data.data.warning_message ||
        "⚠️ UPDATE operation detected - This will modify your database. Please review and confirm."

      setQueryExplanation("UPDATE operation requires confirmation.")
      // Store detailed explanation from API if available
      if (data.data.explanation) {
        setQueryExplanationDetail(data.data.explanation)
      } else {
        setQueryExplanationDetail("")
      }
      setIsExplanationExpanded(false)
      setQueryError(warningMsg)
      setQueryResult([])
      setIsUpdateBlocked(true)
      setIsNeo4jWriteBlocked(false)
      setIsInsertBlocked(false)

      console.log('UPDATE Operation - Confirmation Required:', {
        database_type: data.data.database_type,
        requires_confirmation: data.data.requires_confirmation,
        operation_type: data.data.operation_type,
        has_warning_message: !!data.data.warning_message
      })
      return // Exit early to show inline warning
    }

    // Handle Neo4j write operations (DELETE, CREATE, MERGE, SET, REMOVE)
    const isNeo4jDatabase = data.data.database_type === 'neo4j'
    const hasNeo4jWriteOps = generatedQuery.toUpperCase().includes('DELETE') ||
      generatedQuery.toUpperCase().includes('CREATE') ||
      generatedQuery.toUpperCase().includes('MERGE') ||
      generatedQuery.toUpperCase().includes('SET') ||
      generatedQuery.toUpperCase().includes('REMOVE')

    // Check if this requires confirmation (new flow) or is blocked (old flow)
    if (isNeo4jDatabase && hasNeo4jWriteOps) {
      if (data.data.requires_confirmation) {
        // New flow: Show inline warning (like INSERT/UPDATE)
        console.log("✅ Neo4j write operation requires confirmation - showing inline warning")
        const warningMsg = data.data.warning_message ||
          "⚠️ This Neo4j write operation will modify your database. Please review and confirm."

        setQueryExplanation("Neo4j write operation requires confirmation.")
        // Store detailed explanation from API if available
        if (data.data.explanation) {
          setQueryExplanationDetail(data.data.explanation)
        } else {
          setQueryExplanationDetail("")
        }
        setIsExplanationExpanded(false)
        setQueryError(warningMsg)
        setQueryResult([])
        setIsNeo4jWriteBlocked(true)
        setIsUpdateBlocked(false)
        setIsInsertBlocked(false)

        console.log('Neo4j Write Operation - Confirmation Required:', {
          database_type: data.data.database_type,
          requires_confirmation: data.data.requires_confirmation,
          operation_type: data.data.operation_type,
          has_warning_message: !!data.data.warning_message
        })
        return // Exit early to show inline warning
      } else if (data.data.execution_blocked) {
        // Old flow: Blocked completely
        console.log("✅ Neo4j write operation detected! Using backend warning message...")
        const warningMsg = data.data.warning_message ||
          "⚠️ Neo4j write operations are blocked for safety. Only read-only queries (MATCH, RETURN) are allowed."

        setQueryExplanation("Neo4j write operation blocked for safety. Only read-only queries are executed automatically.")
        setIsUpdateBlocked(false)
        setIsInsertBlocked(false)
        setQueryError(warningMsg)
        setQueryResult([])

        console.log('Neo4j Write Operation Warning Set:', {
          database_type: data.data.database_type,
          execution_blocked: data.data.execution_blocked,
          safety_warning: data.data.safety_warning,
          has_warning_message: !!data.data.warning_message
        })
        return // Exit early for Neo4j write operations
      }
    }

    // Check for DDL operations (CREATE, DROP, ALTER, TRUNCATE)
    const isDDL = queryUpper.startsWith("CREATE") || queryUpper.startsWith("DROP") ||
      queryUpper.startsWith("ALTER") || queryUpper.startsWith("TRUNCATE")

    if (isDDL) {
      // Handle DDL operations with warnings
      const analysis = data.data.impact_analysis
      const operation = queryUpper.split(/\s+/)[0]
      const warningMessage = buildDDLWarningMessage(analysis, operation, getRiskIndicator)

      setQueryExplanation(`${operation} operation generated with safety warnings. Please review all information before execution.`)
      setIsUpdateBlocked(true)
      setIsInsertBlocked(false)
      setQueryError(warningMessage)
      setQueryResult([])

      console.log('DDL Warning Set:', {
        operation: operation,
        target_table: analysis?.target_table,
        risk_level: analysis?.risk_level,
        safety_score: analysis?.safety_score
      })
      return
    }

    const isInsert = queryUpper.startsWith("INSERT") ||
      generatedQuery.toLowerCase().includes('"doc"') ||
      generatedQuery.toLowerCase().includes('"document"')

    console.log("🔍 INSERT Detection Debug:", {
      queryUpper: queryUpper.substring(0, 50),
      generatedQuery: generatedQuery.substring(0, 100),
      startsWithInsert: queryUpper.startsWith("INSERT"),
      hasDocPattern: generatedQuery.toLowerCase().includes('"doc"'),
      hasDocumentPattern: generatedQuery.toLowerCase().includes('"document"'),
      isInsert: isInsert,
      impactAnalysis: data.data.impact_analysis?.operation_type
    })

    if (isInsert) {
      const shouldAutoExecuteSimpleInsert = isSimpleInsertEligibleForAutoExecution(generatedQuery, data)

      processInsertQuery(
        generatedQuery,
        data,
        setQueryExplanation,
        setIsInsertBlocked,
        setQueryError
      )

      if (shouldAutoExecuteSimpleInsert) {
        console.log("✅ Simple INSERT detected - executing automatically")
        setQueryExplanation("Simple INSERT detected. Executing data insert automatically...")
        setQueryError(null)
        setIsInsertBlocked(false)
        setQueryResult([])
        void handleExecuteInsert()
        return
      }
    } else {
      // Handle DELETE and UPDATE operations
      // Check for Elasticsearch DELETE queries (JSON format)
      const isElasticsearchDelete = generatedQuery.toLowerCase().includes('delete_by_query')
      // Check for Elasticsearch UPDATE queries (JSON format)
      const isElasticsearchUpdate = generatedQuery.toLowerCase().includes('update_by_query') || generatedQuery.toLowerCase().includes('"script"')
      // Check for Neo4j DELETE queries (MATCH ... DELETE, DETACH DELETE)
      const isNeo4jDelete = generatedQuery.toUpperCase().includes('DELETE') &&
        (generatedQuery.toUpperCase().includes('MATCH') ||
          generatedQuery.toUpperCase().includes('DETACH'))
      const isDelete = generatedQuery.toUpperCase().trim().startsWith("DELETE") || isElasticsearchDelete || isNeo4jDelete
      const isUpdate = generatedQuery.toUpperCase().trim().startsWith("UPDATE") || isElasticsearchUpdate

      let warningMessage = data.data.warning_message || "Query blocked by safety restrictions"

      // Build detailed warning message for DELETE/UPDATE operations
      // Handle both PostgreSQL (impact_analysis) and SQLite (delete_analysis/update_analysis) formats
      if (isDelete && (data.data.delete_analysis || data.data.impact_analysis)) {
        // Check if this is Elasticsearch DELETE query
        if (isElasticsearchDelete && data.data.impact_analysis) {
          // Elasticsearch-specific DELETE warnings
          const esAnalysis = data.data.impact_analysis
          warningMessage = `🛡️ Safety Warning - Elasticsearch DELETE Query Blocked\n\n`
          warningMessage += `🚨 DELETE Operation Safety Analysis:\n\n`
          warningMessage += `📊 Impact Analysis:\n`
          warningMessage += `• Target: ${esAnalysis?.target || 'Elasticsearch documents'}\n`
          warningMessage += `• Estimated Documents Affected: ${esAnalysis?.estimated_affected || 0}\n`
          warningMessage += `• Safety Score: ${esAnalysis?.safety_score || 0}/100\n`
          warningMessage += `• Risk Level: ${esAnalysis?.risk_level || 'HIGH'} ${getRiskIndicator(esAnalysis?.risk_level)}\n\n`

          if (esAnalysis?.message) {
            warningMessage += `${esAnalysis.message}\n\n`
          }

          warningMessage += `🔒 Safety Guidelines:\n`
          warningMessage += `• This DELETE query was generated but NOT executed\n`
          warningMessage += `• Only a preview of affected documents is shown\n`
          warningMessage += `• Your database data remains completely safe\n\n`
          warningMessage += `✅ No data was deleted. This is a preview only.`

          setQueryExplanation("DELETE query generated for Elasticsearch but blocked for safety. Only preview is shown.")
          setIsUpdateBlocked(false) // DELETE should not set UPDATE blocked
          setIsInsertBlocked(false) // Also ensure INSERT is not blocked
          setQueryError(warningMessage)
          setQueryResult([])

          console.log('Elasticsearch DELETE Warning Set:', {
            warningMessage: warningMessage?.substring(0, 100) + '...',
            estimated_affected: esAnalysis?.estimated_affected,
            safety_score: esAnalysis?.safety_score
          })
          return // Exit early for Elasticsearch DELETE
        }
      }

      // Note: Elasticsearch UPDATE is already handled at lines 443-460 with early return
      // This duplicate check has been removed to prevent duplicate warnings

      // Handle regular SQL-style DELETE
      if (isDelete && (data.data.delete_analysis || data.data.impact_analysis)) {
        const analysis = data.data.delete_analysis || data.data.impact_analysis
        warningMessage = buildDeleteWarningMessage(analysis, isElasticsearchDelete, getRiskIndicator)

        if (!isElasticsearchDelete) {
          setQueryExplanation("DELETE query generated but blocked for safety. Review the detailed analysis above.")
        }
      }

      // Handle UPDATE operations (both Elasticsearch and SQL)
      if (isUpdate && (data.data.update_analysis || data.data.impact_analysis) && !isElasticsearchDelete && !isElasticsearchUpdate) {
        const analysis = data.data.update_analysis || data.data.impact_analysis
        warningMessage = buildUpdateWarningMessage(analysis, getRiskIndicator)

        setQueryExplanation("UPDATE query generated with safety warnings. Please review all information before execution.")
        setIsUpdateBlocked(true)
        setIsInsertBlocked(false)
        setQueryError(warningMessage)
      } else if (isDelete) {
        // For DELETE queries, set appropriate flags (not UPDATE blocked)
        setIsUpdateBlocked(false)
        setIsInsertBlocked(false)
        setQueryError(warningMessage)
      } else {
        // For other operations, set queryError if we have execution_blocked or safety_warning
        setIsInsertBlocked(false)
        // Always show warning if execution is blocked or there's a safety warning
        if (data.data.execution_blocked || data.data.safety_warning) {
          setQueryError(warningMessage)
        } else if (warningMessage && warningMessage !== "Query blocked by safety restrictions") {
          // Only show non-default warnings for non-blocked queries
          setQueryError(warningMessage)
        }
      }

      // Debug log for DELETE warnings
      console.log('DELETE Warning Set:', {
        warningMessage: warningMessage?.substring(0, 100) + '...',
        hasWarning: !!warningMessage
      })
    }

    setQueryResult([])

    // Add debugging for safety warnings
    console.log('Dashboard safety warning detected:', {
      safety_warning: data.data.safety_warning,
      execution_blocked: data.data.execution_blocked,
      impact_analysis: data.data.impact_analysis,  // Contains all analysis data
      is_insert: isInsert,
      is_delete: generatedQuery.toUpperCase().trim().startsWith("DELETE"),
      is_update: generatedQuery.toUpperCase().trim().startsWith("UPDATE"),
      database_type: data.data.database_type,
      response_format: data.data.impact_analysis ? 'postgresql' : 'sqlite'
    })
  }

  // Helper: Process successful query
  const processSuccessfulQuery = (data: any) => {
    // Check if result contains warnings (for Neo4j write operations)
    const rows = data.data.rows || data.data.results || []
    const hasWarning = rows.some((row: any) => row.status === 'warning')

    if (hasWarning) {
      // Find the warning message
      const warningRow = rows.find((row: any) => row.status === 'warning')
      const warningMsg = warningRow?.message || 'Warning: Operation could not be completed'
      setQueryExplanation(`⚠️ ${warningMsg}`)
      setQueryError(null)
      setQueryExplanationDetail("") // Clear detailed explanation for warnings
      setIsExplanationExpanded(false)
    } else {
      // Set success message
      setQueryExplanation(`This query retrieves ${data.data.row_count || 0} rows from the ${currentConnectionData?.database} database.`)
      // Extract and store detailed explanation from API if available
      if (data.data.explanation) {
        setQueryExplanationDetail(data.data.explanation)
      } else {
        setQueryExplanationDetail("")
      }
      setIsExplanationExpanded(false) // Start collapsed
    }

    if (rows.length > 0) {
      setQueryResult(rows)
      setQueryError(null)

      // Set graph data if present and has_graph is true
      if (data.data.graph_data?.has_graph) {
        setGraphData(data.data.graph_data)
        console.log("Graph data detected:", data.data.graph_data)
      } else {
        // Clear graph data if not present or has_graph is false
        setGraphData(null)
      }
    } else {
      setQueryResult([])
      if (!hasWarning) {
        setQueryError("Query executed successfully but returned no results")
      }
      // Clear graph data if no rows
      setGraphData(null)
    }
  }

  // Handle NLP query generation
  const handleGenerateQuery = async (questionOverride?: string) => {
    // Use provided question or fall back to state
    const questionToUse = questionOverride || nlpQuery

    if (!questionToUse.trim() || !currentConnectionData || isGeneratingQuery) return

    try {
      // Store the question that will be displayed
      setDisplayedQuestion(questionToUse)

      // Set loading state
      setIsGeneratingQuery(true)
      setShowNLPResults(true)
      resetQueryState()
      setQueryError(null) // Clear any previous errors
      setIsVagueQuery(false) // Reset vague query flag when starting new query

      // Scroll to bottom to show generated results section
      scrollToBottom()

      const isSQLite = currentConnectionData.channel === "sqlite"
      console.log("🔌 Connection type:", currentConnectionData.channel)

      let responseData: any

      // Handle SQLite file upload separately
      if (isSQLite && currentConnectionData.sqliteFile) {
        console.log("📁 SQLite file upload mode - using file:", currentConnectionData.sqliteFile.name)
        const formData = new FormData()
        formData.append("file", currentConnectionData.sqliteFile)
        formData.append("question", questionToUse)

        // Add model_config if configured
        console.log('[DEBUG] SQLite Model Config Check:', {
          isConfigured,
          provider: modelConfig.provider,
          modelName: modelConfig.modelName,
          hasApiKey: !!modelConfig.apiKey
        })

        if (isConfigured && modelConfig.provider && modelConfig.modelName && modelConfig.apiKey) {
          console.log('[DEBUG] Adding provider to SQLite FormData (config handled by Token)')
          // Add provider explicitly as it's a separate form field in the endpoint
          formData.append("provider", modelConfig.provider)

          // model_config is NOT added here to avoid validation errors (empty api_key). 
          // It is reconstructed from the X-AI-Token header in the backend.
        } else {
          console.warn('[DEBUG] NOT adding model_config to SQLite - isConfigured:', isConfigured)
          // Provider will use default from backend .env (AI_PROVIDER) if not specified
          // formData.append("provider", "gemini")  // Optional: override default
        }

        formData.append("limit", "100")
        const response = await buildSQLiteRequest(formData)

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`)
        }
        responseData = await response.json()
      } else {
        // Handle regular database (PostgreSQL, MySQL, etc.) using unified hook

        // Validate Elasticsearch index selection
        let databaseName = currentConnectionData.database
        if (currentConnectionData.channel === 'elasticsearch') {
          if (!selectedElasticsearchIndex || selectedElasticsearchIndex.trim() === '') {
            const errorMsg = "Please select an Elasticsearch index before generating a query"
            console.error("❌ [ELASTICSEARCH]", errorMsg)
            setQueryError(errorMsg)
            setIsGeneratingQuery(false)
            return
          }
          databaseName = selectedElasticsearchIndex
          console.log(`🔍 [ELASTICSEARCH] Using selected index for query generation: ${selectedElasticsearchIndex}`)
        }

        // Prepare request using processQuery (best practice: token handles auth)
        const requestBody: any = {
          question: questionToUse,
          limit: 100,
          database_type: currentConnectionData.channel,
          // Pass selected Elasticsearch index to backend so queries execute against the correct index
          // This ensures that when the user switches indices, queries run on the newly selected index
          ...(currentConnectionData.channel === 'elasticsearch' && databaseName && {
            database: databaseName
          })
        }

        // Use processQuery which returns the DATA (DetailedResponse/NLPApiResponse)
        console.log('[DEBUG] Calling processQuery via Hook')
        responseData = await processQuery(requestBody)
      }

      // responseData is already populated (JSON object)
      const data = responseData


      // Handle API key errors and other top-level errors (success=false without error_details)
      if (!data.success && !data.data?.error_details) {
        // This handles cases like API_KEY_ERROR, LLM configuration errors, etc.
        const errorMessage = data.message || data.error || "An error occurred while processing your query"
        const errorCode = data.error_code || ""

        console.error("❌ API Error:", errorMessage, "Code:", errorCode)

        // Format error message for API key errors
        let formattedError = errorMessage
        if (errorCode === "API_KEY_ERROR" || errorMessage.includes("API key") || errorMessage.includes("LLM API key")) {
          formattedError = `🤖 AI Service Configuration Error\n\n${errorMessage}\n\n💡 Please configure your AI model settings:\n1. Go to the model configuration page (/model-config)\n2. Select a Model Provider (Groq, Gemini, or OpenAI)\n3. Select a valid Model Name\n4. Enter a valid API Key\n\nIf you've already configured it, please check that your API key is correct and has the necessary permissions.`
        }

        setQueryError(formattedError)
        setQueryResult([])
        // Set a placeholder SQL so the Query Result card shows (needed to display error)
        setGeneratedSQL("-- Error: Query generation failed")
        setQueryExplanation("An error occurred while generating the query. Please check the error message above and configure your model settings if needed.")
        setShowNLPResults(true)
        setIsInsertBlocked(false)
        setIsUpdateBlocked(false)
        setIsVagueQuery(false)
        void saveChatHistoryEntry({
          question: questionToUse,
          generated_sql: "-- Error: Query generation failed",
          response_summary: formattedError,
          database_type: currentConnectionData.channel,
          status: "error",
        })
        setIsGeneratingQuery(false)
        return
      }

      // FIRST: Check if this is a vague query (must be checked before error handling)
      // Vague queries can come with success=true or success=false, so check the flag first
      // Also check the actual content of generated_query for vague indicators
      const generatedQueryContent = data.data?.generated_sql || data.data?.generated_query || ""
      const vagueIndicators = ["too vague", "please specify", "which table", "which columns", "what conditions"]
      const isVagueByFlag = data.data?.is_vague_query === true
      const isVagueByContent = vagueIndicators.some(indicator =>
        generatedQueryContent.toLowerCase().includes(indicator)
      )

      if (isVagueByFlag || isVagueByContent) {
        setGeneratedSQL(generatedQueryContent)
        setIsVagueQuery(true)
        setQueryError(null)
        setQueryResult([])
        setQueryExplanation("")
        setIsInsertBlocked(false)
        setIsUpdateBlocked(false)
        setShowNLPResults(true)
        void saveChatHistoryEntry({
          question: questionToUse,
          generated_sql: generatedQueryContent,
          response_summary: "Prompt was too vague and needs clarification.",
          database_type: currentConnectionData.channel,
          status: "info",
        })
        return
      }

      // Handle case where success=false (API errors, configuration errors, etc.)
      if (!data.success) {
        // Check if this has error_details (execution errors)
        if (data.data?.error_details) {
          // IMPORTANT: Check if this is a safety-blocked query FIRST (before generic error handling)
          // Only route to safety warning if it's actually a safety issue, not just an execution error
          // Check for safety_warning flag OR warning_message (which indicates safety block)
          // Don't check execution_blocked alone, as that's set for all execution errors
          if (data.data.safety_warning === true || (data.data.warning_message && !data.data.error_details)) {
            console.log("🚨 Safety warning detected in error response - routing to processSafetyWarning")
            setGeneratedSQL(data.data.generated_query || "")
            setShowNLPResults(true)
            processSafetyWarning(data)
            return
          }

          // Check if this is a schema error or CREATE TABLE error - use the formatted message from backend
          const errorDetails = data.data.error_details
          const isSchemaError = data.error_code === "SCHEMA_ERROR" || errorDetails.error_type === "SCHEMA_ERROR"
          const isCreateTableError = data.error_code === "CREATE_TABLE_ERROR" || errorDetails.error_type === "CREATE_TABLE_ERROR"

          setGeneratedSQL(data.data.generated_query || "")
          setQueryResult([])
          setShowNLPResults(true)

          let errorMsg: string

          if (isSchemaError || isCreateTableError) {
            // For schema errors and CREATE TABLE errors, use the formatted message from backend (data.message)
            // This already includes the warning emoji, available tables, and suggestions
            // Ensure newlines are preserved (they should be \n characters from JSON)
            errorMsg = data.message || errorDetails.original_error || "Error occurred"
            // Ensure newlines are properly handled (JSON.parse should convert \n to actual newlines, but add safeguard)
            if (errorMsg && typeof errorMsg === 'string') {
              // Debug: Log to verify newlines
              console.log('🔍 Error message before processing:', errorMsg.substring(0, 100))
              console.log('🔍 Has newline character:', errorMsg.includes('\n'))
              console.log('🔍 Has escaped newline:', errorMsg.includes('\\n'))

              // Replace any escaped newlines with actual newlines (safeguard for double-escaped strings)
              // Handle both single and double escaped newlines
              errorMsg = errorMsg
                .replaceAll('\\\\n', '\n')  // Handle double-escaped \\n
                .replaceAll('\\n', '\n')     // Handle single-escaped \n

              // For CREATE TABLE errors, only show the first line
              if (isCreateTableError) {
                const firstLine = errorMsg.split('\n')[0]
                errorMsg = firstLine.trim()
              }

              // Verify we have newlines after processing
              console.log('🔍 Error message after processing:', errorMsg.substring(0, 100))
              console.log('🔍 Has newline after processing:', errorMsg.includes('\n'))
              console.log('🔍 Split count:', errorMsg.split('\n').length)
            }
          } else {
            // For other execution errors, format the error message nicely
            const originalError = errorDetails.original_error || data.message || "Query execution failed"
            errorMsg = `❌ Query Execution Error\n\n`
            errorMsg += `${originalError}\n\n`

            if (data.data.explanation) {
              errorMsg += `📝 Query Explanation:\n${data.data.explanation}\n\n`
            }

            errorMsg += `💡 This query was generated but failed to execute due to a database error.\n`
            errorMsg += `Please review the query and error message above, then try modifying your prompt or fix the query manually.`
          }

          setQueryError(errorMsg)
          setQueryExplanation(
            isCreateTableError
              ? "CREATE TABLE operations are not supported in this interface."
              : isSchemaError
                ? "The query references tables or columns that don't exist in the database."
                : "Query generation completed but execution failed. See error details below."
          )
          setIsInsertBlocked(false)
          setIsUpdateBlocked(false)
          setIsVagueQuery(false)
          void saveChatHistoryEntry({
            question: questionToUse,
            generated_sql: data.data.generated_query || "",
            response_summary: errorMsg,
            database_type: currentConnectionData.channel,
            status: "error",
          })
          return
        }

        // Handle API-level errors (no error_details) - like API_KEY_ERROR, configuration errors, etc.
        const errorMessage = data.message || data.error || "An error occurred while processing your query"
        const errorCode = data.error_code || ""

        console.error("❌ API Error (no error_details):", errorMessage, "Code:", errorCode)

        // Format error message for API key errors
        let formattedError = errorMessage
        if (errorCode === "API_KEY_ERROR" || errorMessage.includes("API key") || errorMessage.includes("LLM API key")) {
          formattedError = `🤖 AI Service Configuration Error\n\n${errorMessage}\n\n💡 Please configure your AI model settings:\n1. Go to the model configuration page (/model-config)\n2. Select a Model Provider (Groq, Gemini, or OpenAI)\n3. Select a valid Model Name\n4. Enter a valid API Key\n\nIf you've already configured it, please check that your API key is correct and has the necessary permissions.`
        }

        setQueryError(formattedError)
        setQueryResult([])
        // Set a placeholder SQL so the Query Result card shows (needed to display error)
        setGeneratedSQL("-- Error: Query generation failed")
        setQueryExplanation("An error occurred while generating the query. Please check the error message above and configure your model settings if needed.")
        setShowNLPResults(true)
        setIsInsertBlocked(false)
        setIsUpdateBlocked(false)
        setIsVagueQuery(false)
        void saveChatHistoryEntry({
          question: questionToUse,
          generated_sql: "-- Error: Query generation failed",
          response_summary: formattedError,
          database_type: currentConnectionData.channel,
          status: "error",
        })
        setIsGeneratingQuery(false)
        return
      }

      if (data.success && data.data) {
        // Check if this is a clarification request (intent unclear)
        if (data.data.intent === "ask_user" || data.data.clarification_needed) {
          console.log("❓ Clarification needed - showing options to user")
          setClarificationOptions(data.data.options || [])
          setShowClarificationView(true)
          setShowNLPResults(true)
          setGeneratedSQL("") // Clear any previous SQL
          setQueryResult([])
          setQueryError(null)
          setRelationshipExplanation(null)
          setShowRelationshipView(false)
          setIsInsertBlocked(false)
          setIsUpdateBlocked(false)
          setIsVagueQuery(false)
          return
        }

        // Check if this is a relationship explanation response
        if (data.data.intent === "relationship_explanation") {
          console.log("🔗 Relationship explanation detected")

          // Check if the relationship info contains an error
          if (data.data.relationship_info.type === "error") {
            console.error("❌ Relationship analysis error:", data.data.relationship_info.error)
            setQueryError(data.data.relationship_info.error || "Failed to analyze relationships")
            setShowNLPResults(true)
            setGeneratedSQL("")
            setQueryResult([])
          setRelationshipExplanation(null)
          setShowRelationshipView(false)
          setClarificationOptions(null)
          setShowClarificationView(false)
          setIsInsertBlocked(false)
          setIsUpdateBlocked(false)
          setIsVagueQuery(false)
          void saveChatHistoryEntry({
            question: questionToUse,
            generated_sql: "",
            response_summary: data.data.relationship_info.error || "Failed to analyze relationships",
            database_type: currentConnectionData.channel,
            status: "error",
          })
          return
        }

          setRelationshipExplanation(data.data.relationship_info)
          setShowRelationshipView(true)
          setShowNLPResults(true)
          setGeneratedSQL("") // Clear any previous SQL
          setQueryResult([])
          setQueryError(null)
          setClarificationOptions(null)
          setShowClarificationView(false)
          setIsInsertBlocked(false)
          setIsUpdateBlocked(false)
          setIsVagueQuery(false)
          setIsGeneratingQuery(false)
          // Clear the input field after displaying relationship explanation
          setNlpQuery("")
          void saveChatHistoryEntry({
            question: questionToUse,
            generated_sql: "",
            response_summary: data.data.relationship_info?.summary || "Relationship explanation generated",
            database_type: currentConnectionData.channel,
            status: "success",
          })
          return
        }

        // Handle different response formats for SQLite vs other databases
        if (isSQLite) {
          // SQLite endpoint returns different format
          const generatedSQL = data.data.generated_sql || data.data.generated_query || ""
          setGeneratedSQL(generatedSQL)

          // Note: Vague query check already handled above at line 2264
          setIsVagueQuery(false) // Ensure it's false for non-vague queries

          // Check for validation or execution errors
          if (data.data.validation_error || data.data.error_message || (!data.success && data.data?.error_details)) {
            // Check if this is a schema error - use the formatted message from backend
            const errorDetails = data.data.error_details
            const isSchemaError = data.error_code === "SCHEMA_ERROR" || errorDetails?.error_type === "SCHEMA_ERROR"

            let errorMsg: string
            if (isSchemaError) {
              // For schema errors, use the formatted message from backend (data.message)
              errorMsg = data.message || data.data.error_message || "Schema error occurred"
            } else {
              // For other errors, use the error message from data
              errorMsg = data.data.error_message || data.message || "Query validation or execution failed"
            }

            setQueryError(errorMsg)
            setQueryResult([])
            setQueryExplanation(isSchemaError
              ? "The query references tables or columns that don't exist in the database."
              : "Query was generated but failed validation or execution. See error details above.")
            setIsInsertBlocked(false)
            setIsUpdateBlocked(false)
            setIsVagueQuery(false)
            void saveChatHistoryEntry({
              question: questionToUse,
              generated_sql: generatedSQL,
              response_summary: errorMsg,
              database_type: currentConnectionData.channel,
              status: "error",
            })
            return
          }

          // Check if this is a safety-blocked query (DELETE/INSERT/UPDATE)
          if (data.data.safety_warning || data.data.execution_blocked) {
            // Use unified processSafetyWarning for all operations (DELETE/INSERT/UPDATE)
            processSafetyWarning(data)
          } else {
            // Successful SELECT query - check for warnings
            const rows = data.data.results || data.data.rows || []
            const hasWarning = rows.some((row: any) => row.status === 'warning')
            const warningRow = rows.find((row: any) => row.status === 'warning')

            if (hasWarning) {
              // Find the warning message
              const warningMsg = warningRow?.message || 'Warning: Operation could not be completed'
              setQueryExplanation(`⚠️ ${warningMsg}`)
              setQueryExplanationDetail("") // Clear detailed explanation for warnings
              setIsExplanationExpanded(false)
            } else {
              // Set success message
              setQueryExplanation(`Query executed successfully. Found ${data.data.row_count || 0} rows in ${data.data.execution_time_ms || 0}ms.`)
              // Extract and store detailed explanation from API if available
              if (data.data.explanation) {
                setQueryExplanationDetail(data.data.explanation)
              } else {
                setQueryExplanationDetail("")
              }
              setIsExplanationExpanded(false) // Start collapsed
            }

            setQueryResult(rows)
            setQueryError(null)
            void saveChatHistoryEntry({
              question: questionToUse,
              generated_sql: generatedSQL,
              response_summary: hasWarning
                ? warningRow?.message || "Warning returned from query"
                : `Returned ${data.data.row_count || rows.length || 0} rows successfully.`,
              database_type: currentConnectionData.channel,
              status: hasWarning ? "warning" : "success",
            })
          }
          // Clear the input field after displaying results (for SQLite)
          setIsGeneratingQuery(false)
          setNlpQuery("")
        } else {
          // Regular database response format
          setGeneratedSQL(data.data.generated_query || "")

          // Check for Elasticsearch query types
          const generatedQuery = data.data.generated_query || ""
          const esQueryTypes = detectElasticsearchQueryTypes(generatedQuery)
          const isElasticsearchUpdate = esQueryTypes.isElasticsearchUpdate
          const isElasticsearchDelete = esQueryTypes.isElasticsearchDelete
          const isElasticsearchCreateIndex = esQueryTypes.isElasticsearchCreateIndex
          const isElasticsearchInsert = esQueryTypes.isElasticsearchInsert


          // Check if this is a safety-blocked query OR an Elasticsearch write operation
          // Note: CREATE INDEX has execution_blocked=false, but we still need to handle it specially
          if (data.data.safety_warning || data.data.execution_blocked || isElasticsearchUpdate || isElasticsearchDelete || isElasticsearchCreateIndex || isElasticsearchInsert) {
            // Use unified processSafetyWarning for all operations
            console.log("🔒 Safety warning or Elasticsearch operation detected - calling processSafetyWarning")
            console.log("Query content:", data.data.generated_query?.substring(0, 200))
            console.log("Has impact_analysis:", !!data.data.impact_analysis)
            console.log("Is Elasticsearch UPDATE:", isElasticsearchUpdate)
            console.log("Is Elasticsearch DELETE:", isElasticsearchDelete)
            console.log("Is Elasticsearch CREATE INDEX:", isElasticsearchCreateIndex)
            console.log("Is Elasticsearch INSERT:", isElasticsearchInsert)
            processSafetyWarning(data)
            void saveChatHistoryEntry({
              question: questionToUse,
              generated_sql: data.data.generated_query || "",
              response_summary: data.data.warning_message || data.message || "Protected operation review required.",
              database_type: currentConnectionData.channel,
              status: "warning",
            })
          } else {
            processSuccessfulQuery(data)
            void saveChatHistoryEntry({
              question: questionToUse,
              generated_sql: data.data.generated_query || "",
              response_summary: data.data.explanation || data.message || "Query executed successfully.",
              database_type: currentConnectionData.channel,
              status: "success",
            })
          }
          // Clear the input field after displaying results
          setIsGeneratingQuery(false)
          setNlpQuery("")
        }
      } else {
        throw new Error(data.message || "Failed to process query")
      }
    } catch (error) {
      console.error("Error generating/executing query:", error)
      setQueryResult([])

      let errorMsg = 'Failed to execute query'

      if (error instanceof Error) {
        errorMsg = error.message

        // Check if error message indicates a vague query (don't show Query Result for vague queries)
        const vagueIndicators = ["too vague", "please specify", "which table", "which columns"]
        const isVagueError = vagueIndicators.some(indicator => errorMsg.toLowerCase().includes(indicator))

        if (isVagueError) {
          // For vague query errors, only show in Generated Query section
          setIsVagueQuery(true)
          setQueryError(null)
          setQueryExplanation("")
        } else {
          // For other errors, show normally
          setIsVagueQuery(false)

          // Provide more helpful error messages for common issues
          if (errorMsg.includes('Access denied') || errorMsg.includes('AUTHENTICATION_FAILED')) {
            errorMsg = `🔒 Database Authentication Failed: Your IP address may not be allowed to connect to the database. Please add your IP address (115.246.31.190) to the MariaDB SkySQL allowlist.`
          } else if (errorMsg.includes('Failed to fetch database schema')) {
            errorMsg = `📊 Schema Error: Unable to fetch database schema. This is usually caused by connection or authentication issues. Please check your database connection settings.`
          } else if (errorMsg.includes('API key') || errorMsg.includes('model name format') || errorMsg.includes('LLM API key') || errorMsg.includes('API_KEY_ERROR')) {
            errorMsg = `🤖 AI Service Configuration Error\n\nThe AI service is not properly configured. Please:\n\n1. Go to the model configuration page (/model-config)\n2. Select a Model Provider (Groq, Gemini, or OpenAI)\n3. Select a valid Model Name\n4. Enter a valid API Key\n\nIf you've already configured it, please check that your API key is correct and has the necessary permissions.`
          }

          setQueryError(errorMsg)
          setShowNLPResults(true)
        }
      } else {
        setIsVagueQuery(false)
        setQueryError(errorMsg)
      }
      void saveChatHistoryEntry({
        question: questionToUse,
        generated_sql: "",
        response_summary: errorMsg,
        database_type: currentConnectionData?.channel || null,
        status: "error",
      })
    } finally {
      // Always clear loading state
      setIsGeneratingQuery(false)
    }
  }

  // Handle manual INSERT execution
  const handleExecuteInsert = async () => {
    if (!generatedSQL || !currentConnectionData) return

    try {
      setIsExecutingInsert(true)

      const isSQLite = currentConnectionData.channel === "sqlite"
      const API_BASE_URL = API_CONFIG.BASE_URL

      let response: Response

      if (isSQLite && currentConnectionData.sqliteFile) {
        // SQLite: Use file upload endpoint with file download response
        const formData = new FormData()
        formData.append("file", currentConnectionData.sqliteFile)
        formData.append("sql_query", generatedSQL)
        formData.append("return_file", "true")  // Request file download

        if (!connectionToken) {
          throw new Error("Authentication token is missing. Please reconnect to the database.")
        }

        response = await fetch(`${API_BASE_URL}/api/v1/connection/execute-insert-sqlite`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${connectionToken}`
          },
          body: formData
        })

        if (!response.ok) {
          const errorData = await response.json()

          // Handle validation errors (no rows inserted)
          if (errorData.detail?.error === "No rows inserted") {
            setQueryError(
              `❌ ${errorData.detail.message}\n\n` +
              `SQL Query: ${errorData.detail.sql_query}\n\n` +
              `💡 ${errorData.detail.suggestion}`
            )
            setIsInsertBlocked(false)
            setIsExecutingInsert(false)
            return
          }

          throw new Error(errorData.detail?.message || errorData.message || "Failed to execute INSERT query")
        }

        // Check if response is a file download
        const contentType = response.headers.get("content-type")
        const isFileDownload = contentType?.includes("application/x-sqlite3") ||
          contentType?.includes("application/octet-stream") ||
          contentType?.includes("application/vnd.sqlite3")

        if (isFileDownload) {
          // File download response - trigger download
          const blob = await response.blob()
          const contentDisposition = response.headers.get("content-disposition")
          const filename = contentDisposition
            ?.split("filename=")[1]
            ?.replaceAll('"', '')
            ?.split(";")[0]
            ?.trim() || currentConnectionData.sqliteFile?.name || "modified_database.db"

          // Get metadata from headers
          const rowsInserted = response.headers.get("X-Rows-Affected") ||
            response.headers.get("X-Rows-Inserted") ||
            "0"
          const executionTime = response.headers.get("X-Execution-Time") ||
            response.headers.get("X-Execution-Time-Ms") ||
            "0"

          // Create download link
          const url = globalThis.URL.createObjectURL(blob)
          const a = document.createElement("a")
          a.href = url
          a.download = filename
          document.body.appendChild(a)
          a.click()
          globalThis.URL.revokeObjectURL(url)
          a.remove()

          // Update UI to show success
          setIsInsertBlocked(false)
          setQueryError(null)
          setQueryExplanation(
            `✅ INSERT executed successfully! ${rowsInserted} row(s) inserted. \n\n` +
            `📥 Modified database file downloaded: ${filename}\n` +
            `⏱️ Execution time: ${executionTime}ms\n\n` +
            `⚠️ Important: Replace your original database file with the downloaded file to persist changes.`
          )
          setQueryResult([{
            status: "Success",
            rows_inserted: rowsInserted,
            execution_time_ms: executionTime,
            downloaded_file: filename,
            message: "Database file downloaded successfully. Replace your original file to persist changes."
          }])
        } else {
          // Try to parse as JSON response
          try {
            const data = await response.json()
            if (data.success && data.data) {
              setIsInsertBlocked(false)
              setQueryError(null)
              setQueryExplanation(`✅ ${data.message}`)
              setQueryResult(data.data.rows || [])
            } else {
              throw new Error(data.message || "Failed to execute INSERT query")
            }
          } catch (jsonError) {
            // If JSON parsing fails, treat as file download anyway
            console.warn("Response is not JSON, treating as file download:", jsonError)
            const blob = await response.blob()
            const filename = currentConnectionData.sqliteFile?.name || "modified_database.db"
            const url = globalThis.URL.createObjectURL(blob)
            const a = document.createElement("a")
            a.href = url
            a.download = filename
            document.body.appendChild(a)
            a.click()
            globalThis.URL.revokeObjectURL(url)
            a.remove()

            setIsInsertBlocked(false)
            setQueryError(null)
            setQueryExplanation(
              `✅ INSERT executed successfully!\n\n` +
              `📥 Modified database file downloaded: ${filename}\n\n` +
              `⚠️ Important: Replace your original database file with the downloaded file to persist changes.`
            )
          }
        }
      } else {
        // Other databases: Use JWT-authenticated endpoint
        if (!connectionToken) {
          throw new Error('Authentication token not found. Please reconnect to the database.')
        }

        if (sandboxModeEnabled) {
          const url = `${API_BASE_URL}/api/v1/query-executor/execute?sql_query=${encodeURIComponent(generatedSQL)}&limit=100&bypass_safety_checks=true&dry_run=true`
          response = await fetch(url, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Authorization": `Bearer ${connectionToken}`
            },
            body: JSON.stringify({}),
          })
        } else {
          response = await fetch(`${API_BASE_URL}/api/v1/query-generation/execute-insert`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Authorization": `Bearer ${connectionToken}`
            },
            body: JSON.stringify({
              sql_query: generatedSQL
            })
          })
        }

        if (!response.ok) {
          const errorData = await response.json()
          throw new Error(errorData.detail?.message || errorData.message || "Failed to execute INSERT query")
        }

        const data = await response.json()

        if (data.success && data.data) {
          // Update UI to show success
          setIsInsertBlocked(false)
          setQueryError(null)

          // Calculate actual rows inserted from result data
          // For Elasticsearch, check if result contains success rows
          // For other databases, use row_count or rows_affected from the data
          let rowsInserted = 0
          if (data.data.rows && data.data.rows.length > 0) {
            // For Elasticsearch INSERT, each successful row means 1 document inserted
            // For PostgreSQL/other, check rows_affected if available, otherwise count rows
            if (currentConnectionData.channel === 'elasticsearch') {
              // Count successful INSERT operations from result rows
              rowsInserted = data.data.rows.filter((row: any) =>
                row.status === 'success' || row.operation === 'INSERT'
              ).length
            } else {
              // For SQL databases, use row_count or rows_affected
              rowsInserted = data.data.row_count ||
                data.data.rows[0]?.rows_affected ||
                data.data.rows.length ||
                0
            }
          }

          // Build explanation message with correct count
          const explanationMessage = rowsInserted > 0
            ? sandboxModeEnabled
              ? `Sandbox preview completed. ${rowsInserted} row(s) would be inserted. No changes were committed.`
              : `✅ INSERT query executed successfully. ${rowsInserted} row(s) inserted.`
            : data.message || `✅ INSERT query executed successfully.`

          setQueryExplanation(explanationMessage)
          setQueryResult(data.data.rows || [])

          // Auto-refresh the table data to show the newly inserted data
          if (currentConnectionData && !sandboxModeEnabled) {
            try {
              // Extract table name from INSERT query
              // Format: INSERT INTO table_name ... or INSERT INTO schema.table_name ...
              const insertMatch = generatedSQL.match(/INSERT\s+INTO\s+(?:[`"]?(\w+)[`"]?\.)?[`"]?(\w+)[`"]?/i)
              let tableNameToRefresh: string | null = null

              if (insertMatch) {
                // Get table name (second capture group, or first if no schema)
                tableNameToRefresh = insertMatch[2] || insertMatch[1]
              }

              // For Elasticsearch, use selected index
              if (currentConnectionData.channel === 'elasticsearch' && selectedElasticsearchIndex) {
                tableNameToRefresh = selectedElasticsearchIndex
              }

              // Refresh the affected table if we found it
              if (tableNameToRefresh) {
                console.log(`🔄 Refreshing table data for: ${tableNameToRefresh}`)

                // Expand the table if it's not already expanded
                if (!expandedTables[tableNameToRefresh]) {
                  setExpandedTables(prev => ({ ...prev, [tableNameToRefresh!]: true }))
                }

                await fetchTableData(currentConnectionData, tableNameToRefresh, 1, 10)
              } else {
                // Fallback: Refresh all expanded tables
                console.log("🔄 Table name not found in query, refreshing all expanded tables")
                const expandedTableNames = Object.keys(expandedTables).filter(name => expandedTables[name])

                // If no tables are expanded, refresh all available tables
                if (expandedTableNames.length === 0 && databaseTables.length > 0) {
                  console.log("🔄 No tables expanded, refreshing all available tables")
                  for (const table of databaseTables) {
                    try {
                      // Expand the table first
                      setExpandedTables(prev => ({ ...prev, [table.name]: true }))
                      await fetchTableData(currentConnectionData, table.name, 1, 10)
                    } catch (err) {
                      console.warn(`Could not refresh table ${table.name}:`, err)
                    }
                  }
                } else {
                  // Refresh only expanded tables
                  for (const tableName of expandedTableNames) {
                    try {
                      await fetchTableData(currentConnectionData, tableName, 1, 10)
                    } catch (err) {
                      console.warn(`Could not refresh table ${tableName}:`, err)
                    }
                  }
                }
              }
            } catch (refreshError) {
              console.warn("Could not refresh table data:", refreshError)
              // Don't throw error - the insert was successful even if refresh failed
            }
          }
        } else {
          throw new Error(data.message || "Failed to execute INSERT query")
        }
      }
    } catch (error) {
      console.error("Error executing INSERT:", error)
      const errorMsg = error instanceof Error ? error.message : 'Failed to execute INSERT query'
      setQueryError(errorMsg)
    } finally {
      setIsExecutingInsert(false)
    }
  }

  // Handle manual UPDATE execution
  const handleExecuteUpdate = async () => {
    console.log("🚀 handleExecuteUpdate called!")
    console.log("📝 Generated SQL:", generatedSQL)
    console.log("🔌 Connection Data:", currentConnectionData)

    if (!generatedSQL || !currentConnectionData) {
      console.log("❌ Missing generatedSQL or currentConnectionData")
      return
    }

    try {
      setIsExecutingUpdate(true)
      console.log("⏳ setIsExecutingUpdate(true)")

      const isSQLite = currentConnectionData.channel === "sqlite"
      const API_BASE_URL = API_CONFIG.BASE_URL

      console.log("🔍 isSQLite:", isSQLite)
      console.log("🌐 API_BASE_URL:", API_BASE_URL)

      let response: Response

      if (isSQLite && currentConnectionData.sqliteFile) {
        console.log("📤 Sending SQLite UPDATE request...")

        // SQLite: Use file upload endpoint with file download response
        const formData = new FormData()
        formData.append("file", currentConnectionData.sqliteFile)
        formData.append("sql_query", generatedSQL)
        formData.append("return_file", "true")  // Request file download

        if (!connectionToken) {
          throw new Error("Authentication token is missing. Please reconnect to the database.")
        }

        response = await fetch(`${API_BASE_URL}/api/v1/connection/execute-update-sqlite`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${connectionToken}`
          },
          body: formData
        })

        console.log("📥 Response received - Status:", response.status, response.ok)

        if (!response.ok) {
          const errorData = await response.json()
          console.log("🔍 UPDATE Error Response:", errorData)
          console.log("🔍 Error detail:", errorData.detail)
          console.log("🔍 Error detail.error:", errorData.detail?.error)

          // Handle validation errors (no matching records)
          if (errorData.detail?.error === "No matching records found") {
            const errorMessage = `❌ ${errorData.detail.message}\n\n` +
              `SQL Query: ${errorData.detail.sql_query}\n\n` +
              `💡 ${errorData.detail.suggestion}`

            console.log("✅ Setting queryError:", errorMessage)
            console.log("✅ Setting isUpdateBlocked to false")

            setQueryError(errorMessage)
            setIsUpdateBlocked(false)
            setIsExecutingUpdate(false)

            console.log("🎯 After setting state - queryError should be:", errorMessage)
            console.log("🎯 After setting state - isUpdateBlocked should be: false")

            // Force a small delay to ensure state updates propagate
            setTimeout(() => {
              console.log("⏰ 100ms later - checking if UI updated...")
            }, 100)

            return
          }

          throw new Error(errorData.detail?.message || errorData.message || "Failed to execute UPDATE query")
        }

        // Check if response is a file download
        const contentType = response.headers.get("content-type")

        if (contentType?.includes("application/x-sqlite3")) {
          // File download response - trigger download
          const blob = await response.blob()
          const filename = response.headers.get("content-disposition")
            ?.split("filename=")[1]
            ?.replaceAll('"', '') || "modified_database.db"

          // Get metadata from headers
          const rowsUpdated = response.headers.get("X-Rows-Updated") || "0"
          const executionTime = response.headers.get("X-Execution-Time-Ms") || "0"

          // Create download link
          const url = globalThis.URL.createObjectURL(blob)
          const a = document.createElement("a")
          a.href = url
          a.download = filename
          document.body.appendChild(a)
          a.click()
          globalThis.URL.revokeObjectURL(url)
          a.remove()

          // Update UI to show success
          setIsUpdateBlocked(false)
          setQueryError(null)
          setQueryExplanation(
            `✅ UPDATE executed successfully! ${rowsUpdated} row(s) updated. \n\n` +
            `📥 Modified database file downloaded: ${filename}\n` +
            `⏱️ Execution time: ${executionTime}ms\n\n` +
            `⚠️ Important: Replace your original database file with the downloaded file to persist changes.`
          )
          setQueryResult([{
            status: "Success",
            rows_updated: rowsUpdated,
            execution_time_ms: executionTime,
            downloaded_file: filename,
            message: "Database file downloaded successfully. Replace your original file to persist changes."
          }])
        } else {
          // JSON response (should not happen with return_file=true)
          const data = await response.json()
          if (data.success && data.data) {
            setIsUpdateBlocked(false)
            setQueryError(null)
            setQueryExplanation(`✅ ${data.message}`)
            setQueryResult(data.data.rows || [])
          } else {
            throw new Error(data.message || "Failed to execute UPDATE query")
          }
        }
      } else {
        // Other databases: Use JWT-authenticated endpoint
        if (!connectionToken) {
          throw new Error('Authentication token not found. Please reconnect to the database.')
        }

        if (sandboxModeEnabled) {
          const url = `${API_BASE_URL}/api/v1/query-executor/execute?sql_query=${encodeURIComponent(generatedSQL)}&limit=100&bypass_safety_checks=true&dry_run=true`
          response = await fetch(url, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Authorization": `Bearer ${connectionToken}`
            },
            body: JSON.stringify({}),
          })
        } else {
          response = await fetch(`${API_BASE_URL}/api/v1/query-generation/execute-update`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Authorization": `Bearer ${connectionToken}`
            },
            body: JSON.stringify({
              sql_query: generatedSQL
            })
          })
        }

        if (!response.ok) {
          const errorData = await response.json()
          throw new Error(errorData.detail?.message || errorData.message || "Failed to execute UPDATE query")
        }

        const data = await response.json()

        if (data.success && data.data) {
          // For Elasticsearch, fetch updated data after UPDATE
          if (!sandboxModeEnabled && currentConnectionData?.channel === "elasticsearch" && generatedSQL) {
            try {
              // Extract the query criteria from the UPDATE query to fetch updated data
              const updateQuery = JSON.parse(generatedSQL)
              const selectQuery = JSON.stringify(updateQuery.query || { match_all: {} })

              // Fetch updated data
              const selectResponse = await fetch(`${API_BASE_URL}/api/v1/query-executor/execute?sql_query=${encodeURIComponent(selectQuery)}&limit=100`, {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  "Authorization": `Bearer ${connectionToken}`
                },
                body: JSON.stringify({})
              })

              if (selectResponse.ok) {
                const selectData = await selectResponse.json()
                setQueryResult(selectData.data?.rows || [])
              }
            } catch (fetchError: unknown) {
              // Ignore fetch error and show success message with existing data
              if (fetchError instanceof Error) {
                console.log("Could not fetch updated data, showing success message only:", fetchError.message)
              } else {
                console.log("Could not fetch updated data, showing success message only")
              }
              setQueryResult(data.data?.rows || [])
            }
          } else {
            setQueryResult(data.data.rows || [])
          }

          // Auto-refresh the table data to show the newly updated data
          if (currentConnectionData && !sandboxModeEnabled) {
            try {
              // Extract table name from UPDATE query
              // Format: UPDATE table_name ... or UPDATE schema.table_name ...
              const updateMatch = generatedSQL.match(/UPDATE\s+(?:[`"]?(\w+)[`"]?\.)?[`"]?(\w+)[`"]?/i)
              let tableNameToRefresh: string | null = null

              if (updateMatch) {
                // Get table name (second capture group, or first if no schema)
                tableNameToRefresh = updateMatch[2] || updateMatch[1]
              }

              // For Elasticsearch, use selected index
              if (currentConnectionData.channel === 'elasticsearch' && selectedElasticsearchIndex) {
                tableNameToRefresh = selectedElasticsearchIndex
              }

              // Refresh the affected table if we found it
              if (tableNameToRefresh) {
                console.log(`🔄 Refreshing table data for: ${tableNameToRefresh}`)

                // Expand the table if it's not already expanded
                if (!expandedTables[tableNameToRefresh]) {
                  setExpandedTables(prev => ({ ...prev, [tableNameToRefresh!]: true }))
                }

                await fetchTableData(currentConnectionData, tableNameToRefresh, 1, 10)
              } else {
                // Fallback: Refresh all expanded tables
                console.log("🔄 Table name not found in query, refreshing all expanded tables")
                const expandedTableNames = Object.keys(expandedTables).filter(name => expandedTables[name])

                // If no tables are expanded, refresh all available tables
                if (expandedTableNames.length === 0 && databaseTables.length > 0) {
                  console.log("🔄 No tables expanded, refreshing all available tables")
                  for (const table of databaseTables) {
                    try {
                      // Expand the table first
                      setExpandedTables(prev => ({ ...prev, [table.name]: true }))
                      await fetchTableData(currentConnectionData, table.name, 1, 10)
                    } catch (err) {
                      console.warn(`Could not refresh table ${table.name}:`, err)
                    }
                  }
                } else {
                  // Refresh only expanded tables
                  for (const tableName of expandedTableNames) {
                    try {
                      await fetchTableData(currentConnectionData, tableName, 1, 10)
                    } catch (err) {
                      console.warn(`Could not refresh table ${tableName}:`, err)
                    }
                  }
                }
              }
            } catch (refreshError) {
              console.warn("Could not refresh table data:", refreshError)
              // Don't throw error - the update was successful even if refresh failed
            }
          }

          // Update UI to show success
          setIsUpdateBlocked(false)
          setQueryError(null)
          setQueryExplanation(
            sandboxModeEnabled
              ? `Sandbox preview completed. No changes were committed. ${data.message}`
              : `✅ ${data.message}`
          )
        } else {
          throw new Error(data.message || "Failed to execute UPDATE query")
        }
      }
    } catch (error) {
      console.error("Error executing UPDATE:", error)
      const errorMsg = error instanceof Error ? error.message : 'Failed to execute UPDATE query'
      setQueryError(errorMsg)
    } finally {
      setIsExecutingUpdate(false)
    }
  }

  // Handle Neo4j write operation execution after confirmation
  const handleExecuteNeo4jWrite = async () => {
    console.log("🚀 handleExecuteNeo4jWrite called!")
    console.log("📝 Generated Query:", generatedSQL)
    console.log("🔌 Connection Data:", currentConnectionData)

    if (!generatedSQL || !currentConnectionData) {
      console.log("❌ Missing generatedSQL or currentConnectionData")
      return
    }

    try {
      setIsExecutingNeo4jWrite(true)
      setQueryError(null)

      const API_BASE_URL = API_CONFIG.BASE_URL

      console.log("📤 Sending Neo4j write execution request...")

      // Execute with bypass_safety_checks=true. In sandbox mode, roll back after preview.
      const url = `${API_BASE_URL}/api/v1/query-executor/execute?sql_query=${encodeURIComponent(generatedSQL)}&limit=100&bypass_safety_checks=true${sandboxModeEnabled ? "&dry_run=true" : ""}`
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${connectionToken}`
        },
        body: JSON.stringify({}),
      })

      console.log("📥 Response received - Status:", response.status, response.ok)

      if (!response.ok) {
        const errorData = await response.json()
        console.log("🔍 Neo4j Write Error Response:", errorData)
        throw new Error(errorData.detail || errorData.message || "Failed to execute Neo4j write operation")
      }

      const data = await response.json()
      console.log("✅ Neo4j write execution successful:", data)

      if (data.success && data.data) {
        // Check if result contains warnings
        const results = data.data.results || []
        const hasWarning = results.some((row: any) => row.status === 'warning')

        if (hasWarning) {
          // Find the warning message
          const warningRow = results.find((row: any) => row.status === 'warning')
          const warningMsg = warningRow?.message || 'Warning: Operation could not be completed'
          setQueryExplanation(`⚠️ ${warningMsg}`)
          setQueryError(null)
        } else {
          // Update UI with results
          setQueryError(null)
          setQueryExplanation(
            sandboxModeEnabled
              ? `Sandbox preview completed. No changes were committed. ${data.message || 'Neo4j write operation would complete successfully.'}`
              : `✅ ${data.message || 'Neo4j write operation completed successfully'}`
          )
        }


        // Display results if available
        if (results.length > 0) {
          setQueryResult(results)
        } else {
          // Show success message even if no results
          setQueryResult([{
            status: 'success',
            message: data.message || 'Operation completed successfully',
            operation: 'Neo4j Write'
          }])
        }

        // Add graph data if present
        if (data.data.graph_data) {
          setGraphData(data.data.graph_data)
        }

        // Clear blocked state
        setIsNeo4jWriteBlocked(false)

        // Refresh Neo4j table data to show the newly created/updated node
        if (!sandboxModeEnabled && currentConnectionData && currentConnectionData.channel === 'neo4j') {
          try {
            let labelNameToRefresh: string | null = null

            // Extract label name from various Neo4j write operations:
            // 1. CREATE (var:LABEL {...}) or CREATE (:LABEL {...})
            // 2. MERGE (var:LABEL {...}) or MERGE (:LABEL {...})
            // 3. MATCH (var:LABEL) SET ... (for UPDATE operations)
            const createMatch = generatedSQL.match(/(?:CREATE|MERGE)\s+\([^:]*:([A-Za-z_][A-Za-z0-9_]*)/i)
            const matchSetMatch = generatedSQL.match(/MATCH\s+\([^:]*:([A-Za-z_][A-Za-z0-9_]*)/i)

            if (createMatch) {
              labelNameToRefresh = createMatch[1]
            } else if (matchSetMatch) {
              labelNameToRefresh = matchSetMatch[1]
            }

            if (labelNameToRefresh) {
              console.log(`🔄 Refreshing Neo4j label data for: ${labelNameToRefresh}`)

              // Expand the table if it's not already expanded
              if (!expandedTables[labelNameToRefresh]) {
                setExpandedTables(prev => ({ ...prev, [labelNameToRefresh!]: true }))
              }

              // Refresh the table data for this label
              await fetchTableData(currentConnectionData, labelNameToRefresh, 1, 10)
            } else {
              // If we can't extract label, refresh all expanded tables
              console.log("🔄 Label name not found in query, refreshing all expanded tables")
              const expandedTableNames = Object.keys(expandedTables).filter(name => expandedTables[name])

              // If no tables are expanded, refresh all available tables
              if (expandedTableNames.length === 0 && databaseTables.length > 0) {
                console.log("🔄 No tables expanded, refreshing all available tables")
                for (const table of databaseTables) {
                  try {
                    // Expand the table first
                    setExpandedTables(prev => ({ ...prev, [table.name]: true }))
                    await fetchTableData(currentConnectionData, table.name, 1, 10)
                  } catch (err) {
                    console.warn(`Could not refresh table ${table.name}:`, err)
                  }
                }
              } else {
                // Refresh only expanded tables
                for (const tableName of expandedTableNames) {
                  try {
                    await fetchTableData(currentConnectionData, tableName, 1, 10)
                  } catch (err) {
                    console.warn(`Could not refresh table ${tableName}:`, err)
                  }
                }
              }
            }
          } catch (refreshError) {
            console.warn("Could not refresh Neo4j table data:", refreshError)
            // Don't throw error - the operation was successful even if refresh failed
          }
        }
      } else {
        throw new Error(data.message || "Failed to execute Neo4j write operation")
      }
    } catch (error) {
      console.error("Error executing Neo4j write:", error)
      const errorMsg = error instanceof Error ? error.message : 'Failed to execute Neo4j write operation'
      setQueryError(errorMsg)
    } finally {
      setIsExecutingNeo4jWrite(false)
    }
  }

  // Function to handle node expansion for Neo4j graphs
  const handleExpandNode = async (nodeId: string, connection: any) => {
    console.log(`Attempting to expand node ${nodeId} with connection:`, connection)
    try {
      const API_BASE_URL = API_CONFIG.BASE_URL

      // Cypher query to expand neighbors and relationships like Neo4j Desktop
      const cypher = `MATCH (n) WHERE id(n) = ${Number(nodeId)} MATCH (n)-[r]-(m) RETURN n, r, m`;

      const url = `${API_BASE_URL}/api/v1/query-executor/execute?sql_query=${encodeURIComponent(cypher)}&limit=200`
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${connectionToken}`
        },
        body: JSON.stringify({}),
      })

      if (!response.ok) {
        let errText = 'Failed to expand node'
        try { const e = await response.json(); errText = e.detail || e.message || errText } catch { }
        throw new Error(errText)
      }

      const data = await response.json()
      if (data.success && data.data?.graph_data) {
        console.log("✅ Node expansion successful:", data.data.graph_data)
        return data.data.graph_data
      }
      return null
    } catch (error) {
      console.error("Error expanding node:", error)
      throw error
    }
  }

  // Main component return
  return (
    <div className="relative flex h-screen overflow-hidden bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Sidebar */}
      <aside className={cn(
        "relative z-10 flex shrink-0 flex-col border-r border-slate-200 bg-white shadow-xl transition-[width] duration-300 dark:border-slate-800 dark:bg-slate-900",
        isSidebarOpen ? "w-72 xl:w-80" : "w-20"
      )}>
        {/* Header */}
        <div className={cn("border-b border-slate-200 dark:border-slate-800", isSidebarOpen ? "p-6" : "px-3 py-5")}>
          <div className={cn("flex items-center", isSidebarOpen ? "justify-between gap-3" : "justify-center")}>
            {isSidebarOpen ? (
              <Image
                src={theme === "dark" ? "/darkThemeLogo.png" : "/lightThemeLogo.png"}
                alt="AskYourDB Logo"
                width={400}
                height={400}
                className="rounded-xl"
              />
            ) : (
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-600 text-white shadow-lg">
                <Database className="h-6 w-6" />
              </div>
            )}
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setIsSidebarOpen((prev) => !prev)}
              className="rounded-xl text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-slate-100"
              aria-label={isSidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
            >
              {isSidebarOpen ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeftOpen className="h-5 w-5" />}
            </Button>
          </div>
        </div>

        {isSidebarOpen && (
        <>
        <div className="flex flex-1 flex-col overflow-hidden border-t border-slate-200 dark:border-slate-800">
          <div className="border-b border-slate-200 px-4 pt-3 dark:border-slate-800">
                <div className="flex items-center gap-6">
                  <button
                    type="button"
                    onClick={() => setSidebarSection("tables")}
                className={cn(
                  "relative pb-3 text-sm font-semibold transition-colors outline-none focus:outline-none focus-visible:outline-none focus-visible:ring-0",
                  sidebarSection === "tables"
                    ? "text-blue-600 dark:text-blue-300"
                    : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                )}
              >
                Tables
                {sidebarSection === "tables" && (
                  <span className="absolute inset-x-0 bottom-0 h-0.5 rounded-full bg-blue-600 dark:bg-blue-300" />
                )}
              </button>
                  <button
                    type="button"
                    onClick={() => {
                      setSidebarSection("history")
                      if (selectedHistoryEntry) {
                        void applyHistoryEntryToView(selectedHistoryEntry)
                      } else if (chatHistory[0]) {
                        void applyHistoryEntryToView(chatHistory[0])
                      }
                    }}
                    className={cn(
                      "relative pb-3 text-sm font-semibold transition-colors outline-none focus:outline-none focus-visible:outline-none focus-visible:ring-0",
                  sidebarSection === "history"
                    ? "text-blue-600 dark:text-blue-300"
                    : "text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
                )}
              >
                History
                {sidebarSection === "history" && (
                  <span className="absolute inset-x-0 bottom-0 h-0.5 rounded-full bg-blue-600 dark:bg-blue-300" />
                )}
              </button>
            </div>
          </div>

          {sidebarSection === "tables" ? (
            <>
              <div className="border-b border-slate-200 p-4 dark:border-slate-800">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-500 dark:text-slate-400" />
                  <Input
                    placeholder="Search tables..."
                    className="h-10 border-slate-300 bg-white pl-9 text-slate-900 placeholder-slate-500 focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-400"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                </div>
              </div>

              <div className="custom-scrollbar flex-1 overflow-y-auto overflow-x-hidden p-4">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">Database Tables</h3>
                  <Button
                    onClick={async () => {
                      if (!currentConnectionData) return
                      await fetchDatabaseTables(currentConnectionData)
                    }}
                    disabled={tablesLoading}
                    size="sm"
                    variant="ghost"
                    className="h-7 px-2 text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100"
                    title="Refresh tables list"
                  >
                    <RefreshCw className={cn("w-3.5 h-3.5", tablesLoading && "animate-spin")} />
                  </Button>
                </div>
                {tablesLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-6 h-6 animate-spin text-blue-600" />
                    <span className="ml-2 text-sm text-slate-700 dark:text-slate-300">Loading tables...</span>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {sidebarTables.length === 0 ? (
                      <div className="text-center py-8">
                        <Database className="mx-auto mb-2 h-8 w-8 text-slate-400" />
                        <p className="text-sm text-slate-600 dark:text-slate-400">
                          {searchQuery ? "No tables found matching your search" : "No tables found in database"}
                        </p>
                      </div>
                    ) : (
                      sidebarTables.map((table) => {
                        const isSelectedElasticsearchIndex = currentConnectionData?.channel === 'elasticsearch' && table.name === selectedElasticsearchIndex
                        const isChecked = !!visibleTables[table.name]
                        return (
                          <label
                            key={table.name}
                            className={cn(
                              "group flex w-full cursor-pointer items-center gap-3 rounded-xl px-3 py-3 text-sm transition-all duration-200",
                              isSelectedElasticsearchIndex
                                ? "border border-blue-300 bg-blue-100 text-blue-800 hover:bg-blue-200 dark:border-blue-500/30 dark:bg-blue-500/15 dark:text-blue-100 dark:hover:bg-blue-500/25"
                                : "text-slate-700 hover:bg-slate-100 dark:text-slate-200 dark:hover:bg-slate-800"
                            )}
                            style={!isSelectedElasticsearchIndex ? { backgroundColor: isChecked ? (theme === "dark" ? "rgba(59, 130, 246, 0.18)" : "#EAF2FE") : (theme === "dark" ? "rgba(15, 23, 42, 0.82)" : "white") } : undefined}
                          >
                            <Checkbox
                              checked={isChecked}
                              onCheckedChange={(v: boolean) => setVisibleTables((prev) => ({ ...prev, [table.name]: !!v }))}
                              disabled={isSelectedElasticsearchIndex}
                            />
                            <span className={cn(
                              "flex-1 font-medium text-slate-800 dark:text-slate-100",
                              isSelectedElasticsearchIndex && "text-blue-800 dark:text-blue-100"
                            )}>{table.name}</span>
                            {isSelectedElasticsearchIndex && (
                              <Badge variant="secondary" className="border border-blue-300 bg-blue-100 text-xs text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/15 dark:text-blue-100">
                                Active
                              </Badge>
                            )}
                          </label>
                        )
                      })
                    )}
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="custom-scrollbar flex-1 overflow-y-auto p-4">
              <div className="mb-4 flex items-center gap-2 px-1">
                <History className="h-4 w-4 text-slate-600 dark:text-slate-400" />
                <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">Your chats</h3>
                <ChevronDown className="h-3.5 w-3.5 text-slate-500 dark:text-slate-400" />
              </div>

              <div className="space-y-1">
                {chatHistoryLoading ? (
                  <div className="py-4 text-sm text-slate-600 dark:text-slate-400">Loading chat history...</div>
                ) : chatHistoryError ? (
                  <div className="space-y-3 rounded-xl border border-red-200 bg-red-50 px-3 py-4 text-sm text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-200">
                    <p>{chatHistoryError}</p>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => void fetchChatHistory()}
                      className="h-8 border-red-300 bg-white text-red-700 hover:bg-red-50 dark:border-red-500/30 dark:bg-slate-900 dark:text-red-200 dark:hover:bg-slate-800"
                    >
                      Retry
                    </Button>
                  </div>
                ) : chatHistory.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-3 py-4 text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-900/60 dark:text-slate-400">
                    Your query history will appear here after you start chatting with the database.
                  </div>
                ) : (
                  chatHistory.map((entry) => (
                    <div
                      key={entry.id}
                      className={cn(
                        "group relative rounded-xl transition-colors",
                        selectedHistoryEntry?.id === entry.id
                          ? "bg-slate-200/90 dark:bg-slate-800"
                          : "hover:bg-slate-100 dark:hover:bg-slate-800/80"
                      )}
                    >
                      <button
                        type="button"
                        onClick={() => void applyHistoryEntryToView(entry)}
                        className="w-full rounded-xl px-4 py-3 pr-12 text-left"
                      >
                        <p className="truncate text-[15px] font-medium text-slate-800 dark:text-slate-100">
                          {entry.question}
                        </p>
                        <p className="mt-1 truncate text-xs text-slate-500 dark:text-slate-400">
                          {entry.database_type ? `${entry.database_type} • ` : ""}{formatHistoryTimestamp(entry.created_at)}
                        </p>
                      </button>

                      <div className="absolute right-2 top-1/2 -translate-y-1/2">
                        <button
                          type="button"
                          onClick={(event) => {
                            event.stopPropagation()
                            setActiveHistoryMenuId((current) => current === entry.id ? null : entry.id)
                          }}
                          className={cn(
                            "inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-200 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-slate-700 dark:hover:text-slate-100",
                            activeHistoryMenuId === entry.id ? "opacity-100" : "opacity-0 group-hover:opacity-100"
                          )}
                          aria-label="History actions"
                        >
                          <MoreHorizontal className="h-4 w-4" />
                        </button>

                        {activeHistoryMenuId === entry.id && (
                          <div
                            className="absolute right-0 top-10 z-20 min-w-[140px] rounded-xl border border-slate-200 bg-white p-1 shadow-xl dark:border-slate-700 dark:bg-slate-900"
                            onClick={(event) => event.stopPropagation()}
                          >
                            <button
                              type="button"
                              onClick={() => void deleteChatHistoryEntry(entry.id)}
                              disabled={deletingHistoryId === entry.id}
                              className="flex w-full items-center rounded-lg px-3 py-2 text-sm text-red-600 transition hover:bg-red-50 dark:text-red-300 dark:hover:bg-red-500/10"
                            >
                              {deletingHistoryId === entry.id ? "Deleting..." : "Delete chat"}
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Model Configuration Footer */}
        <div className="border-t border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950/80">
          <div className="space-y-2">
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="h-4 w-4 text-slate-600" />
              <span className="text-xs font-semibold text-slate-600 uppercase tracking-wide">AI Model</span>
            </div>
            {isConfigured && modelConfig.provider && modelConfig.modelName ? (
              <Select
                value={modelConfig.modelName}
                onValueChange={(value) => {
                  saveModelConfig({
                    ...modelConfig,
                    modelName: value
                  })
                }}
              >
                <SelectTrigger className="w-full border-slate-300 bg-white hover:border-blue-400 focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100">
                  <SelectValue placeholder="Select model" />
                </SelectTrigger>
                <SelectContent>
                  {(() => {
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

                    const providerKey = modelConfig.provider.toLowerCase() as "groq" | "gemini" | "openai"
                    const availableModels = MODEL_OPTIONS[providerKey] || []

                    return availableModels.map((model) => (
                      <SelectItem key={model} value={model}>
                        <div className="flex items-center justify-between w-full">
                          <span className="text-sm">{model}</span>
                          {modelConfig.modelName === model && (
                            <CheckCircle className="w-4 h-4 text-blue-600 ml-2" />
                          )}
                        </div>
                      </SelectItem>
                    ))
                  })()}
                </SelectContent>
              </Select>
            ) : (
              <div className="space-y-2">
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg px-3 py-2">
                  <p className="text-xs text-yellow-800">No model configured</p>
                </div>
                <button
                  onClick={() => router.push("/model-config")}
                  className="text-sm text-blue-600 hover:text-blue-700 font-medium transition-colors w-full text-center"
                >
                  Configure Model
                </button>
              </div>
            )}
          </div>
        </div>
        </>
        )}
      </aside>

      {/* Main Content */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        {/* Top Navigation */}
        <header className="relative z-20 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4 shadow-sm dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-4">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setIsSidebarOpen((prev) => !prev)}
              className="rounded-xl text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-slate-100"
              aria-label={isSidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
            >
              {isSidebarOpen ? <PanelLeftClose className="h-5 w-5" /> : <PanelLeftOpen className="h-5 w-5" />}
            </Button>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Database Management</h2>
          </div>

          <div className="flex items-center gap-4">
            <Button
              type="button"
              variant="outline"
              size="icon"
              onClick={() => void handleThemeToggle()}
              className="rounded-full border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
            >
              {theme === "light" ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </Button>

            <div className="relative user-dropdown-container z-50">
              <button
                className="flex max-w-full cursor-pointer items-center gap-3 rounded-lg p-2 transition-colors hover:bg-slate-100 dark:hover:bg-slate-900"
                onClick={() => setShowUserDropdown(!showUserDropdown)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    setShowUserDropdown(!showUserDropdown)
                  }
                }}
                aria-label="User menu"
                aria-expanded={showUserDropdown}
              >
                <div className="flex items-center justify-center w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 text-white text-sm font-medium">
                  {getUserInitials(user?.full_name)}
                </div>
                <div className="flex min-w-0 items-center gap-2">
                  <span className="max-w-[180px] truncate text-sm font-medium text-slate-900 dark:text-slate-100">{user?.full_name ?? "AskYourDB User"}</span>
                  <ChevronDown className={`h-4 w-4 text-slate-600 transition-transform dark:text-slate-300 ${showUserDropdown ? 'rotate-180' : ''}`} />
                </div>
              </button>

              {/* Dropdown Menu */}
              {showUserDropdown && (
                <div className="absolute right-0 z-[9999] mt-2 w-64 animate-in rounded-xl border-2 border-slate-200 bg-white shadow-lg slide-in-from-top-2 duration-200 dark:border-slate-700 dark:bg-slate-950">
                  {/* User Info Section */}
                  <div className="border-b-2 border-slate-200 bg-slate-50 px-4 py-4 dark:border-slate-800 dark:bg-slate-900">
                    <div className="flex items-center gap-3">
                      <div className="flex items-center justify-center w-12 h-12 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 text-white text-lg font-bold shadow-lg">
                        {getUserInitials(user?.full_name)}
                      </div>
                      <div>
                        <p className="text-sm font-bold text-slate-900 dark:text-slate-100">{user?.full_name ?? "AskYourDB User"}</p>
                        <p className="mt-0.5 text-xs text-slate-600 dark:text-slate-400">{user?.email ?? "No email"}</p>
                      </div>
                    </div>
                  </div>

                  {/* Menu Items */}
                  <div className="bg-white py-2 dark:bg-slate-950">
                    <button
                      onClick={handleProfileClick}
                      className="group flex w-full items-center gap-3 px-4 py-3 text-left text-sm text-slate-900 transition-all duration-200 hover:bg-blue-50 hover:text-blue-700 dark:text-slate-100 dark:hover:bg-blue-500/10 dark:hover:text-blue-300"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-blue-200 bg-blue-100 transition-colors group-hover:bg-blue-200 dark:border-blue-500/20 dark:bg-blue-500/10 dark:group-hover:bg-blue-500/20">
                        <User className="w-5 h-5 text-blue-600" />
                      </div>
                      <span className="font-semibold">Profile</span>
                    </button>

                    <button
                      onClick={handleLogout}
                      className="group flex w-full items-center gap-3 px-4 py-3 text-left text-sm text-slate-900 transition-all duration-200 hover:bg-red-50 hover:text-red-700 dark:text-slate-100 dark:hover:bg-red-500/10 dark:hover:text-red-300"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-red-200 bg-red-100 transition-colors group-hover:bg-red-200 dark:border-red-500/20 dark:bg-red-500/10 dark:group-hover:bg-red-500/20">
                        <LogOut className="w-5 h-5 text-red-600" />
                      </div>
                      <span className="font-semibold">Log out</span>
                    </button>
                  </div>

                  {/* Footer Info */}
                  <div className="border-t-2 border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700 dark:text-slate-300">Status</span>
                      <div className="flex items-center gap-2 bg-green-50 px-2.5 py-1 rounded-full border border-green-200">
                        <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse shadow-lg shadow-green-500/50"></div>
                        <span className="text-green-600 font-semibold">Connected</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Content Area */}
        <main ref={mainContentRef} className="custom-scrollbar flex-1 overflow-auto p-6 space-y-6 min-w-0">
          {/* Database & Dashboard Section */}
          <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                  Database & Dashboard
                </CardTitle>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="border-slate-300 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
                    <Activity className="w-3 h-3 mr-1" />
                    Live
                  </Badge>
                </div>
              </div>

              {/* View Toggle */}
              <div className="mt-4 flex items-center gap-1 rounded-lg bg-slate-50 p-1 dark:bg-slate-800">
                <button
                  onClick={() => {
                    setActiveView("table")
                    // Collapse all tables when switching views
                    setExpandedTables({})
                  }}
                  className={cn(
                    "flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-md transition-all duration-200 relative",
                    activeView === "table"
                      ? "text-blue-600"
                      : "text-slate-700 hover:text-slate-900 dark:text-slate-300 dark:hover:text-slate-100"
                  )}
                >
                  <Table className={cn(
                    "h-4 w-4",
                    activeView === "table" ? "text-blue-600" : "text-slate-600 dark:text-slate-400"
                  )} />
                  Table Data
                  {activeView === "table" && (
                    <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 rounded-full" />
                  )}
                </button>
                {/* Hide Schema View for Elasticsearch as it uses dynamic mappings */}
                {currentConnectionData?.channel !== 'elasticsearch' && (
                  <button
                    onClick={() => {
                      setActiveView("schema")
                      // Collapse all tables when switching views
                      setExpandedTables({})
                    }}
                    className={cn(
                      "flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-md transition-all duration-200 relative",
                      activeView === "schema"
                        ? "text-blue-600"
                        : "text-slate-700 hover:text-slate-900 dark:text-slate-300 dark:hover:text-slate-100"
                    )}
                  >
                    <FileText className={cn(
                      "h-4 w-4",
                      activeView === "schema" ? "text-blue-600" : "text-slate-600 dark:text-slate-400"
                    )} />
                    Schema View
                    {activeView === "schema" && (
                      <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-blue-600 rounded-full" />
                    )}
                  </button>
                )}
              </div>
            </CardHeader>

            <CardContent className="pt-0">
              {/* Elasticsearch Index Selector */}
              {currentConnectionData?.channel === 'elasticsearch' && databaseTables.length > 0 && (
                <div className="mb-6">
                  <div className="flex items-center gap-3 mb-3">
                    <Database className="w-5 h-5 text-blue-400" />
                    <label htmlFor="elasticsearch-index-select" className="text-sm font-semibold text-slate-700 dark:text-slate-300">
                      Select Index:
                    </label>
                  </div>
                  <Select
                    value={selectedElasticsearchIndex}
                    onValueChange={(value) => {
                      console.log(`🔄 [ELASTICSEARCH] Index changed from '${selectedElasticsearchIndex}' to '${value}'`)
                      setSelectedElasticsearchIndex(value)
                      setExpandedTables(prev => ({ ...prev, [value]: false }))
                      // Clear any cached query results when index changes
                      resetQueryState()
                    }}
                  >
                    <SelectTrigger id="elasticsearch-index-select" className="w-full border-slate-300 bg-white text-slate-900 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:hover:bg-slate-800">
                      <SelectValue placeholder="Select an index" />
                    </SelectTrigger>
                    <SelectContent className="border-slate-300 bg-white dark:border-slate-700 dark:bg-slate-950">
                      {databaseTables.map((table) => (
                        <SelectItem
                          key={table.name}
                          value={table.name}
                          className="text-slate-900 hover:bg-slate-100 dark:text-slate-100 dark:hover:bg-slate-800"
                        >
                          {table.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              {/* Dynamic Tables Section */}
              {tablesLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="w-8 h-8 animate-spin text-blue-400" />
                  <span className="ml-3 text-slate-700 dark:text-slate-300">Loading database tables...</span>
                </div>
              ) : (() => {
                if (filteredTables.length === 0) {
                  return (
                    <div className="text-center py-12">
                      <Database className="w-12 h-12 text-slate-400 mx-auto mb-4" />
                      <h3 className="mb-2 text-lg font-semibold text-slate-900 dark:text-slate-100">No Tables Found</h3>
                      <p className="text-slate-700 dark:text-slate-300">
                        {searchQuery ? "No tables match your search criteria" : "No tables are available in this database"}
                      </p>
                    </div>
                  )
                }

                const selectedTables = filteredTables.filter((table) => visibleTables[table.name])

                if (selectedTables.length === 0) {
                  return (
                    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-slate-50/80 px-6 py-16 text-center dark:border-slate-700 dark:bg-slate-900/60">
                      <Table className="mb-4 h-12 w-12 text-slate-400 dark:text-slate-500" />
                      <h3 className="mb-2 text-lg font-semibold text-slate-900 dark:text-slate-100">
                        No Table Selected
                      </h3>
                      <p className="max-w-xl text-sm text-slate-600 dark:text-slate-300">
                        Select one or more tables from the left panel to view table data or schema details here.
                      </p>
                    </div>
                  )
                }

                return (
                  <>
                    {selectedTables.map((table) =>
                      visibleTables[table.name] && (
                        <div key={table.name} className="mb-6">
                          <button
                            onClick={createTableExpandClickHandler({
                              table,
                              expandedTables,
                              setExpandedTables,
                              currentConnectionData,
                              selectedElasticsearchIndex,
                              activeView,
                              tableData,
                              tableSchema,
                              fetchTableData,
                              fetchTableSchema
                            })}
                            className="group flex w-full items-center gap-3 rounded-xl bg-slate-50 p-4 transition-all duration-200 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700"
                          >
                            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 transition-colors group-hover:bg-blue-600/50 dark:bg-slate-700">
                              <Table className="h-4 w-4 text-slate-600 dark:text-slate-300" />
                            </div>
                            <div className="flex-1 text-left">
                              <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">{table.name}</span>
                              {tablePagination[table.name]?.total_rows !== undefined && (
                                <p className="text-xs text-slate-700 dark:text-slate-400">
                                  {tablePagination[table.name].total_rows.toLocaleString()} records • {table.size}
                                </p>
                              )}
                            </div>
                            <div className="flex items-center gap-2">
                              <Badge variant="secondary" className="bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200">
                                {table.type}
                              </Badge>
                              {expandedTables[table.name] ? (
                                <ChevronUp className="h-4 w-4 font-bold text-slate-900 dark:text-slate-100" />
                              ) : (
                                <ChevronDown className="h-4 w-4 font-bold text-slate-900 dark:text-slate-100" />
                              )}
                            </div>
                          </button>

                          {expandedTables[table.name] && (
                            <div className="mt-0 w-full">
                              <div
                                className="responsive-table-container table-scrollbar"
                                data-table={table.name}
                              >
                                {activeView === "table" ? (
                                  renderTableDataView({
                                    tableName: table.name,
                                    tableData,
                                    tableDataLoading,
                                    currentConnectionData,
                                    tablePagination,
                                    table,
                                    generateCSV,
                                    downloadCSV,
                                    fetchTableData,
                                    tableDataLoadingState: tableDataLoading
                                  })
                                ) : (() => {
                                  // Schema View
                                  if (tableSchemaLoading[table.name]) {
                                    return (
                                      <div className="flex items-center justify-center py-8">
                                        <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
                                        <span className="ml-2 text-sm text-slate-700 dark:text-slate-300">Loading table schema...</span>
                                      </div>
                                    )
                                  }

                                  if (hasTableSchema(tableSchema, table.name)) {
                                    return (
                                      <>
                                        {/* Schema Table */}
                                        {renderSchemaTable(table.name, tableSchema[table.name], currentConnectionData)}
                                      </>
                                    )
                                  }

                                  // Empty schema state
                                  return (
                                    <div className="text-center py-8">
                                      <FileText className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                                      <p className="text-sm text-slate-700">No schema information found</p>
                                    </div>
                                  )
                                })()}
                              </div>
                            </div>
                          )}
                        </div>
                      )
                    )}
                  </>
                )
              })()}
            </CardContent>
          </Card>

          {/* Question Display Section - Show at top when results are displayed */}
          {showNLPResults && displayedQuestion && !showRelationshipView && !showClarificationView && (
            <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <MessageCircle className="h-5 w-5 text-blue-400" />
                  <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                    Question
                  </CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-slate-700 dark:text-slate-300 text-base">
                  {displayedQuestion}
                </p>
              </CardContent>
            </Card>
          )}

          {/* Generated Query Section - Hidden for CREATE operations, schema errors with malformed queries, and CREATE TABLE errors */}
          {showNLPResults && (generatedSQL || isGeneratingQuery) &&
            !(generatedSQL && generatedSQL.toUpperCase().startsWith('CREATE')) &&
            // Hide for schema errors with malformed queries (like "with the current database schema")
            !(queryError && (queryError.includes("Schema Mismatch") || queryError.includes("⚠️ Schema")) &&
              isMalformedQuery(generatedSQL)) &&
            // Hide for CREATE TABLE errors
            !(queryError && (queryError.includes("Table Creation Not Supported") || queryError.includes("🚫 Table Creation"))) && (
              <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-5 w-5 text-blue-400" />
                    <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                      Generated Query
                    </CardTitle>
                    {isGeneratingQuery && (
                      <Badge variant="outline" className="ml-auto bg-blue-500/10 text-blue-600 border-blue-300">
                        <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                        Generating...
                      </Badge>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  {isGeneratingQuery && !generatedSQL ? (
                    <div className="flex flex-col items-center justify-center py-12">
                      <Loader2 className="w-8 h-8 animate-spin text-blue-400 mb-3" />
                      <span className="text-slate-700 text-sm font-medium">
                        Generating your query...
                      </span>
                      <span className="text-slate-500 text-xs mt-2">
                        Analyzing your question and database schema
                      </span>
                    </div>
                  ) : generatedSQL ? (
                    // Hide SQL code display for CREATE operations
                    !generatedSQL.toUpperCase().startsWith('CREATE') ? (
                      <div className="bg-slate-50 rounded-lg p-4 border border-slate-200">
                        <pre className="text-sm text-slate-900 font-mono whitespace-pre-wrap overflow-x-auto">
                          <code>{(() => {
                            // Try to parse and format as JSON if it's a JSON string
                            try {
                              const parsed = JSON.parse(generatedSQL);
                              return JSON.stringify(parsed, null, 2);
                            } catch {
                              // If not valid JSON, return as-is
                              return generatedSQL;
                            }
                          })()}</code>
                        </pre>
                      </div>
                    ) : null
                  ) : null}

                  {/* INSERT Warning Message - SQL INSERT and Elasticsearch INSERT */}
                  {showNLPResults && generatedSQL && isInsertBlocked &&
                    !(generatedSQL.toUpperCase().startsWith('INSERT') && queryError) && (
                      <div className="mt-4 p-4 rounded-lg border" style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)', borderColor: '#EAB308' }}>
                        <div className="flex items-start gap-2">
                          <Shield className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#000000' }} />
                          <div className="flex-1">
                            <h4 className="text-sm font-medium mb-1" style={{ color: '#000000' }}>
                              🛡️ INSERT Query Preview - Click Execute to Insert
                            </h4>
                            <div className="text-sm whitespace-pre-line mb-4" style={{ color: '#000000' }}>
                              {queryError || "⚠️ INSERT operation detected - Showing preview. Click 'Execute Query' to insert the data."}
                            </div>

                            {/* Execute button for INSERT */}
                            <div className="flex gap-3">
                              <Button
                                onClick={handleExecuteInsert}
                                disabled={isExecutingInsert}
                                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                {isExecutingInsert ? (
                                  <>
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                    Executing...
                                  </>
                                ) : (
                                  <>
                                    <Play className="w-4 h-4" />
                                    Execute Query
                                  </>
                                )}
                              </Button>
                              <Button
                                onClick={() => {
                                  setGeneratedSQL('')
                                  setQueryExplanation('')
                                  setQueryExplanationDetail('')
                                  setQueryError('')
                                  setIsInsertBlocked(false)
                                  setIsExplanationExpanded(false)
                                }}
                                variant="outline"
                                className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                <X className="w-4 h-4" />
                                Cancel
                              </Button>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                  {/* DDL Warning Message - CREATE, DROP, ALTER, TRUNCATE */}
                  {/* Exclude Neo4j CREATE operations - they have their own warning */}
                  {showNLPResults && generatedSQL && (generatedSQL.toUpperCase().startsWith('CREATE') ||
                    generatedSQL.toUpperCase().startsWith('DROP') ||
                    generatedSQL.toUpperCase().startsWith('ALTER') ||
                    generatedSQL.toUpperCase().startsWith('TRUNCATE')) && queryError &&
                    !(isNeo4jWriteBlocked && currentConnectionData?.channel === 'neo4j') && (
                      <div className="mt-4 p-4 rounded-lg border bg-red-500/10 dark:bg-red-500/10 border-red-500/20 dark:border-red-500/20">
                        <div className="flex items-start gap-2">
                          <Shield className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#B20003' }} />
                          <div className="flex-1">
                            <div className="text-sm whitespace-pre-line mb-4 max-h-96 overflow-y-auto" style={{ color: '#B20003' }}>
                              {queryError.split('\n').map((line: string, index: number) => {
                                const lineKey = generateWarningLineKey(line, index)
                                // Enhanced formatting for better readability
                                if (line.startsWith('🛡️') || line.startsWith('🚨') || line.startsWith('📊') ||
                                  line.startsWith('⚠️') || line.startsWith('💡') || line.startsWith('🔒')) {
                                  return (
                                    <div key={lineKey} className="font-medium mb-1" style={{ color: '#B20003' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('•') || line.startsWith('1.') || line.startsWith('2.') ||
                                  line.startsWith('3.') || line.startsWith('4.') || line.startsWith('5.')) {
                                  return (
                                    <div key={lineKey} className="ml-4 mb-1" style={{ color: '#B20003' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.trim() === '') {
                                  return <div key={lineKey} className="mb-2"></div>
                                } else {
                                  return (
                                    <div key={lineKey} className="mb-1" style={{ color: '#B20003' }}>
                                      {line}
                                    </div>
                                  )
                                }
                              })}
                            </div>
                            {/* No Clear button for DDL operations - they should stay visible */}
                          </div>
                        </div>
                      </div>
                    )}

                  {/* Neo4j Write Operation Warning - Inline (like INSERT/UPDATE) */}
                  {/* Exclude DELETE operations - they have their own warning section */}
                  {showNLPResults && generatedSQL && isNeo4jWriteBlocked &&
                    !(generatedSQL.toUpperCase().includes('DELETE') &&
                      (generatedSQL.toUpperCase().includes('MATCH') || generatedSQL.toUpperCase().includes('DETACH'))) && (
                      <div className="mt-4 p-4 rounded-lg border" style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)', borderColor: '#EAB308' }}>
                        <div className="flex items-start gap-2">
                          <Shield className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#000000' }} />
                          <div className="flex-1">
                            <div className="text-sm whitespace-pre-line mb-4 max-h-96 overflow-y-auto" style={{ color: '#000000' }}>
                              {queryError?.split('\n').map((line: string, index: number) => {
                                const lineKey = `neo4j-warning-${index}`
                                // Enhanced formatting for better readability with new warning structure
                                if (line.startsWith('🛡️') || line.startsWith('🚨')) {
                                  return (
                                    <div key={lineKey} className="font-semibold mb-2 text-base" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('⚠️')) {
                                  return (
                                    <div key={lineKey} className="font-medium mb-1" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('📊') || line.startsWith('🔍') || line.startsWith('💡') || line.startsWith('📋')) {
                                  return (
                                    <div key={lineKey} className="font-medium mb-1 mt-2" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('  •')) {
                                  return (
                                    <div key={lineKey} className="ml-6 mb-1" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('•')) {
                                  return (
                                    <div key={lineKey} className="ml-4 mb-1 font-medium" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.startsWith('  ')) {
                                  // Indented lines (query details, suggestions)
                                  return (
                                    <div key={lineKey} className="ml-4 mb-1 font-mono text-xs" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                } else if (line.trim() === '') {
                                  return <div key={lineKey} className="mb-2"></div>
                                } else {
                                  return (
                                    <div key={lineKey} className="mb-1" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                }
                              }) || "⚠️ Neo4j write operation detected - This will modify your database. Please review the query and click 'Execute Query' to proceed."}
                            </div>

                            {/* Execute button for Neo4j write */}
                            <div className="flex gap-3">
                              <Button
                                onClick={handleExecuteNeo4jWrite}
                                disabled={isExecutingNeo4jWrite}
                                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                {isExecutingNeo4jWrite ? (
                                  <>
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                    Executing...
                                  </>
                                ) : (
                                  <>
                                    <Play className="w-4 h-4" />
                                    Execute Query
                                  </>
                                )}
                              </Button>
                              <Button
                                onClick={() => {
                                  setGeneratedSQL('')
                                  setQueryExplanation('')
                                  setQueryExplanationDetail('')
                                  setQueryError('')
                                  setIsNeo4jWriteBlocked(false)
                                  setIsExplanationExpanded(false)
                                }}
                                variant="outline"
                                className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                <X className="w-4 h-4" />
                                Cancel
                              </Button>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                  {/* DELETE Warning Message - Simple Display (SQL, Neo4j, and Elasticsearch) */}
                  {showNLPResults && generatedSQL && (
                    generatedSQL.toUpperCase().startsWith('DELETE') ||
                    generatedSQL.toLowerCase().includes('delete_by_query') ||
                    (generatedSQL.toUpperCase().includes('DELETE') &&
                      (generatedSQL.toUpperCase().includes('MATCH') || generatedSQL.toUpperCase().includes('DETACH')))
                  ) && queryError && !isUpdateBlocked && (
                      <div className="mt-4 p-4 rounded-lg border" style={{ backgroundColor: 'rgba(178, 0, 3, 0.1)', borderColor: '#B20003' }}>
                        <div className="flex items-start gap-2">
                          <Shield className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#B20003' }} />
                          <div className="flex-1">
                            <div className="text-sm whitespace-pre-line max-h-96 overflow-y-auto" style={{ color: '#B20003' }}>
                              {queryError.split('\n').map((line: string, index: number) => {
                                const lineKey = generateWarningLineKey(line, index)
                                // Enhanced formatting for better readability
                                if (line.startsWith('🛡️') || line.startsWith('🚨') || line.startsWith('📊') ||
                                  line.startsWith('⚠️') || line.startsWith('💡') || line.startsWith('🔒') || line.startsWith('✅')) {
                                  return (
                                    <div key={lineKey} className="font-medium mb-1" style={{ color: '#B20003' }}>
                                      {line}
                                    </div>
                                  )
                                } else {
                                  const numberRegex = /^\d+\./
                                  if (line.startsWith('•') || numberRegex.exec(line)) {
                                    return (
                                      <div key={lineKey} className="ml-4 mb-1" style={{ color: '#B20003' }}>
                                        {line}
                                      </div>
                                    )
                                  }
                                  if (line.trim() === '') {
                                    return <div key={lineKey} className="mb-2"></div>
                                  }
                                  return (
                                    <div key={lineKey} className="mb-1" style={{ color: '#B20003' }}>
                                      {line}
                                    </div>
                                  )
                                }
                              })}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                  {/* INSERT Warning Section with Action Buttons */}
                  {showNLPResults && generatedSQL && generatedSQL.toUpperCase().startsWith('INSERT') && queryError && (
                    <div className="mt-4 p-4 rounded-lg border" style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)', borderColor: '#EAB308' }}>
                      <div className="flex items-start gap-2">
                        <AlertTriangle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#000000' }} />
                        <div className="flex-1">
                          <div className="text-sm whitespace-pre-line mb-4 max-h-96 overflow-y-auto" style={{ color: '#000000' }}>
                            {queryError.split('\n').map((line: string, index: number) => {
                              const lineKey = generateWarningLineKey(line, index)
                              // Enhanced formatting for better readability
                              const trimmedLine = line.trim()
                              // Remove ** markdown syntax for matching
                              const lineForMatching = trimmedLine.replace(/\*\*/g, '')
                              if (trimmedLine.startsWith('🚨 Issues Found:') || trimmedLine.startsWith('📝 Complete INSERT Template:') ||
                                trimmedLine.startsWith('📋 Required Columns:') || trimmedLine.startsWith('💡 Recommendations:') ||
                                trimmedLine.startsWith('🔗 References tables:') || trimmedLine.startsWith('🔗 Referenced by tables:') ||
                                lineForMatching.startsWith('📝 Sample Data (from first row):') || lineForMatching.includes('📝 Sample Data (from first row):') ||
                                lineForMatching.startsWith('💬 Example Query (Natural Language):') || lineForMatching.includes('💬 Example Query (Natural Language):') ||
                                lineForMatching.startsWith('📋 All Table Columns (with PK/FK indicators):') || lineForMatching.includes('📋 All Table Columns (with PK/FK indicators):')) {
                                // Parse markdown **bold** syntax
                                const processedLine = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                                return (
                                  <div key={lineKey} className="font-semibold mt-2 mb-1" style={{ color: '#000000' }} dangerouslySetInnerHTML={{ __html: processedLine }} />
                                )
                              } else if (line.startsWith('```sql') || line.startsWith('```')) {
                                return null // Skip markdown code block markers
                              } else {
                                const numberRegex = /^\d+\./
                                if (numberRegex.exec(line) || line.startsWith('•')) {
                                  return (
                                    <div key={lineKey} className="ml-4 mb-1" style={{ color: '#000000' }}>
                                      {line}
                                    </div>
                                  )
                                }
                                if (line.trim() === '') {
                                  return <div key={lineKey} className="h-2"></div>
                                }
                                if (line.includes('INSERT INTO') && line.includes('VALUES')) {
                                  // Format SQL template with better styling
                                  return (
                                    <div key={lineKey} className="p-3 rounded border mt-2 mb-2" style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)', borderColor: '#EAB308' }}>
                                      <code className="font-mono text-xs" style={{ color: '#000000' }}>{line}</code>
                                    </div>
                                  )
                                }
                                return (
                                  <div key={lineKey} style={{ color: '#000000' }}>
                                    {line}
                                  </div>
                                )
                              }
                            })}
                          </div>
                          <div className="flex gap-3">
                            <Button
                              onClick={handleExecuteInsert}
                              disabled={isExecutingInsert || (!!queryError && (queryError.includes('🚨 Issues Found:') || queryError.includes('Missing required columns')))}
                              className={`${(!!queryError && (queryError.includes('🚨 Issues Found:') || queryError.includes('Missing required columns'))) ? 'bg-gray-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'} text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm`}
                            >
                              {isExecutingInsert ? (
                                <>
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                  Executing...
                                </>
                              ) : (!!queryError && (queryError.includes('🚨 Issues Found:') || queryError.includes('Missing required columns'))) ? (
                                <>
                                  <AlertTriangle className="w-4 h-4" />
                                  Fix Issues First
                                </>
                              ) : (
                                <>
                                  <Play className="w-4 h-4" />
                                  Execute Query
                                </>
                              )}
                            </Button>
                            <Button
                              onClick={() => {
                                setGeneratedSQL('')
                                setQueryExplanation('')
                                setQueryExplanationDetail('')
                                setQueryError('')
                                setIsInsertBlocked(false)
                                setIsExplanationExpanded(false)
                              }}
                              variant="outline"
                              className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                            >
                              <X className="w-4 h-4" />
                              Cancel
                            </Button>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* UPDATE Warning Section with Action Buttons - SAFETY PREVIEW (when isUpdateBlocked=true) */}
                  {showNLPResults && generatedSQL && queryError && isUpdateBlocked &&
                    !generatedSQL.toUpperCase().startsWith('DELETE') &&
                    !generatedSQL.toLowerCase().includes('delete_by_query') &&
                    !generatedSQL.toUpperCase().startsWith('CREATE') &&
                    !generatedSQL.toUpperCase().startsWith('DROP') &&
                    !generatedSQL.toUpperCase().startsWith('ALTER') &&
                    !generatedSQL.toUpperCase().startsWith('TRUNCATE') && (
                      <div className="mt-4 p-4 rounded-lg border" style={{ backgroundColor: 'rgba(234, 179, 8, 0.2)', borderColor: '#EAB308' }}>
                        <div className="flex items-start gap-2">
                          <AlertTriangle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#000000' }} />
                          <div className="flex-1">
                            <h4 className="text-sm font-medium mb-1" style={{ color: '#000000' }}>
                              🛡️ UPDATE Query Preview - Click Execute to Update
                            </h4>
                            <div className="text-sm whitespace-pre-line mb-4" style={{ color: '#000000' }}>
                              {queryError}
                            </div>
                            <div className="flex gap-3">
                              <Button
                                onClick={handleExecuteUpdate}
                                disabled={isExecutingUpdate}
                                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                {isExecutingUpdate ? (
                                  <>
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                    Executing...
                                  </>
                                ) : (
                                  <>
                                    <Play className="w-4 h-4" />
                                    Execute Query
                                  </>
                                )}
                              </Button>
                              <Button
                                onClick={() => {
                                  setGeneratedSQL('')
                                  setQueryExplanation('')
                                  setQueryError('')
                                  setIsUpdateBlocked(false)
                                }}
                                variant="outline"
                                className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                              >
                                <X className="w-4 h-4" />
                                Cancel
                              </Button>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                  {/* UPDATE/INSERT EXECUTION ERROR - Show when execution fails (isUpdateBlocked=false, has error) */}
                  {showNLPResults && generatedSQL && queryError && !isUpdateBlocked && !isInsertBlocked &&
                    (generatedSQL.toUpperCase().startsWith('UPDATE') || generatedSQL.toUpperCase().startsWith('INSERT')) && (
                      <div className="mt-4 p-6 rounded-lg border" style={{ backgroundColor: 'rgba(245, 158, 11, 0.1)', borderColor: '#F59E0B' }}>
                        <div className="flex items-start gap-2">
                          <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#F59E0B' }} />
                          <div className="flex-1">
                            <h4 className="text-sm font-medium mb-1 text-slate-900">
                              ❌ Query Execution Error
                            </h4>
                            <div className="text-sm whitespace-pre-line mb-4 text-slate-900">{queryError}</div>
                            <Button
                              onClick={() => {
                                setGeneratedSQL('')
                                setQueryExplanation('')
                                setQueryExplanationDetail('')
                                setQueryError('')
                                setIsUpdateBlocked(false)
                                setIsInsertBlocked(false)
                                setIsExplanationExpanded(false)
                              }}
                              variant="outline"
                              className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                            >
                              <X className="w-4 h-4" />
                              Clear Error
                            </Button>
                          </div>
                        </div>
                      </div>
                    )}

                  {/* Regular Query Explanation with Action Buttons */}
                  {/* Hide Query Explanation section when INSERT preview warning is shown (isInsertBlocked) */}
                  {/* Also hide for ElasticSearch and Neo4j as requested */}
                  {queryExplanation && !queryError && !isInsertBlocked &&
                    !['elasticsearch', 'neo4j'].includes(currentConnectionData?.channel) && (
                      <div className="mt-4 p-4 bg-blue-500/10 dark:bg-blue-500/10 rounded-lg border border-blue-500/20 dark:border-blue-500/20">
                        <div className="flex items-start gap-2">
                          <CheckCircle className="h-4 w-4 text-blue-400 mt-0.5 flex-shrink-0" />
                          <div className="flex-1">
                            {/* Success message - always visible */}
                            <p className="text-sm text-slate-700 dark:text-slate-300 mb-3">{queryExplanation}</p>

                            {/* Collapsible Query Explanation section - only show if we have detailed explanation */}
                            {queryExplanationDetail && (
                              <div className="mt-3">
                                <button
                                  onClick={() => setIsExplanationExpanded(!isExplanationExpanded)}
                                  className="flex items-center gap-2 w-full text-left hover:bg-blue-500/5 dark:hover:bg-blue-500/10 rounded-md p-2 -ml-2 transition-colors"
                                >
                                  <h4 className="text-sm font-medium text-blue-400 flex-1">Query Explanation</h4>
                                  {isExplanationExpanded ? (
                                    <ChevronUp className="h-4 w-4 text-blue-400 flex-shrink-0" />
                                  ) : (
                                    <ChevronDown className="h-4 w-4 text-blue-400 flex-shrink-0" />
                                  )}
                                </button>

                                {/* Expandable content */}
                                {isExplanationExpanded && (
                                  <div className="mt-2 p-3 bg-white/50 dark:bg-slate-800/50 rounded-md border border-blue-500/10 dark:border-blue-500/20">
                                    <div className="text-sm text-slate-700 dark:text-slate-300 whitespace-pre-wrap max-h-96 overflow-y-auto">
                                      {queryExplanationDetail.split('\n').map((line, index) => {
                                        // Handle markdown headers
                                        if (line.startsWith('### ')) {
                                          return (
                                            <h3 key={index} className="text-base font-semibold mt-3 mb-2 text-slate-900 dark:text-slate-100">
                                              {line.replace('### ', '')}
                                            </h3>
                                          )
                                        }
                                        if (line.startsWith('## ')) {
                                          return (
                                            <h2 key={index} className="text-lg font-semibold mt-4 mb-2 text-slate-900 dark:text-slate-100">
                                              {line.replace('## ', '')}
                                            </h2>
                                          )
                                        }
                                        if (line.startsWith('# ')) {
                                          return (
                                            <h1 key={index} className="text-xl font-semibold mt-4 mb-2 text-slate-900 dark:text-slate-100">
                                              {line.replace('# ', '')}
                                            </h1>
                                          )
                                        }
                                        // Handle bold text (**text**)
                                        if (line.includes('**')) {
                                          const parts = line.split(/(\*\*.*?\*\*)/g)
                                          return (
                                            <p key={index} className="mb-2">
                                              {parts.map((part, partIndex) => {
                                                if (part.startsWith('**') && part.endsWith('**')) {
                                                  return <strong key={partIndex}>{part.slice(2, -2)}</strong>
                                                }
                                                return <span key={partIndex}>{part}</span>
                                              })}
                                            </p>
                                          )
                                        }
                                        // Handle italic text (*text*)
                                        if (line.includes('*') && !line.includes('**')) {
                                          const parts = line.split(/(\*.*?\*)/g)
                                          return (
                                            <p key={index} className="mb-2">
                                              {parts.map((part, partIndex) => {
                                                if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
                                                  return <em key={partIndex}>{part.slice(1, -1)}</em>
                                                }
                                                return <span key={partIndex}>{part}</span>
                                              })}
                                            </p>
                                          )
                                        }
                                        // Regular line
                                        if (line.trim() === '') {
                                          return <br key={index} />
                                        }
                                        return (
                                          <p key={index} className="mb-2">
                                            {line}
                                          </p>
                                        )
                                      })}
                                    </div>
                                  </div>
                                )}
                              </div>
                            )}

                            {/* Show buttons for INSERT queries when not blocked */}
                            {(generatedSQL?.toUpperCase().includes('INSERT') || (!generatedSQL?.toLowerCase().includes('update_by_query') && (generatedSQL?.toLowerCase().includes('"doc"') || generatedSQL?.toLowerCase().includes('"document"')))) && (
                              <div className="flex gap-3 mt-4">
                                <Button
                                  onClick={handleExecuteInsert}
                                  disabled={isExecutingInsert}
                                  className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                                >
                                  {isExecutingInsert ? (
                                    <>
                                      <Loader2 className="w-4 h-4 animate-spin" />
                                      Executing...
                                    </>
                                  ) : (
                                    <>
                                      <Play className="w-4 h-4" />
                                      Execute Query
                                    </>
                                  )}
                                </Button>
                                <Button
                                  onClick={() => {
                                    setGeneratedSQL('')
                                    setQueryExplanation('')
                                    setQueryExplanationDetail('')
                                    setQueryError('')
                                    setIsInsertBlocked(false)
                                    setIsExplanationExpanded(false)
                                  }}
                                  variant="outline"
                                  className="border-red-500/50 text-red-400 hover:bg-red-500/10 px-4 py-2 rounded-lg font-medium transition-colors flex items-center gap-2 text-sm"
                                >
                                  <X className="w-4 h-4" />
                                  Cancel
                                </Button>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    )}
                </CardContent>
              </Card>
            )}

          {/* Simple DDL Warning Message for CREATE operations - Shown separately when Generated Query section is hidden */}
          {showNLPResults && generatedSQL && generatedSQL.toUpperCase().startsWith('CREATE') && queryError && (
            <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
              <CardContent className="pt-6">
                <div className="p-4 rounded-lg border" style={{ backgroundColor: 'rgba(178, 0, 3, 0.1)', borderColor: '#B20003' }}>
                  <div className="flex items-center gap-2">
                    <Shield className="h-5 w-5 flex-shrink-0" style={{ color: '#B20003' }} />
                    <div className="text-sm" style={{ color: '#B20003' }}>
                      {queryError}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* DELETE Analysis Section - REMOVED (using new unified warning system) */}

          {/* Relationship Explanation Section - Using Dedicated Component with Diagram View */}
          {/* Clarification View - When intent is unclear */}
          {showClarificationView && clarificationOptions && (
            <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <MessageCircle className="h-5 w-5 text-blue-500" />
                  <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                    What would you like to do?
                  </CardTitle>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <p className="text-gray-600 dark:text-gray-300 mb-4">
                    I need more information to understand what you're looking for. Please select one of the options below:
                  </p>
                  <div className="grid gap-3">
                    {clarificationOptions.map((option: any) => (
                      <button
                        key={option.type || option.label}
                        onClick={async () => {
                          // Store original question before closing the view
                          const originalQuestion = nlpQuery

                          // Close clarification view first
                          setShowClarificationView(false)
                          setClarificationOptions(null)

                          // Modify the question to include intent hint to help LLM understand
                          // For relationship explanation, use a very explicit format that the LLM will recognize
                          let modifiedQuestion: string
                          if (option.type === "QUERY_EXECUTION") {
                            // For query execution, explicitly prepend instruction to force query intent
                            // This prevents the "ambiguous intent" loop when the question contains both data and relationship keywords
                            // e.g. "show data and relationships" -> "Generate a database query for: show data and relationships"
                            modifiedQuestion = `Generate a database query for: ${originalQuestion}`
                            console.log("🔵 User selected QUERY_EXECUTION, modified question:", modifiedQuestion)
                          } else if (option.type === "RELATIONSHIP_EXPLANATION") {
                            // Use explicit format that matches the prompt examples for RELATIONSHIP_EXPLANATION
                            // This format is designed to be clearly recognized as relationship explanation intent
                            modifiedQuestion = `I want to understand how tables are connected in the database. Explain the relationship between the tables mentioned in this question: ${originalQuestion}`
                            console.log("🔗 User selected RELATIONSHIP_EXPLANATION, modified question:", modifiedQuestion)
                          } else {
                            modifiedQuestion = "Show schema information: " + originalQuestion
                            console.log("📋 User selected SCHEMA_INFO, modified question:", modifiedQuestion)
                          }

                          // Update nlpQuery state to reflect the modified question
                          setNlpQuery(modifiedQuestion)

                          // Small delay to ensure state updates are processed
                          await new Promise(resolve => setTimeout(resolve, 100))

                          // Pass the modified question directly to handleGenerateQuery
                          // This avoids the async state update issue
                          await handleGenerateQuery(modifiedQuestion)
                        }}
                        className="p-4 text-left border-2 border-gray-200 dark:border-gray-700 rounded-lg hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-all cursor-pointer"
                      >
                        <div className="font-semibold text-gray-900 dark:text-white mb-1">
                          {option.label}
                        </div>
                        <div className="text-sm text-gray-600 dark:text-gray-400">
                          {option.description}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Relationship View */}
          {showRelationshipView && relationshipExplanation && (
            <div className="space-y-4">
              {/* Question Display for Relationship Explanation */}
              {displayedQuestion && (
                <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
                  <CardHeader>
                    <div className="flex items-center gap-2">
                      <MessageCircle className="h-5 w-5 text-blue-400" />
                      <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                        Question
                      </CardTitle>
                    </div>
                  </CardHeader>
                  <CardContent>
                    <p className="text-slate-700 dark:text-slate-300 text-base">
                      {displayedQuestion}
                    </p>
                  </CardContent>
                </Card>
              )}

              {/* Close Button */}
              <div className="flex justify-end">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setShowRelationshipView(false)
                    setRelationshipExplanation(null)
                    setShowNLPResults(false)
                    setDisplayedQuestion("")
                  }}
                  className="flex items-center gap-2"
                >
                  <X className="h-4 w-4" />
                  Close
                </Button>
              </div>

              {/* Use the RelationshipExplanationDisplay component with diagram support */}
              <RelationshipExplanationDisplay
                data={{
                  intent: "relationship_explanation",
                  relationship_info: relationshipExplanation,
                  schema: {}, // Schema is already in relationshipExplanation if needed
                  database_type: currentConnectionData?.channel || "unknown",
                  processing_time_ms: 0
                }}
              />
            </div>
          )}

          {/* Query Result Section - Hide for DELETE, INSERT, UPDATE, DDL, and Neo4j write warning queries. Also hide if empty when graph is showing */}
          {/* Explicitly hide Query Result section for vague queries */}
          {/* Hide if showing relationship view or clarification view */}
          {!showRelationshipView && !showClarificationView && showNLPResults && !isVagueQuery && shouldShowQueryResults(
            generatedSQL,
            queryError,
            queryResult,
            graphData,
            currentConnectionData?.channel,
            nlpProcessingState.isProcessing,
            isVagueQuery,
            isNeo4jWriteBlocked
          ) && (
              <Card className="border-slate-200 bg-white/95 backdrop-blur-xl shadow-xl dark:border-slate-800 dark:bg-slate-900/95">
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Table className="h-5 w-5 text-green-400" />
                    <CardTitle className="text-xl font-bold text-slate-900 dark:text-slate-100">
                      Query Result
                    </CardTitle>
                    {queryResult.length > 0 && (
                      <Badge variant="outline" className="ml-auto border-slate-300 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
                        {queryResult.length} {queryResult.length === 1 ? 'row' : 'rows'}
                      </Badge>
                    )}
                  </div>
                </CardHeader>
                <CardContent>
                  {/* Show loading state */}
                  {(isGeneratingQuery || nlpProcessingState.isProcessing) && (
                    <div className="flex flex-col items-center justify-center py-12">
                      <Loader2 className="w-8 h-8 animate-spin text-blue-400 mb-3" />
                      <span className="text-sm font-medium text-slate-700 dark:text-slate-200">
                        {isGeneratingQuery ? "Generating query..." : "Executing query..."}
                      </span>
                      <span className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                        {isGeneratingQuery ? "Please wait while we process your request" : "Processing your query results"}
                      </span>
                    </div>
                  )}

                  {/* Note: DELETE warnings are handled in the main warning section above (line 2374-2410) */}
                  {/* This duplicate section has been removed to prevent duplication of DELETE warnings */}


                  {/* Show error state for other queries */}
                  {/* Hide error for Neo4j write operations - they have their own inline warning */}
                  {!nlpProcessingState.isProcessing && queryError && !isInsertBlocked && !isUpdateBlocked && !isNeo4jWriteBlocked && (
                    <div className={`p-6 rounded-lg border ${queryError.includes("blocked") || queryError.includes("restricted") || queryError.includes("safety") || queryError.includes("Safety Protection")
                      ? "bg-orange-500/10 dark:bg-orange-500/10 border-orange-500/20 dark:border-orange-500/20"
                      : "bg-red-500/10 dark:bg-red-500/10 border-red-500/20 dark:border-red-500/20"
                      }`}>
                      <div className="flex items-start gap-2">
                        {queryError.includes("blocked") || queryError.includes("restricted") || queryError.includes("safety") || queryError.includes("Safety Protection") ? (
                          <Shield className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#B20003' }} />
                        ) : queryError.includes("Schema Mismatch") || queryError.includes("⚠️ Schema") ? (
                          <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#F59E0B' }} />
                        ) : queryError.includes("Table Creation Not Supported") || queryError.includes("🚫 Table Creation") ? (
                          <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#F59E0B' }} />
                        ) : (
                          <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" style={{ color: '#B20003' }} />
                        )}
                        <div className="flex-1">
                          {/* Don't show header for schema errors or CREATE TABLE errors - the message already includes the header */}
                          {!(queryError.includes("Schema Mismatch") || queryError.includes("⚠️ Schema") || queryError.includes("Table Creation Not Supported") || queryError.includes("🚫 Table Creation")) && (
                            <h4 className="text-sm font-medium mb-1" style={{ color: '#B20003' }}>
                              {queryError.includes("blocked") || queryError.includes("restricted") || queryError.includes("safety") || queryError.includes("Safety Protection")
                                ? "🛡️ Safety Warning - Query Blocked"
                                : "Query Execution Error"
                              }
                            </h4>
                          )}
                          <div className="text-sm mb-4" style={{
                            color: (queryError.includes("Schema Mismatch") || queryError.includes("⚠️ Schema") || queryError.includes("Table Creation Not Supported") || queryError.includes("🚫 Table Creation")) ? '#92400E' : '#B20003'
                          }}>
                            {queryError && (() => {
                              // Handle any escaped newlines (safeguard)
                              let messageToRender = queryError
                              if (messageToRender.includes('\\n')) {
                                messageToRender = messageToRender.replaceAll('\\n', '\n')
                              }

                              return messageToRender.split('\n').map((line: string, index: number, array: string[]) => {
                                const lineKey = `error-line-${index}`
                                const trimmedLine = line.trim()
                                const prevLine = index > 0 ? array[index - 1].trim() : ''
                                const nextLine = index < array.length - 1 ? array[index + 1].trim() : ''

                                // Skip empty lines but add spacing
                                if (!trimmedLine) {
                                  // Add more spacing before section headers
                                  if (nextLine && (nextLine.startsWith('💡') || nextLine.startsWith('📋') || nextLine.startsWith('🚫') || nextLine.startsWith('⚠️'))) {
                                    return <div key={lineKey} className="mb-3"></div>
                                  }
                                  return <div key={lineKey} className="mb-2"></div>
                                }

                                // Format main headers (🚫, ⚠️) - larger and more prominent
                                if (trimmedLine.startsWith('🚫') || trimmedLine.startsWith('⚠️')) {
                                  return (
                                    <div key={lineKey} className="mb-3 text-base font-bold" style={{ color: '#92400E' }}>
                                      {trimmedLine}
                                    </div>
                                  )
                                }

                                // Format section headers (📋, 💡) - medium weight
                                if (trimmedLine.startsWith('📋') || trimmedLine.startsWith('💡')) {
                                  return (
                                    <div key={lineKey} className="mb-2 mt-3 font-semibold" style={{ color: '#92400E' }}>
                                      {trimmedLine}
                                    </div>
                                  )
                                }

                                // Format bullet points with proper indentation
                                if (trimmedLine.startsWith('•')) {
                                  return (
                                    <div key={lineKey} className="ml-6 mb-1.5" style={{ color: '#92400E' }}>
                                      {trimmedLine}
                                    </div>
                                  )
                                }

                                // Format numbered lists
                                const numberMatch = trimmedLine.match(/^\d+\./)
                                if (numberMatch) {
                                  return (
                                    <div key={lineKey} className="ml-6 mb-1.5" style={{ color: '#92400E' }}>
                                      {trimmedLine}
                                    </div>
                                  )
                                }

                                // Regular text lines with proper spacing
                                const isAfterHeader = prevLine && (prevLine.startsWith('🚫') || prevLine.startsWith('⚠️') || prevLine.startsWith('📋') || prevLine.startsWith('💡'))
                                return (
                                  <div key={lineKey} className={`mb-1.5 ${isAfterHeader ? 'mt-1' : ''}`} style={{ color: '#92400E', lineHeight: '1.6' }}>
                                    {trimmedLine}
                                  </div>
                                )
                              })
                            })()}
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Show empty results state - only if not a blocked/error query */}
                  {!nlpProcessingState.isProcessing && !queryError && queryResult.length === 0 && generatedSQL &&
                    !isUpdateBlocked && !isInsertBlocked && (
                      <div className="text-center py-12">
                        <Database className="w-12 h-12 text-slate-400 mx-auto mb-4" />
                        <h3 className="text-lg font-semibold text-slate-900 mb-2">No Results Found</h3>
                        <p className="text-slate-700">
                          The query executed successfully but returned no data.
                        </p>
                      </div>
                  )}

                  {/* Show results table */}
                  {!nlpProcessingState.isProcessing && !queryError && queryResult.length > 0 && (
                    <>
                      <QueryAnalyticsPanel
                        rows={queryResult}
                        query={generatedSQL}
                        title={displayedQuestion || "Query Results"}
                      />
                      <div className={`${currentConnectionData?.channel === 'elasticsearch' ? 'w-full max-w-full max-h-[75vh]' : 'w-full max-w-full'} table-scrollbar overflow-x-auto overflow-y-auto rounded-xl border border-slate-200 bg-white dark:border-slate-700 dark:bg-slate-950`}>
                        <div className="rounded-xl">
                          <table className="enhanced-table">
                            <thead>
                              <tr className="border-b border-slate-200 bg-blue-50/90 dark:border-slate-700 dark:bg-slate-800/95">
                                {extractNeo4jColumns(queryResult).map((columnName) => (
                                  <th key={columnName} className="px-6 py-4 text-left text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-200">
                                    <div className="table-cell-content whitespace-nowrap" title={formatColumnHeader(columnName)}>
                                      {formatColumnHeader(columnName)}
                                    </div>
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
                              {(() => {
                                const columns = extractNeo4jColumns(queryResult)
                                const slicedResults = queryResult.slice(
                                  (queryResultPage - 1) * queryResultLimit,
                                  queryResultPage * queryResultLimit
                                )

                                return slicedResults.map((row, index) => {
                                  const rowKey = `query-result-row-${index}`

                                  return (
                                    <tr key={rowKey} className="transition-colors hover:bg-blue-50 dark:hover:bg-slate-800">
                                      {columns.map((columnName) => {
                                        const value = extractNeo4jValue(row, columnName)
                                        const cellValue = formatCellValue(value)

                                        return (
                                          <td key={columnName} className="px-6 py-4 text-sm text-slate-900 dark:text-slate-100">
                                            <div className="table-cell-content whitespace-nowrap overflow-hidden text-ellipsis" title={cellValue}>
                                              {cellValue}
                                            </div>
                                          </td>
                                        )
                                      })}
                                    </tr>
                                  )
                                })
                              })()}
                            </tbody>

                          </table>

                          {/* Pagination Footer */}

                        </div>

                      </div>
                      <div className="border-t border-slate-200 bg-blue-50/80 px-6 py-3 dark:border-slate-700 dark:bg-slate-900/90">
                        <div className="flex items-center justify-between">
                          <p className="text-xs text-slate-900 dark:text-slate-100">
                            Page {queryResultPage} of {Math.ceil(queryResult.length / queryResultLimit)}
                            ({Math.min(queryResultPage * queryResultLimit, queryResult.length)} of {queryResult.length} records)
                          </p>

                          {/* Pagination Controls */}
                          {queryResult.length > queryResultLimit && (
                            <div className="flex items-center gap-2">
                              {/* Previous Button */}
                              <Button
                                onClick={() => setQueryResultPage(prev => Math.max(1, prev - 1))}
                                disabled={queryResultPage === 1}
                                size="sm"
                                variant="outline"
                                className="border-slate-300 bg-white/70 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
                              >
                                Previous
                              </Button>

                              {/* Page Numbers */}
                              <div className="flex items-center gap-1 max-w-xl overflow-x-auto">
                                {(() => {
                                  const totalPages = Math.ceil(queryResult.length / queryResultLimit)
                                  const pageNumbers = generatePageNumbers(queryResultPage, totalPages)

                                  return pageNumbers.map((pageNum, idx) => {
                                    if (pageNum === '...') {
                                      const uniqueKey = `query-result-ellipsis-${queryResultPage}-${totalPages}-${idx}`
                                      return (
                                        <span key={uniqueKey} className="px-2 text-slate-900 dark:text-slate-100">
                                          ...
                                        </span>
                                      )
                                    }

                                    const page = pageNum as number
                                    const isActive = page === queryResultPage
                                    return (
                                      <Button
                                        key={page}
                                        onClick={() => setQueryResultPage(page)}
                                        size="sm"
                                        variant={isActive ? "default" : "outline"}
                                        className={getPaginationButtonClassName(isActive)}
                                      >
                                        {page}
                                      </Button>
                                    )
                                  })
                                })()}
                              </div>

                              {/* Next Button */}
                              <Button
                                onClick={() => setQueryResultPage(prev => Math.min(Math.ceil(queryResult.length / queryResultLimit), prev + 1))}
                                disabled={queryResultPage === Math.ceil(queryResult.length / queryResultLimit)}
                                size="sm"
                                variant="outline"
                                className="border-slate-300 bg-white/70 text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
                              >
                                Next
                              </Button>
                            </div>
                          )}
                        </div>
                      </div> </>
                  )}
                </CardContent>
              </Card>
            )}

          {/* Graph Visualization Section - Show AFTER table results for Neo4j when graph data exists */}
          {showNLPResults && graphData?.has_graph && currentConnectionData?.channel === 'neo4j' && !queryError && (
            <Neo4jGraphVisualization
              graphData={graphData}
              currentConnectionData={currentConnection}
              onExpandNode={handleExpandNode}
            />
          )}
        </main>

      {/* Bottom Query Bar */}
        <div className="border-t border-slate-200 bg-white p-4 shadow-lg backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900">
          <div className="mx-auto flex w-full max-w-4xl min-w-0 flex-col gap-3">
            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
                <Checkbox
                  checked={sandboxModeEnabled}
                  onCheckedChange={(checked) => setSandboxModeEnabled(Boolean(checked))}
                />
                <span className="font-medium">Sandbox Mode</span>
              </label>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                Dry-run writes without committing changes
              </span>
            </div>
            <div className="flex w-full min-w-0 items-center gap-3">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-300 dark:text-slate-500" />
                <Input
                  placeholder="What do you want to do? Ask me anything about your database..."
                  className="h-12 border-slate-300 bg-slate-50 pl-9 text-slate-900 placeholder-slate-500 focus:border-blue-400/50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder-slate-400"
                  value={nlpQuery}
                  onChange={(e) => setNlpQuery(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleGenerateQuery()}
                />
              </div>
              <Button
                onClick={() => handleGenerateQuery()}
                disabled={!nlpQuery.trim() || isGeneratingQuery || nlpProcessingState.isProcessing}
                className="h-12 shrink-0 bg-gradient-to-r from-blue-600 to-indigo-600 px-6 shadow-lg transition-all duration-200 hover:shadow-xl hover:from-blue-700 hover:to-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {(isGeneratingQuery || nlpProcessingState.isProcessing) ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4 mr-2" />
                    Generate Query
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      </div>

      {showProfilePanel && (
        <div className="fixed inset-0 z-[10000] flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-6 shadow-2xl dark:border-slate-800 dark:bg-slate-950">
            <div className="mb-6 flex items-start justify-between gap-4">
              <div>
                <h3 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Profile Settings</h3>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
                  Update your AskYourDB account details and theme preference.
                </p>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => setShowProfilePanel(false)}
                className="rounded-full"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>

            <form onSubmit={handleProfileSave} className="space-y-5">
              <div className="space-y-2">
                <label htmlFor="profile-name" className="text-sm font-medium text-slate-700 dark:text-slate-300">
                  Full Name
                </label>
                <Input
                  id="profile-name"
                  value={profileForm.full_name}
                  onChange={(event) => setProfileForm((prev) => ({ ...prev, full_name: event.target.value }))}
                  className="h-12"
                  required
                />
              </div>

              <div className="space-y-2">
                <label htmlFor="profile-email" className="text-sm font-medium text-slate-700 dark:text-slate-300">
                  Email
                </label>
                <Input
                  id="profile-email"
                  type="email"
                  value={profileForm.email}
                  onChange={(event) => setProfileForm((prev) => ({ ...prev, email: event.target.value }))}
                  className="h-12"
                  required
                />
              </div>

              <div className="space-y-2">
                <label htmlFor="profile-password" className="text-sm font-medium text-slate-700 dark:text-slate-300">
                  New Password
                </label>
                <Input
                  id="profile-password"
                  type="password"
                  value={profileForm.password}
                  onChange={(event) => setProfileForm((prev) => ({ ...prev, password: event.target.value }))}
                  className="h-12"
                  placeholder="Leave blank to keep the current password"
                />
              </div>

              <div className="space-y-3">
                <p className="text-sm font-medium text-slate-700 dark:text-slate-300">Theme Preference</p>
                <div className="grid grid-cols-2 gap-3">
                  {(["light", "dark"] as ThemeMode[]).map((mode) => {
                    const selected = profileForm.theme_preference === mode
                    return (
                      <button
                        key={mode}
                        type="button"
                        onClick={() => setProfileForm((prev) => ({ ...prev, theme_preference: mode }))}
                        className={cn(
                          "flex items-center justify-center gap-2 rounded-2xl border px-4 py-3 text-sm font-medium transition",
                          selected
                            ? "border-blue-500 bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300"
                            : "border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                        )}
                      >
                        {mode === "light" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
                        {mode === "light" ? "Light" : "Dark"}
                      </button>
                    )
                  })}
                </div>
              </div>

              {profileError ? (
                <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300">
                  {profileError}
                </div>
              ) : null}

              {profileSuccess ? (
                <div className="rounded-2xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700 dark:border-green-500/20 dark:bg-green-500/10 dark:text-green-300">
                  {profileSuccess}
                </div>
              ) : null}

              <div className="flex items-center justify-end gap-3">
                <Button type="button" variant="outline" onClick={() => setShowProfilePanel(false)}>
                  Cancel
                </Button>
                <Button
                  type="submit"
                  className="bg-blue-600 text-white hover:bg-blue-700"
                  disabled={authLoading}
                >
                  {authLoading ? "Saving..." : "Save Profile"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Floating Chat Button */}
      <button className="fixed bottom-6 right-6 w-14 h-14 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white rounded-full shadow-xl hover:shadow-2xl flex items-center justify-center transition-all duration-300 hover:scale-110 group">
        <MessageCircle className="h-6 w-6 group-hover:scale-110 transition-transform" />
      </button>
    </div>
  )
}
