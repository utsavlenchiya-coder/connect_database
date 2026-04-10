/**
 * API Configuration
 * 
 * Centralized configuration for API endpoints and settings.
 * This file provides a single source of truth for API URLs and configuration,
 * replacing hardcoded values scattered throughout the application.
 * 
 * Usage:
 *   import { API_CONFIG } from '@/config/api'
 *   const response = await fetch(`${API_CONFIG.BASE_URL}/api/v1/endpoint`)
 */

/**
 * Get the API base URL from environment variables.
 * Falls back to localhost:8000 for development if not set.
 * 
 * In production, ALWAYS set NEXT_PUBLIC_API_URL environment variable.
 * 
 * @returns {string} The base URL for the backend API
 */
const getApiBaseUrl = (): string => {
  // Get from environment variable (set in .env.local or .env.production)
  const envUrl = process.env.NEXT_PUBLIC_API_URL;

  // Fallback for development
  const fallbackUrl = 'http://localhost:8000';

  // Use environment variable if set, otherwise use fallback
  const baseUrl = envUrl || fallbackUrl;

  // Warning in production if using fallback
  if (process.env.NEXT_PUBLIC_ENVIRONMENT === 'production' && !envUrl) {
    console.error(
      '⚠️ WARNING: NEXT_PUBLIC_API_URL is not set in production! ' +
      'Using fallback URL which will likely fail. ' +
      'Please set NEXT_PUBLIC_API_URL in your environment variables.'
    );
  }

  return baseUrl;
};

/**
 * API Configuration Object
 * 
 * Contains all API-related configuration including:
 * - Base URL
 * - Common endpoints
 * - Request settings
 */
export const API_CONFIG = {
  /**
   * Base URL for the backend API
   * Configured via NEXT_PUBLIC_API_URL environment variable
   */
  BASE_URL: getApiBaseUrl(),

  /**
   * Common API endpoints
   * Provides type-safe endpoint paths
   */
  ENDPOINTS: {
    // Health check
    HEALTH: '/health',

    // Authentication
    AUTH: {
      PUBLIC_KEY: '/api/v1/auth/public-key',
      TOKEN: '/api/v1/auth/token',
      REFRESH: '/api/v1/auth/refresh',
      TOKENIZE_AI: '/api/v1/auth/tokenize-ai',
      LOGOUT: '/api/v1/auth/logout',
      REGISTER: '/api/v1/auth/register',
      LOGIN: '/api/v1/auth/login',
      ME: '/api/v1/auth/me',
      PROFILE: '/api/v1/auth/profile',
      CHAT_HISTORY: '/api/v1/auth/chat-history',
      CHAT_HISTORY_ITEM: '/api/v1/auth/chat-history',
      SAVED_CONNECTIONS: '/api/v1/auth/saved-connections',
      REGISTER_REQUEST_OTP: '/api/v1/auth/register/request-otp',
      REGISTER_VERIFY: '/api/v1/auth/register/verify',
      PASSWORD_RESET_REQUEST_OTP: '/api/v1/auth/password-reset/request-otp',
      PASSWORD_RESET_VERIFY: '/api/v1/auth/password-reset/verify',
      PASSWORD_RESET_CONFIRM: '/api/v1/auth/password-reset/confirm',
    },

    // Connection endpoints (Unified - supports all database types)
    CONNECTION: {
      TEST: '/api/v1/connection/test',
      TABLES: '/api/v1/connection/tables',
      SCHEMA: '/api/v1/connection/schema',
      DATA: '/api/v1/connection/data',
      DEFAULTS: '/api/v1/connection/defaults',
      VALIDATE_SQLITE_FILE: '/api/v1/connection/validate-sqlite-file',
      PREFETCH_SCHEMA: '/api/v1/connection/prefetch-schema',
      // SQLite-specific execution endpoints (file download operations)
      EXECUTE_INSERT_SQLITE: '/api/v1/connection/execute-insert-sqlite',
      EXECUTE_UPDATE_SQLITE: '/api/v1/connection/execute-update-sqlite',
    },

    // Query generation endpoints
    QUERY_GENERATION: {
      GENERATE_AND_EXECUTE: '/api/v1/query-generation/generate-and-execute',
      GENERATE_AND_EXECUTE_SQLITE: '/api/v1/query-generation/generate-and-execute-sqlite',
      VALIDATE_SQL: '/api/v1/query-generation/validate-sql',
      EXPLAIN_SQL: '/api/v1/query-generation/explain-sql',
      EXECUTE_INSERT: '/api/v1/query-generation/execute-insert',
      EXECUTE_UPDATE: '/api/v1/query-generation/execute-update',
      VALIDATE_MODEL_CONFIG: '/api/v1/query-generation/validate-model-config',
    },

    // Query executor endpoints
    QUERY_EXECUTOR: {
      EXECUTE: '/api/v1/query-executor/execute',
    },
  },

  /**
   * Default request settings
   */
  DEFAULT_HEADERS: {
    'Content-Type': 'application/json',
  },

  /**
   * Request timeout (milliseconds)
   */
  TIMEOUT: 30000, // 30 seconds
} as const;

/**
 * Helper function to build full API URL
 * 
 * @param endpoint - The endpoint path (e.g., '/api/v1/health')
 * @returns Full URL including base URL
 * 
 * @example
 * const url = buildApiUrl('/api/v1/health')
 * // Returns: 'http://localhost:8000/api/v1/health'
 */
export const buildApiUrl = (endpoint: string): string => {
  return `${API_CONFIG.BASE_URL}${endpoint}`;
};

/**
 * Helper function to make API requests with default configuration
 * 
 * @param endpoint - The endpoint path
 * @param options - Fetch options
 * @returns Fetch promise
 * 
 * @example
 * const data = await apiRequest('/api/v1/health', { method: 'GET' })
 */
export const apiRequest = async (
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> => {
  const url = buildApiUrl(endpoint);

  const defaultOptions: RequestInit = {
    headers: API_CONFIG.DEFAULT_HEADERS,
  };

  const mergedOptions = {
    ...defaultOptions,
    ...options,
    headers: {
      ...defaultOptions.headers,
      ...options.headers,
    },
  };

  return fetch(url, mergedOptions);
};

/**
 * Export for backward compatibility
 * @deprecated Use API_CONFIG.BASE_URL instead
 */
export const API_BASE_URL = API_CONFIG.BASE_URL;

// Type exports for better IDE support
export type ApiEndpoint = typeof API_CONFIG.ENDPOINTS;
export type ConnectionEndpoint = typeof API_CONFIG.ENDPOINTS.CONNECTION;
export type QueryGenerationEndpoint = typeof API_CONFIG.ENDPOINTS.QUERY_GENERATION;
export type QueryExecutorEndpoint = typeof API_CONFIG.ENDPOINTS.QUERY_EXECUTOR;
