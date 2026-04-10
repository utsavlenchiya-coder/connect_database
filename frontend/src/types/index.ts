/**
 * Database connection types and interfaces
 */

export interface DatabaseConnection {
  id: string
  name: string
  host: string
  port: number
  username: string
  password: string
  database?: string
  ssl?: boolean
  createdAt: Date
  updatedAt: Date
}

export interface ConnectionFormData {
  channel: string
  host: string
  port: string
  username: string
  password: string
  database: string
  ssl?: boolean
  sqliteFile?: File | null
  certificatePath?: string
}

export type ThemeMode = "light" | "dark"

export interface AuthUser {
  id: string
  email: string
  full_name: string
  theme_preference: ThemeMode
  created_at: string
  updated_at: string
}

export interface UserAuthResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: AuthUser
}

export interface UserOtpDeliveryResponse {
  email: string
  purpose: string
  expires_at: string
  otp?: string | null
  verify_token?: string | null
  send_email: boolean
}

export interface UserPasswordResetVerificationResponse {
  reset_token: string
  email: string
}

export interface UserChatHistoryEntry {
  id: string
  question: string
  generated_sql?: string | null
  response_summary?: string | null
  database_type?: string | null
  status: "success" | "error" | "warning" | "info"
  created_at: string
}

export interface SavedConnectionSummary {
  id: string
  name: string
  database_type: string
  host: string
  port: number
  username: string
  database?: string | null
  ssl: boolean
  certificate_path?: string | null
  last_used_at: string
  created_at: string
  updated_at: string
}

export interface SavedConnectionDetail extends SavedConnectionSummary {
  password: string
}

export type ConnectionStatus = "idle" | "connecting" | "success" | "error"

export interface ConnectionInfo {
  host: string
  port: number
  database: string
  username: string
  ssl_enabled: boolean
  timeout: number
  database_type?: string
}

export interface ConnectionState {
  status: ConnectionStatus
  message?: string
  error?: string
  connection_info?: ConnectionInfo
}

export interface DatabaseConfig {
  host: string
  port: number
  username: string
  password: string
  database?: string
  ssl?: boolean
  timeout?: number
  maxConnections?: number
}

export interface ValidationError {
  field: string
  message: string
}

export interface ApiResponse<T = any> {
  success: boolean
  data?: T
  error?: string
  message?: string
}

export interface PaginationParams {
  page: number
  limit: number
}

export interface ElasticsearchFieldSchema {
  field_name: string
  field_type: string
}

export interface DatabaseTable {
  name: string
  type: string
  estimated_rows: number
  size: string
  icon: string
  columns?: any[]  // For SQL databases
  fields?: ElasticsearchFieldSchema[]  // For Elasticsearch
}

export interface PaginatedTableData {
  data: Record<string, any>[]
  total_rows: number
  page: number
  limit: number
  total_pages: number
  has_next: boolean
  has_previous: boolean
}

export interface PaginatedResponse<T> {
  data: T[]
  pagination: {
    page: number
    limit: number
    total: number
    totalPages: number
    hasNext: boolean
    hasPrev: boolean
  }
}

export interface SQLiteFileInfo {
  filename: string
  fileSize: number
  validation: {
    valid: boolean
    version?: string
    database_name?: string
    table_count?: number
    file_size?: number
    error?: string
    error_code?: string
  }
}

export interface SQLiteConnectionRequest {
  database_type: "sqlite"
  database_file_path: string
  timeout?: number
}

// NLP Types
export type NLPProvider = "openai" | "claude" | "groq" | "gemini"
export type QueryType = "sql_generation" | "query_explanation" | "query_validation" | "schema_analysis" | "query_refinement"
export type ValidationStatus = "valid" | "invalid" | "warning"
export type IntentType = "query_execution" | "relationship_explanation" | "schema_info"

export interface ModelConfig {
  provider: "groq" | "gemini" | "openai"
  model_name: string
  api_key: string
}

export interface NLPQueryRequest {
  question: string
  database_type: string
  schema: Record<string, any>
  query_type?: QueryType
  provider?: NLPProvider
  model_config?: ModelConfig
  use_few_shot?: boolean
  max_retries?: number
  context?: Record<string, any>
}

// Relationship Explanation Types
export interface RelationshipInfo {
  from_table: string
  from_column: string
  to_table: string
  to_column: string
  relationship_type: string
  cardinality: string
  perspective?: string
  display_from?: string
  display_to?: string
}

export interface DiagramNode {
  id: string
  type: string
  position: { x: number; y: number }
  data: {
    label: string
    columns: string[]
    isPrimaryTable: boolean
  }
}

export interface DiagramEdge {
  id: string
  source: string
  target: string
  label: string
  type: string
  animated?: boolean
  style?: any
  data: {
    relationshipType: string
    fromColumn: string
    toColumn: string
  }
}

export interface DiagramData {
  nodes: DiagramNode[]
  edges: DiagramEdge[]
}

export interface RelationshipExplanationData {
  type: "relationship_explanation"
  explanation: string
  relationships: RelationshipInfo[]
  tables_involved: string[]
  summary: string
  diagram_data?: DiagramData
}

export interface RelationshipExplanationError {
  type: "error"
  error: string
}

export interface RelationshipExplanationResponse {
  intent: "relationship_explanation"
  relationship_info: RelationshipExplanationData | RelationshipExplanationError
  schema: Record<string, any>
  database_type: string
  processing_time_ms: number
}

export interface NLPQueryResponse {
  success: boolean
  query_type: QueryType
  result?: Record<string, any>
  sql_query?: string
  explanation?: string
  validation_result?: Record<string, any>
  analysis_result?: Record<string, any>
  provider: NLPProvider
  processing_metadata: Record<string, any>
  error_message?: string
  error_code?: string
  timestamp: string
}

export interface QueryValidationRequest {
  sql_query: string
  database_type: string
  schema: Record<string, any>
  provider?: NLPProvider
  model_config?: ModelConfig
}

export interface QueryValidationResponse {
  success: boolean
  valid: boolean
  status: ValidationStatus
  issues: string[]
  suggestions: string[]
  confidence: number
  validation_details: Record<string, any>
  provider: NLPProvider
  timestamp: string
}

export interface QueryExplanationRequest {
  sql_query: string
  database_type: string
  schema: Record<string, any>
  provider?: NLPProvider
  model_config?: ModelConfig
}

export interface QueryExplanationResponse {
  success: boolean
  explanation: string
  query_components: Record<string, any>
  complexity_score: number
  provider: NLPProvider
  timestamp: string
}

export interface SchemaAnalysisRequest {
  schema: Record<string, any>
  database_type: string
  provider?: NLPProvider
  model_config?: ModelConfig
}

export interface SchemaAnalysisResponse {
  success: boolean
  analysis_result: Record<string, any>
  relationships: Record<string, any>[]
  data_types: string[]
  constraints: string[]
  performance_notes: string[]
  business_logic: string[]
  common_patterns: string[]
  provider: NLPProvider
  timestamp: string
}

export interface QueryRefinementRequest {
  original_sql: string
  refinement_request: string
  database_type: string
  schema: Record<string, any>
  provider?: NLPProvider
  model_config?: ModelConfig
}

export interface QueryRefinementResponse {
  success: boolean
  original_sql: string
  refined_sql: string
  refinement_notes: string[]
  validation_result?: Record<string, any>
  provider: NLPProvider
  timestamp: string
}

export interface NLPApiResponse {
  success: boolean
  message: string
  data?: any
  error?: string
  error_code?: string
  processing_time_ms?: number
  timestamp: string
}

export interface NLPCapabilities {
  nlp_enabled: boolean
  available_providers: string[]
  services_initialized: Record<string, boolean>
  config_loaded: boolean
}

export interface NLPStats {
  services: Record<string, any>
  cache?: Record<string, any>
  rate_limits?: Record<string, any>
  few_shot?: Record<string, any>
}

export interface NLPProcessingState {
  isProcessing: boolean
  currentOperation?: string
  progress?: number
  error?: string
  result?: any
}
