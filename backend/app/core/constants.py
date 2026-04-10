"""
Application Constants

This module defines all constant values used throughout the application,
including error messages, regex patterns, status codes, configuration values,
and LLM-specific constants.

NOTE: LLM configuration constants are now loaded from settings.py and can be
      configured via environment variables. Other constants remain as compile-time
      values for performance and clarity.

Usage:
    from app.core.constants import (
        DEFAULT_MODEL,
        SQL_MAJOR_KEYWORDS,
        ERROR_NO_SCHEMA
    )
"""

from enum import Enum
from typing import Final


# ============================================================================
# LLM Configuration Constants (Loaded from Settings)
# ============================================================================
# These are loaded from environment variables via settings.py
# To override, set the corresponding env var in .env file
# 
# NOTE: These values are loaded lazily when accessed to support testing
# and different environments without import issues.
# ============================================================================
import os
def _get_settings():
    """
    Lazy import of settings to avoid circular imports.
    
    Returns:
        Settings: Application settings instance.
    """
    from app.core.settings import settings
    return settings

# LLM Model Configurations (read from settings/env vars)
# These provide default fallbacks if settings are not initialized
DEFAULT_MODEL: Final[str] = os.getenv('DEFAULT_MODEL', 'meta-llama/llama-4-maverick-17b-128e-instruct')
GROQ_MODEL: Final[str] = os.getenv('GROQ_MODEL', 'meta-llama/llama-4-maverick-17b-128e-instruct')
GROQ_MAX_TOKENS: Final[int] = 8000
GROQ_TEMPERATURE: Final[float] = 0.7

GEMINI_MODEL: Final[str] = 'gemini-2.0-flash-exp'
GEMINI_MAX_TOKENS: Final[int] = 2048
GEMINI_TEMPERATURE: Final[float] = 0.7

# Common Configuration
DEFAULT_MAX_TOKENS: Final[int] = 2048
DEFAULT_TEMPERATURE: Final[float] = 0.7
DEFAULT_MAX_RETRIES: Final[int] = 3
DEFAULT_TEST_TOKENS: Final[int] = 10
DEFAULT_TEST_TEMPERATURE: Final[float] = 0.1

# Retry Configuration
INITIAL_RETRY_DELAY: Final[int] = 1
RETRY_BACKOFF_BASE: Final[int] = 2

# Token Estimation
CHARACTERS_PER_TOKEN: Final[int] = 4

# SQL Formatting
DEFAULT_INDENT_SPACES: Final[int] = 2
DEFAULT_RESULT_LIMIT: Final[int] = 10
DEFAULT_MOCK_LIMIT: Final[int] = 1000

# Database Types
DB_TYPE_POSTGRESQL: Final[str] = "postgresql"
DB_TYPE_MYSQL: Final[str] = "mysql"
DB_TYPE_SQLITE: Final[str] = "sqlite"
DB_TYPE_ELASTICSEARCH: Final[str] = "elasticsearch"
DB_TYPE_NEO4J: Final[str] = "neo4j"

# SQL Keywords for Query Analysis (Define first to use in lists below)
SQL_GROUP_BY: Final[str] = 'GROUP BY'
SQL_ORDER_BY: Final[str] = 'ORDER BY'
SQL_HAVING: Final[str] = 'HAVING'
SQL_LIMIT: Final[str] = 'LIMIT'
SQL_WHERE: Final[str] = 'WHERE'
SQL_JOIN: Final[str] = 'JOIN'
SQL_SELECT: Final[str] = 'SELECT'
SQL_FROM: Final[str] = 'FROM'
SQL_LEFT_JOIN: Final[str] = 'LEFT JOIN'
SQL_RIGHT_JOIN: Final[str] = 'RIGHT JOIN'
SQL_INNER_JOIN: Final[str] = 'INNER JOIN'
SQL_OUTER_JOIN: Final[str] = 'OUTER JOIN'

# SQL Aggregate Functions
SQL_COUNT: Final[str] = 'COUNT('
SQL_SUM: Final[str] = 'SUM('
SQL_AVG: Final[str] = 'AVG('
SQL_MAX: Final[str] = 'MAX('
SQL_MIN: Final[str] = 'MIN('

# SQL Query Operations
SQL_DELETE_FROM: Final[str] = "DELETE FROM"
SQL_SELECT_COUNT_FROM: Final[str] = "SELECT COUNT(*) FROM"
SQL_NO_ACTION: Final[str] = "NO ACTION"

# SQL Keywords for Formatting (Using constants defined above)
SQL_MAJOR_KEYWORDS: Final[list] = [
    SQL_SELECT, SQL_FROM, SQL_WHERE, SQL_GROUP_BY, SQL_ORDER_BY, 
    SQL_HAVING, SQL_LIMIT, SQL_JOIN, SQL_LEFT_JOIN, SQL_RIGHT_JOIN, 
    SQL_INNER_JOIN, SQL_OUTER_JOIN
]

SQL_INDENT_INCREASE_KEYWORDS: Final[list] = [
    SQL_SELECT, SQL_JOIN, SQL_LEFT_JOIN, SQL_RIGHT_JOIN, SQL_INNER_JOIN, SQL_OUTER_JOIN
]

SQL_INDENT_DECREASE_KEYWORDS: Final[list] = [
    SQL_FROM, SQL_WHERE, SQL_GROUP_BY, SQL_ORDER_BY, SQL_HAVING, SQL_LIMIT
]

# Forbidden SQL Operations
FORBIDDEN_SQL_OPERATIONS: Final[list] = [
    'DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE'
]

# SQL Statement Types
SQL_QUERY_STARTERS: Final[list] = [
    'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'DROP', 'ALTER', 'WITH'
]

# Cypher Keywords (for Neo4j)
CYPHER_KEYWORDS: Final[list] = [
    "MATCH", "CREATE", "RETURN", "WITH", "UNWIND", "MERGE", "CALL", "OPTIONAL MATCH"
]

# Code Block Markers
MARKDOWN_SQL_BLOCK: Final[str] = '```sql'
MARKDOWN_JSON_BLOCK: Final[str] = '```json'
MARKDOWN_CYPHER_BLOCK: Final[str] = '```cypher'
MARKDOWN_CODE_BLOCK: Final[str] = '```'

# Common Regex Patterns
REGEX_MARKDOWN_BLOCKS: Final[str] = r'```(sql|json|cypher)?'
REGEX_SQL_PATTERN: Final[str] = (
    r'(?:here\s+is\s+the\s+(?:sql\s+)?query:?\s*)?(?:```sql\s*)?'
    r'(SELECT|INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|WITH)\b'
)
REGEX_SQL_END_PATTERN: Final[str] = r'^([^;]+;)'
REGEX_SELECT_PATTERN: Final[str] = r'SELECT\s+(.*?)\s+FROM'
REGEX_TABLE_PATTERN: Final[str] = r'(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
REGEX_COLUMN_PATTERN: Final[str] = r'([a-zA-Z_][a-zA-Z0-9_]*)'
REGEX_WORD_PATTERN: Final[str] = r'\w+'

# Trailing Conversational Patterns
TRAILING_CONVERSATIONAL_PATTERNS: Final[list] = [
    r'\s+However,.*$',
    r'\s+However\s+.*$',
    r'\s+Please\s+.*$',
    r'\s+Note\s+.*$',
    r'\s+You\s+might\s+.*$',
    r'\s+This\s+query\s+.*$',
]

# Error Messages - LLM
ERROR_INVALID_API_KEY: Final[str] = "API key not valid"
ERROR_FINISH_REASON: Final[str] = "finish_reason"
ERROR_NO_SCHEMA: Final[str] = "No schema information available"
ERROR_NO_SCHEMA_AVAILABLE: Final[str] = "No schema available"
ERROR_NO_TABLES: Final[str] = "No tables available"
ERROR_NO_COLUMNS_AVAILABLE: Final[str] = "(no columns available)"
ERROR_NO_RELATIONSHIPS_AVAILABLE: Final[str] = "(No relationships available)"
ERROR_NO_PROPERTIES_AVAILABLE: Final[str] = "(No properties available)"
ERROR_GEMINI_API_KEY_NOT_FOUND: Final[str] = "Gemini API key not found in config or environment"
ERROR_NO_RESPONSE_GEMINI_API: Final[str] = "No response from Gemini API"
ERROR_OPENAI_API_KEY_NOT_FOUND: Final[str] = "OpenAI API key not found in config or environment"
ERROR_NO_RESPONSE_OPENAI_API: Final[str] = "No response from OpenAI API"
ERROR_GROQ_API_KEY_NOT_FOUND: Final[str] = "Groq API key not found in config or environment"
ERROR_NO_RESPONSE_GROQ_API: Final[str] = "No response from Groq API"
ERROR_ELASTICSEARCH_PROMPT_TEMPLATE_EMPTY: Final[str] = "Elasticsearch user prompt template returned empty"

# Warning Messages - LLM
WARNING_INVALID_API_KEY: Final[str] = "Invalid API key, returning mock response for testing"
WARNING_SELECT_ALL: Final[str] = "Consider specifying columns instead of using SELECT *"
WARNING_NO_LIMIT: Final[str] = "Consider adding LIMIT clause to prevent large result sets"

# Warning Messages - Query Execution
WARNING_LARGE_DELETION: Final[str] = "🚨 Large-scale deletion detected - consider using batch operations"
WARNING_FOREIGN_KEY_EXISTS: Final[str] = "🔗 Foreign key constraints exist - deletion may affect related tables"
WARNING_REFERENCED_BY_OTHER: Final[str] = "⚠️ Other tables reference this table - deletion may fail"
WARNING_UPDATE_NO_WHERE_CLAUSE: Final[str] = "UPDATE query has no WHERE clause"
WARNING_CANNOT_CHECK_UPDATE_MATCH_COUNT: Final[str] = "Could not check UPDATE match count: {error}"

# Warning Messages - Query Analysis
WARNING_DELETE_RESTRICTED_DISPLAY_ONLY: Final[str] = "DELETE operations are restricted to display-only mode"
WARNING_QUERY_NOT_EXECUTED_SAFETY: Final[str] = "This query will not be executed for safety reasons"
RECOMMENDATION_REVIEW_QUERY_CAREFULLY: Final[str] = "Review the query carefully before considering execution"
WARNING_WILL_AFFECT_TABLE: Final[str] = "Will affect data in table: {table_name}"
WARNING_UPDATE_RESTRICTED_DISPLAY_ONLY: Final[str] = "UPDATE operations are restricted to display-only mode"
WARNING_WILL_MODIFY_TABLE: Final[str] = "Will modify data in table: {table_name}"
WARNING_INSERT_ONLY_POSTGRESQL: Final[str] = "INSERT operations only allowed for PostgreSQL (current: {database_type})"
WARNING_INSERT_ONLY_ALLOWED_DATABASES: Final[str] = "INSERT operations are only allowed for PostgreSQL, MySQL, and Elasticsearch databases. Current database type: {database_type}"
ERROR_UPDATE_RESTRICTED_DISPLAY_SAFETY: Final[str] = "UPDATE operations are restricted to display-only mode for safety. The query will be analyzed but not executed."
WARNING_QUERY_NOT_EXECUTED: Final[str] = "This query will not be executed"
INFO_INSERT_WILL_EXECUTE_POSTGRESQL: Final[str] = "INSERT operation will be executed on PostgreSQL database"
INFO_SELECT_SAFE_WILL_EXECUTE: Final[str] = "SELECT operation is safe and will be executed"
RECOMMENDATION_ADD_LIMIT_CLAUSE: Final[str] = "Consider adding LIMIT clause for large result sets"
WARNING_CANNOT_PERFORM_DETAILED_ANALYSIS: Final[str] = "Could not perform detailed analysis: {error}"

# Warning Messages - Field Validation
WARNING_QUERY_FIELDS_NOT_IN_SCHEMA: Final[str] = "⚠️ Query may not work correctly - uses field(s) not in schema: {fields}"
WARNING_FIELD_VALIDATION_NOT_IN_SCHEMA: Final[str] = "⚠️ Field validation warning: Query uses field(s) not in schema: {fields}"

# Warning Messages - Complex Query Operations
WARNING_SCHEMA_CHANGE_DETECTED_HEADER: Final[str] = "⚠️ Schema Change Detected\n\n"
WARNING_QUERY_DETAILS_HEADER: Final[str] = "⚠️ Query Details:\n"
WARNING_RISK_LEVEL_TEMPLATE: Final[str] = "⚠️ Risk Level: {risk_emoji} {risk_level}"
SUGGESTION_ADD_WHERE_CLAUSE: Final[str] = "💡 Suggestion: Consider adding a WHERE clause to limit the scope:\n"
SUGGESTION_DELETE_RELATIONSHIPS: Final[str] = "💡 Suggestion: If you want to delete relationships too, use:\n"
WARNING_UPDATE_OPERATION_DETECTED_HEADER: Final[str] = "⚠️ UPDATE Operation Detected\n\n"
WARNING_DELETE_PREVIEW_ONLY: Final[str] = "⚠️ DELETE operation detected - Only showing preview. No data will be deleted for safety."
WARNING_UPDATE_PREVIEW_ONLY: Final[str] = "⚠️ UPDATE operation detected - Only showing preview. No data will be updated for safety."
WARNING_INSERT_PREVIEW_ONLY: Final[str] = "⚠️ INSERT operation detected - Showing preview. Click 'Execute Query' to insert the data."
WARNING_DELETE_PREVIEW_WITH_COUNT: Final[str] = "🔒 DELETE query generated - Preview shows {count} document(s) would be affected. No data will be deleted for safety."
WARNING_DELETE_NO_MATCHING_DOCUMENTS: Final[str] = "🔒 DELETE query generated - No matching documents found. No data will be deleted for safety."
WARNING_UPDATE_PREVIEW_WITH_COUNT: Final[str] = "🔒 UPDATE query generated - Preview shows {count} document(s) would be affected. No data will be updated for safety."
WARNING_UPDATE_NO_MATCHING_DOCUMENTS: Final[str] = "🔒 UPDATE query generated - No matching documents found. No data will be updated for safety."
WARNING_INSERT_ELASTICSEARCH_PREVIEW: Final[str] = "🔒 INSERT query generated - Document preview shown. Click 'Execute Query' to insert the data into Elasticsearch."
WARNING_ELASTICSEARCH_DELETE_PREVIEW_BLOCKED: Final[str] = "🔒 This is a DELETE query preview. The actual delete operation has been blocked."

# Warning Messages - UPDATE/DELETE Analysis
WARNING_UPDATE_WOULD_AFFECT_RECORDS: Final[str] = "⚠️ This UPDATE operation would affect {count} record(s)"
WARNING_OTHER_TABLES_REFERENCE_UPDATE: Final[str] = "⚠️ Other tables reference this table - update may affect related data"
WARNING_FOREIGN_KEYS_DISABLED_SQLITE: Final[str] = "⚠️ Foreign keys are disabled in this SQLite database"
WARNING_UPDATE_NO_WHERE_ALL_ROWS: Final[str] = "🚨 UPDATE without WHERE clause affects ALL rows!"
RECOMMENDATION_SELECT_PREVIEW_UPDATE: Final[str] = "💡 First run a SELECT query to preview the records that would be updated"
RECOMMENDATION_USE_TRANSACTIONS_UPDATE: Final[str] = "🔒 Consider using transactions (BEGIN/COMMIT) for safe updates"
RECOMMENDATION_TEST_UPDATE_SUBSET: Final[str] = "✅ Test the UPDATE query on a small subset first"
WARNING_DELETE_WOULD_AFFECT_RECORDS: Final[str] = "⚠️ This DELETE operation would affect {count} record(s)"
RECOMMENDATION_SELECT_PREVIEW_DELETE: Final[str] = "💡 First run a SELECT query to preview the records that would be deleted"
RECOMMENDATION_USE_TRANSACTIONS_DELETE: Final[str] = "🔒 Consider using transactions (START TRANSACTION/COMMIT) for safe deletion"
RECOMMENDATION_TEST_DELETE_SUBSET: Final[str] = "✅ Test the DELETE query on a small subset first"

# Warning Messages - DDL Operations
WARNING_CREATE_WILL_ADD_OBJECTS: Final[str] = "🚨 CREATE operation will add new database objects"
WARNING_CREATE_MODIFY_SCHEMA: Final[str] = "⚠️ This will permanently modify database schema"
WARNING_DROP_PERMANENT_DELETE: Final[str] = "🚨 DROP operation will permanently delete database objects"
WARNING_DROP_CANNOT_UNDONE: Final[str] = "⚠️ This action cannot be undone"
WARNING_ALTER_MODIFY_STRUCTURE: Final[str] = "🚨 ALTER operation will modify existing database structure"
WARNING_ALTER_AFFECT_APPLICATIONS: Final[str] = "⚠️ This may affect existing applications"
WARNING_TRUNCATE_DELETE_ALL_DATA: Final[str] = "🚨 TRUNCATE operation will delete ALL data from table"
WARNING_TRUNCATE_CANNOT_UNDONE: Final[str] = "⚠️ This action cannot be undone"
RECOMMENDATION_REVIEW_TABLE_STRUCTURE: Final[str] = "💡 Review the table structure before execution"
RECOMMENDATION_TEST_CREATE_DEV: Final[str] = "🔒 Test the CREATE statement on a development database"
RECOMMENDATION_VERIFY_COLUMNS_TYPES: Final[str] = "✅ Verify column names and data types are correct"
RECOMMENDATION_SELECT_VERIFY_EXISTS: Final[str] = "💡 First run a SELECT query to verify the object exists"
RECOMMENDATION_ENSURE_NO_DEPENDENCIES: Final[str] = "⚠️ Ensure no applications depend on this table"
RECOMMENDATION_TEST_ALTER_DEV: Final[str] = "💡 Test the changes on a development database first"
RECOMMENDATION_VERIFY_DATA_TYPES: Final[str] = "⚠️ Verify data types are compatible"
RECOMMENDATION_USE_DELETE_WHERE: Final[str] = "💡 Consider using DELETE with WHERE clause for selective removal"
RECOMMENDATION_CHECK_REFERENCES: Final[str] = "⚠️ Check if other tables reference this data"

# Warning Messages - SQL Validation
WARNING_DROP_TABLE_DETECTED: Final[str] = "DROP TABLE detected - destructive operation"
WARNING_DROP_DATABASE_DETECTED: Final[str] = "DROP DATABASE detected - destructive operation"
WARNING_TRUNCATE_DETECTED: Final[str] = "TRUNCATE detected - deletes all table data"
WARNING_SQL_INJECTION_PATTERN: Final[str] = "Potential SQL injection pattern"
WARNING_SQL_COMMENT_DETECTED: Final[str] = "SQL comment detected - ensure it's intentional"
WARNING_SQL_INJECTION_ATTEMPT: Final[str] = "Potential SQL injection attempt"
RECOMMENDATION_USE_TRANSACTION_DELETE: Final[str] = "Consider using a transaction for DELETE operations"
RECOMMENDATION_USE_TRANSACTION_UPDATE: Final[str] = "Consider using a transaction for UPDATE operations"
RECOMMENDATION_SELECT_SPECIFIC_COLUMNS: Final[str] = "Consider selecting specific columns instead of SELECT *"
RECOMMENDATION_ADD_LIMIT_CLAUSE_VALIDATION: Final[str] = "Consider adding LIMIT clause to prevent large result sets"
RECOMMENDATION_QUERY_END_SEMICOLON: Final[str] = "Query doesn't end with semicolon (optional but recommended)"

# Warning Messages - Neo4j
ERROR_NEO4J_NODE_NOT_FOUND_WITH_PROPS: Final[str] = "❌ {label} node with {props} not found"
ERROR_NEO4J_NODE_NOT_FOUND: Final[str] = "❌ {label} node not found"
WARNING_NEO4J_NODE_CREATED_WITH_PROPS: Final[str] = "⚠️ {label} node with {props} was created (did not exist before)"
WARNING_NEO4J_NODE_CREATED: Final[str] = "⚠️ {label} node was created (did not exist before)"

# Mock Response Messages
MOCK_EXPLANATION_DEFAULT: Final[str] = (
    "This query retrieves 10 records from the users table, "
    "showing all available columns for each record."
)
MOCK_EXPLANATION_USERS: Final[str] = (
    "This query retrieves the top 10 most recently added users, showing their ID, first name, "
    "last name, email, and the date they were added. The results are ordered by the date they "
    "were added, with the most recent users first."
)
MOCK_EXPLANATION_ACTIVE_USERS: Final[str] = (
    "This query retrieves the top 10 most recently added active users, showing their ID, first name, "
    "last name, email, and status. The results are ordered by the date they were added, with the "
    "most recent users first."
)
MOCK_EXPLANATION_CUSTOMERS: Final[str] = (
    "This query retrieves the top 10 most recently added customers, showing their ID, name, email, "
    "phone number, and the date they were added. The results are ordered by the date they were added, "
    "with the most recent customers first."
)
MOCK_EXPLANATION_ORDERS: Final[str] = (
    "This query retrieves the top 10 most recent orders, showing their ID, customer ID, total amount, "
    "status, and order date. The results are ordered by the order date, with the most recent orders first."
)
MOCK_EXPLANATION_PRODUCTS: Final[str] = (
    "This query retrieves 10 products, showing their ID, name, price, category, and stock quantity. "
    "The results are ordered alphabetically by product name."
)

# Default Queries
DEFAULT_MOCK_QUERY: Final[str] = "SELECT * FROM users LIMIT 10"
DEFAULT_QUERY_LIMIT: Final[int] = 10

# Schema Formatting
SCHEMA_HEADER: Final[str] = "Database Schema:"
SCHEMA_SEPARATOR: Final[str] = "=" * 50
TABLE_PREFIX: Final[str] = "Table: "
COLUMNS_HEADER: Final[str] = "Columns:"
CONSTRAINTS_HEADER: Final[str] = "Constraints:"
NULLABLE_TEXT: Final[str] = "NULL"
NOT_NULLABLE_TEXT: Final[str] = "NOT NULL"

# Response Field Names
FIELD_SUCCESS: Final[str] = "success"
FIELD_ERROR: Final[str] = "error"
FIELD_MESSAGE: Final[str] = "message"
FIELD_DATA: Final[str] = "data"
FIELD_TIMESTAMP: Final[str] = "timestamp"
FIELD_VALID: Final[str] = "valid"
FIELD_ISSUES: Final[str] = "issues"
FIELD_SUGGESTIONS: Final[str] = "suggestions"

# Required Config Keys
REQUIRED_CONFIG_KEYS: Final[list] = ['api_key', 'model', 'max_tokens', 'temperature']

# Environment Variables
ENV_GOOGLE_API_KEY: Final[str] = 'GOOGLE_API_KEY'


# ============================================================================
# General Application Constants
# ============================================================================

# Application Version
APP_VERSION: Final[str] = "1.0.0"
APP_TITLE: Final[str] = "Database Connection Validator API"

# HTTP Methods
HTTP_METHODS_ALLOWED: Final[list] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]

# CORS Origins (Default - can be overridden by settings)
DEFAULT_CORS_ORIGINS: Final[list] = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:3002",
    "http://127.0.0.1:3002",
    "http://localhost:3003",
    "http://127.0.0.1:3003",
    "http://localhost:3004",
    "http://127.0.0.1:3004"
]

# Health Status
HEALTH_STATUS_HEALTHY: Final[str] = "healthy"

# File Extensions
ALLOWED_SQLITE_EXTENSIONS: Final[list] = ['.db', '.sqlite', '.sqlite3']

# Query Execution Constants
DEFAULT_QUERY_EXECUTION_LIMIT: Final[int] = 100
MAX_QUERY_EXECUTION_LIMIT: Final[int] = 1000
MIN_QUERY_EXECUTION_LIMIT: Final[int] = 1

# Pagination Constants
DEFAULT_PAGE_NUMBER: Final[int] = 1

# Regex Patterns - Query Execution
REGEX_OFFSET_PATTERN: Final[str] = r'OFFSET\s+(\d+)'

# Response Headers
HEADER_PROCESS_TIME: Final[str] = "X-Process-Time"

# Error Messages - Authentication
ERROR_INVALID_CREDENTIALS: Final[str] = "Invalid email or password"
ERROR_INVALID_TOKEN: Final[str] = "Invalid or expired token"
ERROR_TOKEN_EXPIRED: Final[str] = "Token has expired"
ERROR_USER_NOT_FOUND: Final[str] = "User not found"
ERROR_USER_ALREADY_EXISTS: Final[str] = "User with this email already exists"
ERROR_USER_NOT_ACTIVE: Final[str] = "User account is not active"
ERROR_EMAIL_NOT_VERIFIED: Final[str] = "Email address is not verified"

# Error Messages - Authorization
ERROR_INSUFFICIENT_PERMISSIONS: Final[str] = "Insufficient permissions to perform this action"
ERROR_ROLE_NOT_FOUND: Final[str] = "Role not found"
ERROR_PERMISSION_NOT_FOUND: Final[str] = "Permission not found"

# Error Messages - Password
ERROR_PASSWORD_TOO_WEAK: Final[str] = "Password does not meet security requirements"
ERROR_PASSWORDS_DO_NOT_MATCH: Final[str] = "Passwords do not match"
ERROR_INVALID_OLD_PASSWORD: Final[str] = "Current password is incorrect"
ERROR_PASSWORD_TOO_SHORT: Final[str] = "Password must be at least 8 characters long"
ERROR_PASSWORD_MISSING_UPPERCASE: Final[str] = "Password must contain at least one uppercase letter"
ERROR_PASSWORD_MISSING_LOWERCASE: Final[str] = "Password must contain at least one lowercase letter"
ERROR_PASSWORD_MISSING_DIGIT: Final[str] = "Password must contain at least one digit"
ERROR_PASSWORD_MISSING_SPECIAL: Final[str] = "Password must contain at least one special character"

# Error Messages - Database
ERROR_DATABASE_ERROR: Final[str] = "Database operation failed"
ERROR_RECORD_NOT_FOUND: Final[str] = "Record not found"
ERROR_DUPLICATE_ENTRY: Final[str] = "Duplicate entry. Record already exists"
ERROR_DATABASE_CONNECTION_ERROR: Final[str] = "DATABASE_CONNECTION_ERROR"
ERROR_DATABASE_VALIDATION_ERROR: Final[str] = "DATABASE_VALIDATION_ERROR"
ERROR_DATABASE_AUTHENTICATION_ERROR: Final[str] = "DATABASE_AUTHENTICATION_ERROR"
ERROR_DATABASE_TIMEOUT_ERROR: Final[str] = "DATABASE_TIMEOUT_ERROR"
ERROR_DATABASE_UNSUPPORTED_ERROR: Final[str] = "DATABASE_UNSUPPORTED_ERROR"
ERROR_DEBUG_MUST_BE_FALSE_PRODUCTION: Final[str] = "DEBUG must be False in production environment"
ERROR_CORS_ORIGIN_REQUIRED: Final[str] = "At least one CORS origin must be specified"
ERROR_SECRET_KEY_TOO_SHORT: Final[str] = "SECRET_KEY must be at least 32 characters long"
ERROR_REDIS_DB_RANGE: Final[str] = "REDIS_DB must be between 0 and 15"
ERROR_REDIS_PORT_RANGE: Final[str] = "REDIS_PORT must be between 1 and 65535"
ERROR_REDIS_TTL_INVALID: Final[str] = "REDIS_TTL must be greater than 0"

# Error Messages - File Handling
ERROR_NO_FILE_PROVIDED: Final[str] = "No file provided"
ERROR_INVALID_SQLITE_FILE: Final[str] = "Invalid SQLite file"

# Error Messages - Validation
ERROR_INVALID_INPUT: Final[str] = "Invalid input provided"
ERROR_INVALID_EMAIL_FORMAT: Final[str] = "Invalid email format"
ERROR_FIELD_REQUIRED: Final[str] = "This field is required"
ERROR_TABLE_NAME_REQUIRED: Final[str] = "Table name is required"
ERROR_QUESTION_REQUIRED: Final[str] = "Question is required"
ERROR_HOST_CANNOT_BE_EMPTY: Final[str] = "Host cannot be empty"
ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE: Final[str] = "Question cannot be empty or whitespace"
ERROR_API_KEY_CANNOT_BE_EMPTY: Final[str] = "API key cannot be empty"
ERROR_SCHEMA_MUST_BE_DICT: Final[str] = "Schema must be a dictionary"
ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY: Final[str] = "Schema must contain 'tables' key"
ERROR_SCHEMA_TABLES_MUST_BE_DICT: Final[str] = "Schema tables must be a dictionary"
ERROR_SCHEMA_MUST_CONTAIN_TABLES: Final[str] = "Schema must contain tables information"
ERROR_DATABASE_TYPE_REQUIRED: Final[str] = "Database type must be specified"
ERROR_SQL_QUERY_CANNOT_BE_EMPTY: Final[str] = "SQL query cannot be empty or whitespace"
ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY: Final[str] = "Original SQL query cannot be empty or whitespace"
ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY: Final[str] = "Refinement request cannot be empty or whitespace"
ERROR_UNKNOWN_ERROR_DEFAULT: Final[str] = "Unknown error"

# Error Messages - Query
ERROR_QUERY_EXECUTION_FAILED: Final[str] = "Query execution failed"
ERROR_QUERY_EXECUTION_ERROR: Final[str] = "QUERY_EXECUTION_ERROR"
ERROR_QUERY_VALIDATION_ERROR: Final[str] = "QUERY_VALIDATION_ERROR"
ERROR_QUERY_PROCESSING_ERROR: Final[str] = "QUERY_PROCESSING_ERROR"
ERROR_EXECUTION_ERROR: Final[str] = "EXECUTION_ERROR"
ERROR_FAILED_TO_GENERATE_SQL: Final[str] = "Failed to generate SQL query from the question"
ERROR_QUERY_BLOCKED_SAFETY: Final[str] = "Query blocked by AI safety filter. Please rephrase your question to be more specific about which data you want to see."
ERROR_MULTIPLE_STATEMENTS: Final[str] = "Multiple statements not allowed"
ERROR_UNSUPPORTED_QUERY: Final[str] = "Unsupported query type"
ERROR_ONLY_INSERT_ALLOWED: Final[str] = "Only INSERT queries are allowed through this endpoint"
ERROR_ONLY_UPDATE_ALLOWED: Final[str] = "Only UPDATE queries are allowed for manual execution"
ERROR_NO_SQL_QUERY_FOR_VALIDATION: Final[str] = "No SQL query found for validation"
ERROR_NO_SQL_QUERY_FOR_EXPLANATION: Final[str] = "No SQL query found for explanation"

# Error Messages - Formatted (with placeholders)
ERROR_QUERY_VALIDATION_ERROR_FORMATTED: Final[str] = "❌ Query Validation Error: {validation_error}"
ERROR_WITH_COLUMN_SUGGESTIONS_TEMPLATE: Final[str] = "{error_msg}\n\n💡 Available columns in referenced tables:\n{columns}"
ERROR_DATABASE_FETCHING_TABLES: Final[str] = "Database error fetching tables: {error}"
ERROR_FETCHING_TABLES: Final[str] = "Error fetching tables: {error}"
ERROR_DATABASE_FILE_READ_ERROR: Final[str] = "DATABASE_FILE_READ_ERROR"
ERROR_NO_ROWS_INSERTED: Final[str] = "No rows inserted"
ERROR_NO_MATCHING_RECORDS: Final[str] = "No matching records found"
ERROR_SQL_SYNTAX_ERROR: Final[str] = "SQL syntax error. Please rephrase your question more clearly."
ERROR_API_QUOTA_EXCEEDED: Final[str] = "API quota exceeded. Please try again later or contact support."
ERROR_AI_MODEL_UNAVAILABLE: Final[str] = "AI model temporarily unavailable. Please try again later."
ERROR_FAILED_TO_ANALYZE_RELATIONSHIPS: Final[str] = "Failed to analyze relationships"
ERROR_RELATIONSHIP_NOT_SUPPORTED: Final[str] = "Relationship explanation is only supported for PostgreSQL, MySQL, and SQLite."
ERROR_UNABLE_TO_UNDERSTAND_INPUT: Final[str] = "Unable to understand the natural language input"
ERROR_CONNECTION_REFUSED_INVALID_CREDENTIALS: Final[str] = "Connection refused: Invalid credentials"
ERROR_FILE_DOES_NOT_EXIST: Final[str] = "File does not exist"
ERROR_PATH_NOT_A_FILE: Final[str] = "Path is not a file"
ERROR_FILE_IS_EMPTY: Final[str] = "File is empty"
ERROR_SQLITE_ERROR: Final[str] = "SQLite error"
ERROR_VALIDATION_ERROR: Final[str] = "Validation error"
ERROR_PERMISSION_ERROR: Final[str] = "Permission Error: You don't have permission to access the requested data."
ERROR_SYNTAX_ERROR: Final[str] = "SQL Syntax Error: The generated query has invalid syntax. Please rephrase your question."
ERROR_UNKNOWN_DATABASE_ERROR: Final[str] = "Unknown database error"
ERROR_FAILED_TO_RETRIEVE_TABLES: Final[str] = "Failed to retrieve tables from database"
ERROR_UNKNOWN_ERROR_TYPE: Final[str] = "Unknown error of type {error_type}"
ERROR_INSERT_NO_ROWS_MESSAGE: Final[str] = "The INSERT query executed but did not insert any rows. This may indicate a constraint violation or invalid data."
ERROR_INSERT_NO_ROWS_SUGGESTION: Final[str] = "Please check for primary key conflicts, foreign key constraints, or data validation issues."
ERROR_FAILED_TO_EXECUTE_INSERT: Final[str] = "Failed to execute INSERT: {error}"
ERROR_INVALID_INPUT_PARAMETERS: Final[str] = "Invalid input parameters"
ERROR_DATABASE_FILE_PATH_EMPTY: Final[str] = "Database file path cannot be empty"
ERROR_DATABASE_FILE_NOT_FOUND: Final[str] = "Database file not found: {path}"
ERROR_DATABASE_FILE_NOT_READABLE: Final[str] = "Database file is not readable: {path}"
ERROR_CANNOT_READ_DATABASE_FILE: Final[str] = "Cannot read database file: {path}"
ERROR_DATABASE_LOCKED: Final[str] = "Database is locked - Another process may be using the database"
ERROR_DATABASE_CORRUPTED: Final[str] = "Database file is corrupted - The SQLite database file appears to be damaged"
ERROR_UNEXPECTED_ERROR: Final[str] = "Unexpected error: {error}"
ERROR_DATABASE_FILE_NOT_FOUND_DETAILED: Final[str] = "Database file not found - The specified file does not exist"
ERROR_DISK_IO_ERROR: Final[str] = "Disk I/O error - Check available disk space"
ERROR_SQLITE_CONNECTION_FAILED: Final[str] = "SQLite connection failed: {error}"
ERROR_INVALID_DATABASE_FILE: Final[str] = "Invalid database file: {error}"
ERROR_FAILED_TO_FETCH_TABLES: Final[str] = "Failed to fetch tables: {error}"
ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS: Final[str] = "Table '{table_name}' not found or has no columns"
ERROR_FAILED_TO_FETCH_TABLE_DATA: Final[str] = "Failed to fetch data from table '{table_name}': {error}"
ERROR_FAILED_TO_FETCH_TABLE_SCHEMA: Final[str] = "Failed to fetch schema from table '{table_name}': {error}"
ERROR_INVALID_USERNAME_OR_PASSWORD: Final[str] = "Invalid username or password"
ERROR_INVALID_NEO4J_CREDENTIALS: Final[str] = "Invalid Neo4j credentials"
ERROR_INVALID_ELASTICSEARCH_CREDENTIALS: Final[str] = "Invalid Elasticsearch credentials"
ERROR_DATABASE_FILE_PATH_REQUIRED_SQLITE: Final[str] = "Database file path is required for SQLite"
ERROR_USERNAME_REQUIRED: Final[str] = "Username is required for {database_type}"
ERROR_PASSWORD_REQUIRED: Final[str] = "Password is required for {database_type}"
ERROR_DATABASE_NAME_REQUIRED: Final[str] = "Database name is required for {database_type}"
ERROR_SQL_QUERY_REQUIRED: Final[str] = "SQL query is required"
ERROR_INVALID_FILE_TYPE: Final[str] = "Invalid file type. Allowed extensions: {extensions}"
ERROR_HOST_CANNOT_BE_EMPTY_OR_WHITESPACE: Final[str] = "Host cannot be empty or whitespace"
ERROR_DATABASE_FILE_PATH_REQUIRED: Final[str] = "Database file path is required for SQLite"
ERROR_USERNAME_REQUIRED_ELASTICSEARCH: Final[str] = "Username is required for Elasticsearch"
ERROR_PASSWORD_REQUIRED_ELASTICSEARCH: Final[str] = "Password is required for Elasticsearch"
ERROR_USERNAME_REQUIRED_NON_SQLITE: Final[str] = "Username is required for non-SQLite databases"
ERROR_PASSWORD_REQUIRED_NON_SQLITE: Final[str] = "Password is required for non-SQLite databases"
ERROR_DATABASE_NAME_REQUIRED_NON_SQLITE: Final[str] = "Database name is required for non-SQLite databases"
ERROR_DATABASE_FILE_PATH_CANNOT_BE_EMPTY: Final[str] = "Database file path cannot be empty or whitespace"
ERROR_OPERATION_FAILED: Final[str] = "Operation failed"
ERROR_SQLITE_FILE_VALIDATION_FAILED: Final[str] = "SQLite file validation failed: {error}"
ERROR_FILE_VALIDATION_ERROR: Final[str] = "File validation error: {error}"
ERROR_AUTHENTICATION_FAILED: Final[str] = "Authentication failed - Invalid username or password"
ERROR_FAILED_TO_FETCH_LABELS: Final[str] = "Failed to fetch labels: {error}"
ERROR_FAILED_TO_FETCH_DATA_FROM_LABEL: Final[str] = "Failed to fetch data from label '{label_name}': {error}"
ERROR_FAILED_TO_FETCH_SCHEMA_FROM_LABEL: Final[str] = "Failed to fetch schema from label '{label_name}': {error}"
ERROR_FAILED_TO_FETCH_INDICES: Final[str] = "Failed to fetch indices: {error}"
ERROR_FAILED_TO_FETCH_DATA_FROM_INDEX: Final[str] = "Failed to fetch data from index '{index_name}': {error}"
ERROR_FAILED_TO_FETCH_MAPPING_FROM_INDEX: Final[str] = "Failed to fetch mapping from index '{index_name}': {error}"
ERROR_FAILED_TO_FETCH_TABLE_DATA_USING_REQUESTS: Final[str] = "Failed to fetch table data using requests: {error}"
ERROR_FAILED_TO_FETCH_DATA_AFTER_RETRIES: Final[str] = "Failed to fetch data from table '{table_name}' after {max_retries} attempts"
ERROR_FAILED_TO_FETCH_DATABASE_SCHEMA: Final[str] = "Failed to fetch database schema: {error}"
ERROR_FAILED_TO_FETCH_SQLITE_DATABASE_SCHEMA: Final[str] = "Failed to fetch SQLite database schema: {error}"
ERROR_TABLE_NOT_FOUND_IN_SCHEMA: Final[str] = "Table '{table_name}' not found in schema"
ERROR_FAILED_TO_FETCH_SAMPLE_ROW: Final[str] = "Failed to fetch sample row from {table_name}: {error}"
ERROR_INVALID_CREDENTIALS: Final[str] = "Invalid credentials"
ERROR_QUESTION_CANNOT_BE_EMPTY: Final[str] = "Question cannot be empty"
ERROR_SQL_VALIDATION_FAILED: Final[str] = "Generated SQL failed validation after all retries"
ERROR_FAILED_TO_GENERATE_VALID_SQL: Final[str] = "Failed to generate valid SQL query"
ERROR_SQL_GENERATION_FAILED: Final[str] = "SQL generation failed: {error}"
ERROR_SQL_REFINEMENT_FAILED: Final[str] = "SQL refinement failed: {error}"
ERROR_SQL_EXPLANATION_FAILED: Final[str] = "SQL explanation failed: {error}"
ERROR_LLM_API_KEY_NOT_CONFIGURED: Final[str] = "❌ LLM API key is not configured or invalid. Please configure your API key in the model configuration page (/model-config), or check that your API key is correct and has the necessary permissions."
ERROR_MODEL_CONFIG_MISSING_FIELDS: Final[str] = "model_config is missing required fields: {missing}. Please provide provider, model_name, and api_key."
ERROR_API_KEY_CONFIGURATION_ERROR: Final[str] = "API key configuration error: {error}"
ERROR_INVALID_CONNECTION_DATA: Final[str] = "Invalid connection data: must contain at least one valid field"
ERROR_INVALID_CONNECTION_PARAMETERS: Final[str] = "Invalid connection parameters: {error}"
ERROR_FAILED_TO_GENERATE_SQL_REPHRASE: Final[str] = "Failed to generate SQL query from the question. Please try rephrasing your question."
WARNING_CREATE_INDEX_CANNOT_EXECUTE: Final[str] = "⚠️ CREATE INDEX operations cannot be executed through the query executor. Please use the Elasticsearch PUT API directly: PUT /index_name with the generated mapping/settings JSON."
WARNING_CREATE_INDEX_GENERATED: Final[str] = "✅ CREATE INDEX query generated. ⚠️ This query cannot be executed through the query executor."
WARNING_NEO4J_OPERATION_CONFIRMATION: Final[str] = "🛡️ Neo4j {operation_type} Operation - Confirmation Required\n\n"
WARNING_ACTION_CANNOT_BE_UNDONE: Final[str] = "⚠️ This action cannot be undone"
WARNING_NO_WHERE_CLAUSE_NEO4J: Final[str] = "⚠️ WARNING: No WHERE clause - this will affect ALL nodes of this label\n"
WARNING_NO_WHERE_CLAUSE_UPDATE: Final[str] = "⚠️ WARNING: This UPDATE has no WHERE clause and will affect ALL rows!\n\n"
WARNING_FIELD_VALIDATION: Final[str] = "⚠️ Field validation warning: Query uses field(s) not in schema: {fields}.\n\n"
WARNING_FIELD_VALIDATION_CHECK: Final[str] = "{fields}. Check field names!"
WARNING_INCOMPLETE_INSERT_QUERY: Final[str] = "WARNING: Incomplete INSERT query. Missing required values.\n\n"
WARNING_REQUIRED_COLUMNS: Final[str] = "Required columns:\n"
WARNING_NEO4J_NODES_NOT_FOUND: Final[str] = "⚠️ Warning: Cannot execute operation - Required nodes not found:\n\n"
WARNING_NEO4J_VERIFY_NODES: Final[str] = "\n\n💡 Please verify the node names and properties exist in your database."
WARNING_NEO4J_NODES_NEWLY_CREATED: Final[str] = "⚠️ Warning: Operation executed, but some nodes were newly created:\n\n"
WARNING_NEO4J_NODES_NEWLY_CREATED_FOOTER: Final[str] = "\n\n💡 These nodes did not exist in your database before this operation."
WARNING_DELETE_BLOCKED_SAFETY: Final[str] = "⚠️ DELETE operation blocked for safety. This query would affect the database."
WARNING_INSERT_REQUIRES_MANUAL: Final[str] = "⚠️ INSERT operation requires manual execution. Please review the generated query."
WARNING_UPDATE_BLOCKED_SAFETY: Final[str] = "⚠️ UPDATE operation blocked for safety. Please review the query before manual execution."
WARNING_UPDATE_REQUIRES_CONFIRMATION: Final[str] = "⚠️ UPDATE operation requires confirmation. Please review the query and click 'Execute Query' to proceed."
WARNING_NEO4J_OPERATION_REQUIRES_CONFIRMATION: Final[str] = "⚠️ Neo4j {operation_type} operation requires confirmation. Please review the query and click 'Execute Query' to proceed."
WARNING_DELETE_BLOCKED_SAFETY_TABLE: Final[str] = "⚠️ DELETE operation blocked for safety. This query would affect the '{table_name}' table."
WARNING_QUERY_EXECUTION_WARNINGS: Final[str] = "⚠️ Warning: Query execution completed with warnings. Please review the results."
WARNING_DELETE_PREVIEW: Final[str] = "⚠️ DELETE query preview - {count} document(s) would be affected. No data was deleted."
WARNING_DELETE_WITHOUT_WHERE: Final[str] = "DELETE without WHERE clause - will delete all rows"
WARNING_UPDATE_WITHOUT_WHERE: Final[str] = "UPDATE without WHERE clause - will update all rows"
WARNING_QUERY_JOINS_SLOW: Final[str] = "Query contains {join_count} JOINs - may be slow"
WARNING_CROSS_JOIN_DETECTED: Final[str] = "CROSS JOIN detected - can produce large result sets"
WARNING_LIKE_LEADING_WILDCARD: Final[str] = "LIKE with leading wildcard - cannot use indexes efficiently"
WARNING_INSERT_ZERO_ROWS: Final[str] = "⚠️ INSERT query resulted in 0 rows inserted"
WARNING_UPDATE_ZERO_ROWS: Final[str] = "⚠️ UPDATE query matched 0 rows - no data exists matching WHERE clause"
ERROR_SSL_CONNECTION_CLOUD: Final[str] = "SSL connection error for cloud Elasticsearch"
ERROR_SSL_CONNECTION_ERROR: Final[str] = "SSL connection error"
ERROR_SSL_CONNECTION_REQUIRED_CLOUD: Final[str] = "SSL connection required for cloud database"
ERROR_SSL_CONNECTION_REQUIRED_NEO4J: Final[str] = "SSL connection required for cloud Neo4j database"
ERROR_SSL_CERTIFICATE_ERROR: Final[str] = "SSL certificate error - Certificate may be invalid or missing"
ERROR_HOST_UNREACHABLE: Final[str] = "Host unreachable - Cannot resolve hostname"
ERROR_CONNECTION_ERROR: Final[str] = "Connection error: {error}"
ERROR_ELASTICSEARCH_ERROR: Final[str] = "Elasticsearch error: {error}"
ERROR_ELASTICSEARCH_INDEX_NOT_FOUND: Final[str] = "Index '{index_name}' not found"
ERROR_ELASTICSEARCH_SEARCH_FAILED: Final[str] = "Failed to search Elasticsearch index using requests: {error}"
ERROR_ELASTICSEARCH_INSERT_FAILED: Final[str] = "Failed to insert document using requests: {error}"
ERROR_ELASTICSEARCH_UPDATE_FAILED: Final[str] = "Failed to update Elasticsearch index using requests: {error}"
ERROR_INVALID_SQLITE_FILE_DETAILED: Final[str] = "Invalid SQLite file: {error}. Please ensure you're uploading a valid SQLite database file (.db, .sqlite, .sqlite3)."
ERROR_LLM_API_KEY_NOT_CONFIGURED_ENV: Final[str] = "❌ LLM API key is not configured or invalid. Please configure GOOGLE_API_KEY or GROQ_API_KEY in your environment variables."
ERROR_QUERY_VALIDATION_FAILED: Final[str] = "Query validation failed: {error}"
ERROR_FAILED_TO_EXECUTE_INSERT: Final[str] = "Failed to execute INSERT query: {error}"
ERROR_FAILED_TO_EXECUTE_UPDATE: Final[str] = "Failed to execute UPDATE query: {error}"
ERROR_DATABASE_NOT_FOUND: Final[str] = "Database '{database_name}' not found"
ERROR_MYSQL_ERROR: Final[str] = "MySQL error: {error}"
ERROR_VALIDATION_FAILED: Final[str] = "Validation failed: {error}"

# Error Messages - General
ERROR_INTERNAL_SERVER_ERROR: Final[str] = "Internal server error occurred"
ERROR_NOT_IMPLEMENTED: Final[str] = "Feature not implemented yet"
ERROR_FORBIDDEN: Final[str] = "Access forbidden"
ERROR_UNAUTHORIZED: Final[str] = "Authentication required"
ERROR_UNEXPECTED: Final[str] = "An unexpected error occurred. Please try again later."

# Success Messages - Authentication
SUCCESS_REGISTRATION: Final[str] = "Registration successful"
SUCCESS_LOGIN: Final[str] = "Login successful"
SUCCESS_LOGOUT: Final[str] = "Logout successful"
SUCCESS_PROFILE_UPDATED: Final[str] = "Profile updated successfully"

# Success Messages - Password
SUCCESS_PASSWORD_RESET: Final[str] = "Password reset successful"
SUCCESS_PASSWORD_CHANGED: Final[str] = "Password changed successfully"

# Success Messages - User Management
SUCCESS_USER_CREATED: Final[str] = "User created successfully"
SUCCESS_USER_UPDATED: Final[str] = "User updated successfully"
SUCCESS_USER_DELETED: Final[str] = "User deleted successfully"

# Success Messages - Role Management
SUCCESS_ROLE_CREATED: Final[str] = "Role created successfully"
SUCCESS_ROLE_UPDATED: Final[str] = "Role updated successfully"
SUCCESS_ROLE_DELETED: Final[str] = "Role deleted successfully"
SUCCESS_PERMISSION_ASSIGNED: Final[str] = "Permission assigned successfully"
SUCCESS_PERMISSION_REVOKED: Final[str] = "Permission revoked successfully"

# Success Messages - Query Execution
SUCCESS_QUERY_EXECUTED: Final[str] = "Query executed successfully"
SUCCESS_QUERY_GENERATED: Final[str] = "Query generated successfully"
SUCCESS_QUERY_GENERATED_BLOCKED: Final[str] = "Query generated successfully but execution blocked for safety"
SUCCESS_QUERY_VALIDATED: Final[str] = "Query validated successfully"
SUCCESS_QUERY_EXPLAINED: Final[str] = "Query explained successfully"
SUCCESS_SCHEMA_ANALYZED: Final[str] = "Schema analyzed successfully"
SUCCESS_UPDATE_EXECUTED: Final[str] = "UPDATE query executed successfully. {rows_affected} row(s) updated."
SUCCESS_QUERY_HISTORY_RETRIEVED: Final[str] = "Retrieved {count} query history records"
SUCCESS_USAGE_STATS_RETRIEVED: Final[str] = "Usage statistics retrieved successfully"
SUCCESS_TEMPLATES_RETRIEVED: Final[str] = "Retrieved {count} prompt templates"
SUCCESS_API_KEY_VALIDATED: Final[str] = "API key and model validated successfully"
SUCCESS_INSERTED_ROWS: Final[str] = "Successfully inserted {affected_rows} row(s) into table {table_name}"
SUCCESS_UPDATED_ROWS: Final[str] = "Successfully updated {affected_rows} row(s) in table {table_name}"
SUCCESS_NEO4J_OPERATION: Final[str] = "Successfully {operation_type} node(s) in Neo4j"
SUCCESS_ELASTICSEARCH_INSERTED: Final[str] = "Successfully inserted document into index {index_name}"

# Success Messages - Connection
SUCCESS_DEFAULT_CREDENTIALS_RETRIEVED: Final[str] = "Default credentials retrieved successfully"
SUCCESS_CONNECTED_POSTGRESQL: Final[str] = "Successfully connected to PostgreSQL database at {host}"
SUCCESS_CONNECTED_POSTGRESQL_CLOUD: Final[str] = "Successfully connected to cloud PostgreSQL database at {host}"
SUCCESS_CONNECTED_MYSQL: Final[str] = "Successfully connected to MySQL database at {host}"
SUCCESS_CONNECTED_MYSQL_CLOUD: Final[str] = "Successfully connected to cloud MySQL database at {host}"
SUCCESS_CONNECTED_NEO4J: Final[str] = "Successfully connected to Neo4j database '{database}' at {host}"
SUCCESS_CONNECTED_NEO4J_CLOUD: Final[str] = "Successfully connected to cloud Neo4j database '{database}' at {host}"
SUCCESS_CONNECTED_ELASTICSEARCH: Final[str] = "Successfully connected to Elasticsearch cluster '{cluster_name}' at {host}"
SUCCESS_CONNECTED_ELASTICSEARCH_CLOUD: Final[str] = "Successfully connected to cloud Elasticsearch cluster '{cluster_name}' at {host}"
SUCCESS_CONNECTED_SQLITE: Final[str] = "Successfully connected to SQLite database at {db_path}"

# Error Messages - Connection
ERROR_NO_DEFAULT_CREDENTIALS: Final[str] = "No default credentials configured"
ERROR_SCHEMA_FETCH_RETURNED_NONE: Final[str] = "Schema fetch returned None"
ERROR_CONNECTION_REFUSED: Final[str] = "Connection refused - Server may be down or port may be blocked"
ERROR_CONNECTION_TIMEOUT: Final[str] = "Connection timeout - Server may be unreachable or slow"
ERROR_FAILED_TO_PROCESS_QUERY: Final[str] = "Failed to process query: {error}"
ERROR_FAILED_TO_EXECUTE_UPDATE: Final[str] = "Failed to execute UPDATE: {error}"
ERROR_INVALID_API_KEY_CHECK: Final[str] = "Invalid API key. Please check your API key and try again."
ERROR_INVALID_MODEL_NAME: Final[str] = "Invalid model name: {model_name}. Please check the model name and try again."
ERROR_INVALID_MODEL_NAME_REASON: Final[str] = "Invalid model name"
ERROR_INVALID_ENDPOINT_MODEL: Final[str] = "Invalid endpoint or model name: {model_name}. Please check the model name and try again."
ERROR_FAILED_TO_CONNECT_API: Final[str] = "Failed to connect to {provider} API. Please check your internet connection and try again."
ERROR_FAILED_TO_UPDATE_DOCUMENTS: Final[str] = "Failed to update documents individually: {error}"
ERROR_FAILED_TO_INSERT_DOCUMENT: Final[str] = "Failed to insert document: {error}"
ERROR_FAILED_TO_INSERT_DOCUMENT_BOTH: Final[str] = "Failed to insert document: Both client and requests fallback failed. Client error: {client_error}, Fallback error: {fallback_error}"
ERROR_INVALID_ELASTICSEARCH_DSL: Final[str] = "Invalid Elasticsearch DSL query: {error}"
ERROR_NEED_MORE_INFORMATION: Final[str] = "I need more information to understand what you're looking for."

# Query Generation Messages
MSG_QUERY_NOT_EXECUTED: Final[str] = "\n\n✅ The query was generated for your review but NOT executed."
MSG_QUERY_NOT_EXECUTED_LOCKED: Final[str] = "\n\n🔒 The query was NOT executed."
MSG_FETCHING_SCHEMA: Final[str] = "Fetching database schema..."
MSG_GENERATING_SQL: Final[str] = "Generating SQL query..."
MSG_EXECUTING_QUERY: Final[str] = "Executing query..."
MSG_SCHEMA_ERROR: Final[str] = "⚠️ Schema Mismatch\n\nThe table(s) or column(s) you mentioned don't exist in this database."
MSG_MALFORMED_QUERY: Final[str] = "Your question cannot be answered with the current database schema. Please ask a question related to the available data."
MSG_CREATE_TABLE_NOT_SUPPORTED: Final[str] = "⚠️ CREATE TABLE operations are not supported. You can only query existing tables."

# Log Messages
LOG_TESTING_CONNECTION: Final[str] = "Testing {database_type} connection"
LOG_QUERY_EXECUTION: Final[str] = "Executing query on {database_type}"
LOG_TABLES_FOUND: Final[str] = "Found {count} tables: {tables}"

# Regex Patterns
REGEX_EMAIL: Final[str] = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
REGEX_PASSWORD: Final[str] = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$'
REGEX_USERNAME: Final[str] = r'^[a-zA-Z0-9_-]{3,30}$'
REGEX_PHONE: Final[str] = r'^\+?[1-9]\d{1,14}$'

# HTTP Status Codes
HTTP_OK: Final[int] = 200
HTTP_CREATED: Final[int] = 201
HTTP_ACCEPTED: Final[int] = 202
HTTP_NO_CONTENT: Final[int] = 204
HTTP_BAD_REQUEST: Final[int] = 400
HTTP_UNAUTHORIZED: Final[int] = 401
HTTP_FORBIDDEN: Final[int] = 403
HTTP_NOT_FOUND: Final[int] = 404
HTTP_CONFLICT: Final[int] = 409
HTTP_UNPROCESSABLE_ENTITY: Final[int] = 422
HTTP_INTERNAL_SERVER_ERROR: Final[int] = 500
HTTP_NOT_IMPLEMENTED: Final[int] = 501
HTTP_SERVICE_UNAVAILABLE: Final[int] = 503




class TokenType(str, Enum):
    """Token types."""
    
    ACCESS = "access"
    REFRESH = "refresh"


class OTPPurpose(str, Enum):
    """OTP purposes."""
    
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"
    TWO_FACTOR_AUTH = "two_factor_auth"


# Role names (predefined roles)
SUPER_ADMIN_ROLE = "super_admin"
ADMIN_ROLE = "admin"
USER_ROLE = "user"

# Default roles to create on initialization
DEFAULT_ROLES = [
    {
        "name": SUPER_ADMIN_ROLE,
        "description": "Super Administrator with full system access"
    },
    {
        "name": ADMIN_ROLE,
        "description": "Administrator with limited system access"
    },
    {
        "name": USER_ROLE,
        "description": "Regular user with basic access"
    },
]

# Pagination defaults
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100

# Cache TTL (Time To Live) in seconds
CACHE_TTL_SHORT = 300  # 5 minutes
CACHE_TTL_MEDIUM = 1800  # 30 minutes
CACHE_TTL_LONG = 3600  # 1 hour

# Rate limiting defaults
RATE_LIMIT_PER_MINUTE = 60
RATE_LIMIT_PER_HOUR = 1000

# ============================================================================
# Validation Messages (for avoiding duplicate literals)
# ============================================================================

# Port Validation
ERROR_PORT_RANGE: Final[str] = "Port must be between 1 and 65535"
ERROR_HOST_ADDRESS_CANNOT_BE_EMPTY: Final[str] = "Host address cannot be empty"
ERROR_USERNAME_CANNOT_BE_EMPTY: Final[str] = "Username cannot be empty"
ERROR_PASSWORD_CANNOT_BE_EMPTY: Final[str] = "Password cannot be empty"
ERROR_DATABASE_NAME_CANNOT_BE_EMPTY: Final[str] = "Database name cannot be empty"

# Example Timestamps (for API documentation)
EXAMPLE_TIMESTAMP_ISO: Final[str] = "2024-01-01T12:00:00Z"
EXAMPLE_TIMESTAMP_ISO_MS: Final[str] = "2024-01-01T12:00:00.000Z"

# Common Error Fragments
ERROR_NOT_FOUND: Final[str] = "not found"
ERROR_NOT_SUPPORTED: Final[str] = "not supported"
ERROR_DEFAULT_MESSAGE: Final[str] = "Check your connection parameters and try again"

# ============================================================================
# API Endpoint Documentation
# ============================================================================

# Endpoint Descriptions
DESC_NO_AUTH_REQUIRED: Final[str] = "No authentication required."
DESC_SAFETY_RESTRICTIONS: Final[str] = "Safety Restrictions"

# Schema Field Descriptions
DESC_DATABASE_SCHEMA: Final[str] = "Database schema information"
DESC_NLP_PROVIDER_USED: Final[str] = "NLP provider that was used"
DESC_DATABASE_TYPE: Final[str] = "Type of database"
DESC_SQL_EXAMPLE_ALL_USERS: Final[str] = "SELECT * FROM users;"
DESC_SQL_EXAMPLE_COMPLEX: Final[str] = "SELECT u.*, COUNT(o.id) as order_count FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id HAVING COUNT(o.id) > 5;"

# Client Identification
CLIENT_UNKNOWN: Final[str] = "unknown"

# ============================================================================
# Test Constants (for test_query_generation.py)
# ============================================================================

# SQL Query Fragments
TEST_FROM_STUDENTS: Final[str] = "FROM students"
TEST_SQL_BASIC_SELECT: Final[str] = "Basic SELECT"

# Test Data Values
TEST_DATA_CS: Final[str] = "Computer Science"
TEST_DIFFICULTY_EXTRA_HARD: Final[str] = "Extra Hard"

# ============================================================================
# Connection and Database Feature Constants
# ============================================================================

# Database Features
FEATURE_ACID_COMPLIANCE: Final[str] = "ACID compliance"

# ============================================================================
# Query Executor Constants
# ============================================================================

# Recommendation Messages for Query Execution
RECOMMENDATION_USE_LIMIT: Final[str] = "Use LIMIT clause to delete in smaller batches"
RECOMMENDATION_REVIEW_CASCADE: Final[str] = "Review CASCADE rules before proceeding"
RECOMMENDATION_DELETE_DEPENDENT: Final[str] = "Delete dependent records first or modify foreign key constraints"
RECOMMENDATION_PREVIEW_SELECT: Final[str] = "💡 First run a SELECT query to preview the records that would be deleted"
RECOMMENDATION_USE_TRANSACTION: Final[str] = "🔒 Consider using transactions (BEGIN/COMMIT) for safe deletion"
RECOMMENDATION_CREATE_BACKUP: Final[str] = "📋 Create a backup before performing large deletions"
RECOMMENDATION_CREATE_BACKUP_UPDATES: Final[str] = "📋 Create a backup before performing large updates"
RECOMMENDATION_CREATE_BACKUP_DDL: Final[str] = "📋 Create a backup before dropping objects"
RECOMMENDATION_CREATE_BACKUP_TRUNCATE: Final[str] = "📋 Create a backup before truncating"
RECOMMENDATION_TEST_SUBSET: Final[str] = "✅ Test the DELETE query on a small subset first"
RECOMMENDATION_ENSURE_REFERENCED_RECORDS: Final[str] = "Ensure referenced records exist in parent tables"
RECOMMENDATION_BATCH_INSERTION: Final[str] = "Consider batch insertion for large datasets"

# Warning Messages - Query Operations
WARNING_SAFETY_PROTECTION_INSERT: Final[str] = "🛡️ Safety Protection: {operation} operations require manual confirmation before execution."
WARNING_SAFETY_PROTECTION_DELETE: Final[str] = "🛡️ Safety Protection: {operation} operations are blocked to prevent accidental data loss."
WARNING_NEO4J_DELETE_BLOCKED: Final[str] = "🛡️ Safety Warning - Neo4j DELETE Query Blocked\n\n🚨 DELETE Operation Safety Analysis:\n\n⚠️ This query contains a DELETE operation that would modify your Neo4j database.\nFor your data safety, only read-only queries (MATCH, RETURN) are allowed.\n\n🔒 Safety Guidelines:\n• This DELETE query was generated but NOT executed\n• Your database data remains completely safe\n• Only SELECT/MATCH queries are executed automatically\n\n❌ Reason: {error_message}\n\n✅ No data was deleted. This is a display-only preview."
WARNING_NEO4J_WRITE_BLOCKED: Final[str] = "⚠️ Neo4j Write Operation Blocked - {error_message}\n\nOnly read-only Cypher queries (MATCH, RETURN) are allowed for safety.\nWrite operations must be executed manually after review."
WARNING_DELETE_BLOCKED_SAFETY: Final[str] = "🛡️ DELETE operation blocked for safety. Review the query carefully before manual execution. Your data remains safe."
WARNING_CRITICAL_DDL_BLOCKED: Final[str] = "🚨 CRITICAL: Destructive DDL operation blocked. This operation could permanently delete data or schema. Manual review required."
WARNING_WRITE_OPERATION_BLOCKED: Final[str] = "⚠️ Write operation blocked: {error_message}"
WARNING_CHANGES_NOT_PERSISTED: Final[str] = "Changes are not persisted. Original file was not modified."
WARNING_INCOMPLETE_INSERT: Final[str] = "WARNING: Incomplete INSERT query. Missing required values."
WARNING_TABLE_HAS_FK_CONSTRAINTS: Final[str] = "Table has foreign key constraints to: {tables}"
WARNING_INSERTING_MULTIPLE_ROWS: Final[str] = "Inserting {count} row(s) at once"

# Query Execution Thresholds
LARGE_DELETION_THRESHOLD: Final[int] = 100

# Neo4j Constants
NEO4J_TIME_MODULE: Final[str] = 'neo4j.time'

# ============================================================================
# Elasticsearch Constants
# ============================================================================

# Elasticsearch HTTP Headers
CONTENT_TYPE_JSON: Final[str] = "application/json"
ACCEPT_JSON: Final[str] = "application/json"
CONTENT_TYPE_HEADER: Final[str] = "Content-Type header"

# Elasticsearch Query Constants
ELASTICSEARCH_TARGET: Final[str] = "Elasticsearch documents"
CREATE_INDEX_REGEX: Final[str] = r'create\s+index'

# ============================================================================
# MySQL/Cloud Provider Constants
# ============================================================================

# MySQL Cloud Provider Domains
SKYSQL_DOMAIN: Final[str] = 'skysql.com'
SKYSQL_ALT_DOMAIN: Final[str] = 'skysql.net'
PLANETSCALE_DOMAIN: Final[str] = 'planetscale.com'
AWS_RDS_DOMAIN: Final[str] = '.rds.amazonaws.com'

# ============================================================================
# Query Impact Analysis Constants
# ============================================================================

# Query Analysis Error Messages
TABLE_NAME_EXTRACTION_ERROR: Final[str] = "Could not extract table name from query"

# ============================================================================
# Query Generation Constants
# ============================================================================

# Schema and Table Constants
UNKNOWN_TABLE: Final[str] = "unknown table"

# Schema Section Headers (for LLM prompts)
SCHEMA_HEADER_DATABASE_SCHEMA: Final[str] = "=== DATABASE SCHEMA ==="
SCHEMA_HEADER_NODE_LABELS: Final[str] = "=== NODE LABELS ==="
SCHEMA_HEADER_RELATIONSHIP_TYPES: Final[str] = "=== RELATIONSHIP TYPES ==="
SCHEMA_HEADER_STRICT_REQUIREMENTS: Final[str] = "=== STRICT REQUIREMENTS ==="
SCHEMA_HEADER_EXAMPLES: Final[str] = "=== EXAMPLES ==="
SCHEMA_HEADER_CRITICAL_INSTRUCTION: Final[str] = "=== CRITICAL INSTRUCTION ==="

# ============================================================================
# Logging Constants
# ============================================================================

# Date/Time Formatting
LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"

# Log Messages - Cache
LOG_CACHE_HIT_SQLITE_SCHEMA: Final[str] = "✅ [CACHE HIT] Using cached schema for SQLite"
LOG_CACHE_MISS_SQLITE_SCHEMA: Final[str] = "⚠️ [CACHE MISS] Fetching SQLite schema (will be cached)"
LOG_REDIS_CACHE_INITIALIZED: Final[str] = "✅ Redis cache initialized successfully"
LOG_FALLBACK_IN_MEMORY_CACHE: Final[str] = "⚠️ Falling back to in-memory cache"
LOG_REDIS_HIT_TEMPLATE: Final[str] = "✅ [REDIS HIT] Cached schema for {key}"
LOG_REDIS_MISS_TEMPLATE: Final[str] = "❌ [REDIS MISS] No cached schema for {key}"
LOG_MEMORY_HIT_TEMPLATE: Final[str] = "✅ [MEMORY HIT] Cached schema for {key}"
LOG_MEMORY_EXPIRED_TEMPLATE: Final[str] = "⚠️ [MEMORY EXPIRED] Cache expired for {key}"
LOG_MEMORY_MISS_TEMPLATE: Final[str] = "❌ [MEMORY MISS] No cached schema for {key}"
LOG_CACHE_HIT_SCHEMA_TEMPLATE: Final[str] = "✅ [CACHE HIT] Using cached schema for {key}"
LOG_CACHE_MISS_SCHEMA_TEMPLATE: Final[str] = "⚠️ [CACHE MISS] Schema NOT in cache for {key}"
LOG_CACHE_HIT_AFTER_WAIT_TEMPLATE: Final[str] = "✅ [CACHE HIT AFTER WAIT] Schema ready (took {time:.3f}s)"
LOG_CACHE_HIT_READY_TEMPLATE: Final[str] = "✅ [CACHE HIT] Schema ready (took {time:.2f}s)"
LOG_SCHEMA_FETCHED_TEMPLATE: Final[str] = "✅ Schema fetched in {time:.2f}s ({count} tables/nodes)"
LOG_SCHEMA_FETCHED_BATCH_TEMPLATE: Final[str] = "✅ Fetched schema for {successful}/{total} tables in {time:.2f}s (batch)"
LOG_SCHEMA_FETCHED_PARALLEL_TEMPLATE: Final[str] = "✅ Fetched schema for {successful}/{total} tables in {time:.2f}s (parallel)"
LOG_NEO4J_RELATIONSHIPS_FETCHED_TEMPLATE: Final[str] = "✅ Fetched {count} relationships from Neo4j"
LOG_NEO4J_SCHEMA_FETCHED_TEMPLATE: Final[str] = "✅ Fetched Neo4j schema: {nodes} nodes, {relationships} relationships"

# Log Messages - Routes
ERROR_PREFETCH_FAILED_SQLITE_NONE: Final[str] = "❌ [PREFETCH FAILED] Schema fetch returned None for SQLite file"
LOG_SCHEMA_PREFETCHED_SQLITE_TEMPLATE: Final[str] = "✅ Schema pre-fetched and cached: {count} tables available"
ERROR_PREFETCH_FAILED_SQLITE_TEMPLATE: Final[str] = "❌ [PREFETCH FAILED] Error pre-fetching SQLite schema: {error}"
ERROR_PREFETCH_FAILED_NONE_TEMPLATE: Final[str] = "❌ [PREFETCH FAILED] Schema fetch returned None for {host}/{database}"
LOG_SCHEMA_PREFETCHED_TEMPLATE: Final[str] = "✅ Schema pre-fetched and cached: {count} {type} available"
ERROR_PREFETCH_FAILED_TEMPLATE: Final[str] = "❌ [PREFETCH FAILED] Error pre-fetching schema for {host}/{database}: {error}"

# Log Messages - Query Generation
LOG_USING_MODEL_CONFIG_TEMPLATE: Final[str] = "✅ Using model_config: provider={provider}, model={model}, api_key={api_key}"
ERROR_MODEL_CONFIG_MISSING_FIELDS_TEMPLATE: Final[str] = "❌ model_config missing required fields: {fields}"
WARNING_NO_MODEL_CONFIG_ENV_TEMPLATE: Final[str] = "⚠️ No model_config provided, using .env config with provider: {provider}"
WARNING_ENV_API_KEYS_NOT_CONFIGURED: Final[str] = "⚠️ This may fail if .env API keys are not configured!"
LOG_NLP_CLIENT_INITIALIZED_TEMPLATE: Final[str] = "✅ NLP client initialized successfully: {client_type}"
ERROR_NLP_CLIENT_INIT_FAILED_TEMPLATE: Final[str] = "❌ Failed to initialize NLP client: {error}"
INFO_CREATE_INDEX_GENERATED_TEMPLATE: Final[str] = "✅ CREATE INDEX query generated. {warning}"

# Log Messages - Redis Cache
ERROR_REDIS_INITIALIZATION_FAILED: Final[str] = "Failed to initialize Redis: {error}"
ERROR_REDIS_CONNECTION_FAILED: Final[str] = "Failed to connect to Redis at {host}:{port}"
WARNING_REDIS_CLOSE_ERROR: Final[str] = "Error closing Redis connection: {error}"

# Error Messages - Database Connection (Generic)
ERROR_CLOSING_CURSOR: Final[str] = "Error closing cursor: {error}"
ERROR_CLOSING_CONNECTION: Final[str] = "Error closing connection: {error}"
ERROR_CLOSING_POSTGRESQL_CONNECTION: Final[str] = "Error closing PostgreSQL connection: {error}"
ERROR_CLOSING_MYSQL_CONNECTION: Final[str] = "Error closing MySQL connection: {error}"
ERROR_CLOSING_SQLITE_CONNECTION: Final[str] = "Error closing SQLite connection: {error}"
ERROR_CLOSING_ELASTICSEARCH_CONNECTION: Final[str] = "Error closing Elasticsearch connection: {error}"
ERROR_POSTGRESQL_ERROR: Final[str] = "PostgreSQL error: {error}"
ERROR_MYSQL_ERROR_FETCHING_TABLES: Final[str] = "MySQL error fetching tables: {str_error}"
ERROR_FETCHING_TABLES_FROM_POSTGRESQL: Final[str] = "Error fetching tables from PostgreSQL: {error}"
ERROR_FETCHING_DATA_FROM_POSTGRESQL_TABLE: Final[str] = "Error fetching data from PostgreSQL table '{table_name}': {error}"
ERROR_FETCHING_SCHEMA_FROM_POSTGRESQL_TABLE: Final[str] = "Error fetching schema from PostgreSQL table '{table_name}': {error}"
ERROR_FETCHING_TABLES_FROM_MYSQL: Final[str] = "Error fetching tables from MySQL: {error}"
ERROR_FETCHING_SCHEMA_FROM_MYSQL_TABLE: Final[str] = "Error fetching schema from MySQL table '{table_name}': {error}"
ERROR_POSTGRESQL_CONNECTION_FAILED: Final[str] = "PostgreSQL connection failed: {error}"
ERROR_MYSQL_CONNECTION_FAILED: Final[str] = "MySQL connection failed: {error}"
ERROR_DNS_RESOLUTION_FAILED: Final[str] = "DNS resolution failed for {host}: {error}"
ERROR_PORT_CONNECTIVITY_CHECK_FAILED: Final[str] = "Port connectivity check failed for {host}:{port}: {error}"
ERROR_TRANSIENT_MYSQL_ERROR: Final[str] = "Transient error (errno {errno}), retrying..."
ERROR_TRANSIENT_MYSQL_ERROR_RETRYING: Final[str] = "Transient MySQL error (errno {errno}), retrying..."
ERROR_NETWORK_ERROR_FETCHING_TABLES_MYSQL: Final[str] = "Network error fetching tables from MySQL: {error}"
ERROR_NETWORK_ERROR_CONNECTING_MYSQL: Final[str] = "Network error connecting to MySQL server: {error}"
ERROR_BATCH_SCHEMA_FETCH_POSTGRESQL: Final[str] = "Error in PostgreSQL batch schema fetch: {error}"
ERROR_BATCH_SCHEMA_FETCH_MYSQL: Final[str] = "Error in MySQL batch schema fetch: {error}"
ERROR_BATCH_SCHEMA_FETCH_SQLITE: Final[str] = "Error in SQLite batch schema fetch: {error}"

# Error Messages - Connection Routes and Services
ERROR_DATABASE_CONNECTION_ERROR_LOG: Final[str] = "Database connection error: {message}"
ERROR_UNEXPECTED_ERROR_TESTING_CONNECTION: Final[str] = "Unexpected error testing connection: {error}"
ERROR_VALIDATING_SQLITE_FILE: Final[str] = "Error validating SQLite file: {error}"
ERROR_TESTING_SQLITE_CONNECTION: Final[str] = "Error testing SQLite connection: {error}"
ERROR_SQLITE_CONNECTION_TEST_ERROR: Final[str] = "SQLite connection test error: {error}"
WARNING_FAILED_TO_CLEANUP_TEMP_FILE: Final[str] = "Failed to clean up temporary file {file_path}: {error}"
WARNING_EXISTING_REQUEST_FAILED: Final[str] = "Existing request failed: {error}, creating new request"
ERROR_FETCHING_SQLITE_TABLES: Final[str] = "Error fetching SQLite tables: {error}"
ERROR_FETCHING_SCHEMA: Final[str] = "Error fetching schema: {error}"
ERROR_FETCHING_SQLITE_SCHEMA: Final[str] = "Error fetching SQLite schema: {error}"
ERROR_FAILED_TO_RETRIEVE_TABLE_DATA: Final[str] = "Failed to retrieve data for table '{table_name}': {error}"
ERROR_FETCHING_SQLITE_TABLE_DATA: Final[str] = "Error fetching SQLite table data: {error}"
ERROR_SQLITE_QUERY_GENERATION_EXECUTION: Final[str] = "Error in SQLite query generation and execution: {error}"
ERROR_SQLITE_INSERT_EXECUTION: Final[str] = "SQLite INSERT execution error: {error}"
ERROR_EXECUTING_SQLITE_INSERT: Final[str] = "Error executing SQLite INSERT: {error}"
ERROR_SQLITE_UPDATE_EXECUTION: Final[str] = "SQLite UPDATE execution error: {error}"
ERROR_EXECUTING_SQLITE_UPDATE: Final[str] = "Error executing SQLite UPDATE: {error}"
ERROR_RETRIEVING_DEFAULT_CREDENTIALS: Final[str] = "Error retrieving default credentials: {error}"
ERROR_DURING_SQLITE_SCHEMA_FETCH: Final[str] = "Error during SQLite schema fetch: {error}"
ERROR_DURING_SCHEMA_FETCH: Final[str] = "Error during schema fetch: {error}"
ERROR_UNSUPPORTED_DATABASE_TYPE: Final[str] = "Unsupported database type: {database_type}. Supported types: {supported_types}"
ERROR_CONNECTION_TEST_FAILED: Final[str] = "Connection test failed for {database_type} to {host}:{port}: {error}"

# Error Messages - Query Generation Services
ERROR_SQLITE_QUERY_EXECUTION: Final[str] = "SQLite query execution error: {error}"
ERROR_ANALYZING_SQLITE_DDL_QUERY: Final[str] = "Error analyzing SQLite DDL query: {error}"
ERROR_EXTRACTING_UPDATED_COLUMNS: Final[str] = "Error extracting updated columns: {error}"
ERROR_FAILED_TO_GENERATE_INSERT_WARNING: Final[str] = "Failed to generate INSERT warning: {error}"
ERROR_FILE_VALIDATION_FAILED: Final[str] = "[{request_id}] ❌ File validation failed: {error}"
WARNING_NO_TABLES_FOUND_SQLITE: Final[str] = "[{request_id}] ⚠️ No tables found in SQLite database"
ERROR_SQLITE_SCHEMA_FETCHING_FAILED: Final[str] = "[{request_id}] ❌ SQLite schema fetching failed: {error}"
WARNING_EMPTY_SQL_QUERY_GENERATED_SQLITE: Final[str] = "[{request_id}] ⚠️ Empty SQL query generated for SQLite"
ERROR_SQLITE_SQL_GENERATION_FAILED: Final[str] = "[{request_id}] ❌ SQLite SQL generation failed: {error}"
ERROR_SQLITE_QUERY_EXECUTION_FAILED: Final[str] = "[{request_id}] ❌ SQLite query execution failed: {error}"
ERROR_CRITICAL_ERROR_SQLITE_GENERATE_EXECUTE: Final[str] = "[{request_id}] 💥 Critical error in SQLite generate-and-execute: {error}"
ERROR_FAILED_TO_GENERATE_EXPLANATION: Final[str] = "Failed to generate explanation: {error}"
ERROR_SQL_GENERATION_ERROR: Final[str] = "SQL generation error: {error}"
ERROR_CONNECTION_SETUP_FAILED: Final[str] = "[{request_id}] ❌ Connection setup failed: {error}"
WARNING_NO_NODES_FOUND: Final[str] = "[{request_id}] ⚠️ No nodes found in database"
WARNING_NO_TABLES_FOUND: Final[str] = "[{request_id}] ⚠️ No tables found in database"
ERROR_SCHEMA_FETCHING_FAILED: Final[str] = "[{request_id}] ❌ Schema fetching failed: {error}"
WARNING_EMPTY_SQL_QUERY_GENERATED: Final[str] = "[{request_id}] ⚠️ Empty SQL query generated"
ERROR_SQL_GENERATION_FAILED: Final[str] = "[{request_id}] ❌ SQL generation failed: {error}"
WARNING_COULD_NOT_FIX_ELASTICSEARCH_QUERY: Final[str] = "[{request_id}] ⚠️ Could not fix Elasticsearch query format: {error}"
ERROR_QUERY_EXECUTION_FAILED: Final[str] = "[{request_id}] ❌ Query execution failed: {error}"
ERROR_INTENT_DETECTION_FAILED: Final[str] = "Intent detection failed: {error}"
ERROR_RELATIONSHIP_ANALYSIS_FAILED: Final[str] = "Relationship analysis failed: {error}"
ERROR_SCHEMA_ANALYSIS_FAILED: Final[str] = "Schema analysis failed: {error}"
ERROR_FAILED_TO_ANALYZE_TABLE: Final[str] = "Failed to analyze table {table_name}: {error}"
ERROR_ANALYZING_DELETE_IMPACT: Final[str] = "Error analyzing DELETE impact: {error}"

# Warning Messages - Query Generation Services
WARNING_DELETE_OPERATION_BLOCKED_SAFETY: Final[str] = "⚠️ DELETE operation blocked for safety reasons."
WARNING_DELETE_OPERATION_ON_TABLE_BLOCKED: Final[str] = "⚠️ DELETE operation on '{target_table}' blocked for safety reasons."
WARNING_UPDATE_OPERATION_BLOCKED_SAFETY: Final[str] = "⚠️ UPDATE operation blocked for safety reasons."
WARNING_UPDATE_OPERATION_ON_TABLE_BLOCKED: Final[str] = "⚠️ UPDATE operation on '{target_table}' blocked for safety reasons."
WARNING_DDL_OPERATION_BLOCKED_SAFETY: Final[str] = "⚠️ DDL operation blocked for safety reasons."
WARNING_OPERATION_ON_TABLE_BLOCKED: Final[str] = "⚠️ {operation} operation on '{target_table}' blocked for safety reasons."
WARNING_UPDATE_WITHOUT_WHERE_AFFECTS_ALL_ROWS: Final[str] = "⚠️ UPDATE without WHERE clause affects ALL rows!"
WARNING_UPDATE_OPERATION_DATA_WILL_BE_MODIFIED: Final[str] = "⚠️ UPDATE operation - data will be modified!"
WARNING_PLEASE_VERIFY: Final[str] = "\n⚠️ Please verify:\n"
WARNING_NO_WHERE_CLAUSE_AFFECT_ALL_NODES: Final[str] = "  • ⚠️ No WHERE clause: Will affect ALL nodes of this label\n"
WARNING_RELATIONSHIPS_WILL_BE_DELETED: Final[str] = "  • ⚠️ Relationships: Will be deleted if they exist (orphaned relationships)\n"
WARNING_ALL_NODES_WILL_BE_AFFECTED: Final[str] = "  • ⚠️ ALL nodes of this label will be affected (no WHERE clause)\n"
WARNING_UNSUPPORTED_DATABASE_TYPE_RELATIONSHIP: Final[str] = "Unsupported database type for relationship explanation: {database_type}"
ERROR_INTENT_DETECTION_PROMPTS_NOT_FOUND: Final[str] = "Intent detection prompts not found"
WARNING_UPDATE_OPERATION_DETECTED_HEADER_ALT: Final[str] = "⚠️ UPDATE Operation Detected\n\n"

# Warning Messages - Query Generation Utils
WARNING_SECTION_HEADER: Final[str] = "\n\n⚠️  Warnings:"
WARNING_ITEM_FORMAT: Final[str] = "\n   {warning}"
RECOMMENDATIONS_SECTION_HEADER: Final[str] = "\n\n💡 Recommendations:"
RECOMMENDATION_ITEM_FORMAT: Final[str] = "\n   {rec}"
RISK_LEVEL_CRITICAL: Final[str] = "\n\n🚨 RISK LEVEL: CRITICAL - Exercise extreme caution!"
RISK_LEVEL_HIGH: Final[str] = "\n\n⚠️  RISK LEVEL: HIGH - Please review carefully"
RISK_LEVEL_MEDIUM: Final[str] = "\n\n⚠️  RISK LEVEL: MEDIUM"
CASCADE_WARNING_FORMAT: Final[str] = "\n   ⚠️ {cascade_message}"
ERROR_LOGGING_NLP_QUERY: Final[str] = "Error logging NLP query: {error}"
ERROR_UPDATING_USAGE_STATS: Final[str] = "Error updating usage stats: {error}"
WARNING_COULD_NOT_PARSE_ERROR_RESPONSE: Final[str] = "Could not parse error response for {provider}: {error}"

# Error Messages - Query Executor
ERROR_QUERY_EXECUTION_FAILED_GENERIC: Final[str] = "Query execution failed: {error}"
ERROR_POSTGRESQL_ERROR_GENERIC: Final[str] = "PostgreSQL error: {error}"
ERROR_POSTGRESQL_INSERT_ERROR: Final[str] = "PostgreSQL INSERT error: {error}"
ERROR_POSTGRESQL_UPDATE_ERROR: Final[str] = "PostgreSQL UPDATE error: {error}"
ERROR_MYSQL_ERROR_GENERIC: Final[str] = "MySQL error: {error}"
ERROR_MYSQL_INSERT_ERROR: Final[str] = "MySQL INSERT error: {error}"
ERROR_MYSQL_UPDATE_ERROR: Final[str] = "MySQL UPDATE error: {error}"
ERROR_SQLITE_ERROR_GENERIC: Final[str] = "SQLite error: {error}"
ERROR_NEO4J_QUERY_EXECUTION_FAILED: Final[str] = "Neo4j query execution failed: {error}"
ERROR_NEO4J_WRITE_OPERATION_FAILED: Final[str] = "Neo4j write operation failed: {error}"
ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED: Final[str] = "Elasticsearch query execution failed: {error}"
ERROR_ELASTICSEARCH_DELETE_PREVIEW_FAILED: Final[str] = "Elasticsearch delete preview failed: {error}"
ERROR_ELASTICSEARCH_UPDATE_PREVIEW_FAILED: Final[str] = "Elasticsearch update preview failed: {error}"
ERROR_ELASTICSEARCH_INSERT_EXECUTION_FAILED: Final[str] = "Elasticsearch insert execution failed: {error}"
ERROR_ANALYZING_SQLITE_UPDATE: Final[str] = "Error analyzing SQLite UPDATE query: {error}"
ERROR_ANALYZING_POSTGRESQL_UPDATE: Final[str] = "Could not analyze PostgreSQL UPDATE: {error}"
ERROR_ANALYZING_MYSQL_UPDATE: Final[str] = "Could not analyze MySQL UPDATE: {error}"
ERROR_ANALYZING_POSTGRESQL_DELETE: Final[str] = "Could not analyze PostgreSQL DELETE: {error}"
ERROR_ANALYZING_MYSQL_DELETE: Final[str] = "Could not analyze MySQL DELETE: {error}"
ERROR_ANALYZING_SQLITE_DELETE: Final[str] = "Could not analyze SQLite DELETE: {error}"
ERROR_ANALYZING_UPDATE_QUERY: Final[str] = "Could not analyze UPDATE query: {error}"

# Warning Messages - Query Executor
WARNING_ERROR_CLOSING_MYSQL_CURSOR: Final[str] = "Error closing MySQL cursor: {error}"
WARNING_ERROR_CLOSING_MYSQL_CONNECTION: Final[str] = "Error closing MySQL connection: {error}"
WARNING_FAILED_CONVERT_NEO4J_TEMPORAL: Final[str] = "Failed to convert Neo4j temporal to native: {error}"
WARNING_FAILED_SERIALIZE_NEO4J_VALUE: Final[str] = "Failed to serialize Neo4j value {value_type}: {error}"
WARNING_ERROR_VALIDATING_NEO4J_NODES: Final[str] = "Error validating Neo4j nodes: {error}"
WARNING_ERROR_VALIDATING_NEO4J_MERGE_NODES: Final[str] = "Error validating Neo4j MERGE nodes: {error}"

# Warning Messages - AI/LLM Clients
WARNING_OPENAI_API_ERROR_RETRY: Final[str] = "OpenAI API error (attempt {attempt}/{max_retries}): {error}. Retrying in {wait_time}s..."
WARNING_GROQ_API_ERROR_RETRY: Final[str] = "Groq API error (attempt {attempt}/{max_retries}): {error}. Retrying in {wait_time}s..."
WARNING_GEMINI_API_ERROR_RETRY: Final[str] = "Gemini API error (attempt {attempt}/{max_retries}): {error}. Retrying in {wait_time}s..."

# Error Messages - AI/LLM Clients
ERROR_FAILED_TO_GENERATE_SQL_QUERY: Final[str] = "Failed to generate SQL query: {error}"
ERROR_SQL_GENERATION_ERROR: Final[str] = "SQL generation error: {error}"
ERROR_QUERY_EXPLANATION_ERROR: Final[str] = "Query explanation error: {error}"
ERROR_QUERY_VALIDATION_ERROR: Final[str] = "Query validation error: {error}"
ERROR_SCHEMA_ANALYSIS_ERROR: Final[str] = "Schema analysis error: {error}"
ERROR_NLP_OPENAI_API_ERROR: Final[str] = "NLP OpenAI API error: {error}"
ERROR_NLP_GROQ_API_ERROR: Final[str] = "NLP Groq API error: {error}"
ERROR_NLP_GEMINI_API_ERROR: Final[str] = "NLP Gemini API error: {error}"

# Additional Error Messages - Query Generation
ERROR_VALIDATING_MODEL_CONFIG: Final[str] = "Error validating model config: {error}"
ERROR_ANALYZING_UPDATE_IMPACT: Final[str] = "Error analyzing UPDATE impact: {error}"
ERROR_ANALYZING_INSERT_IMPACT: Final[str] = "Error analyzing INSERT impact: {error}"
ERROR_EXTRACTING_TABLE_FROM_INSERT: Final[str] = "Error extracting table from INSERT: {error}"
ERROR_EXTRACTING_INSERT_COLUMNS: Final[str] = "Error extracting insert columns: {error}"
ERROR_COUNTING_INSERT_VALUES: Final[str] = "Error counting insert values: {error}"
ERROR_EXTRACTING_TABLE_FROM_DELETE: Final[str] = "Error extracting table from DELETE: {error}"
ERROR_EXTRACTING_TABLE_FROM_UPDATE: Final[str] = "Error extracting table from UPDATE: {error}"
ERROR_EXTRACTING_UPDATED_COLUMNS: Final[str] = "Error extracting updated columns: {error}"
ERROR_ESTIMATING_AFFECTED_ROWS: Final[str] = "Error estimating affected rows: {error}"
ERROR_ESTIMATING_ROWS_WITH_WHERE: Final[str] = "Error estimating rows with WHERE clause: {error}"
ERROR_FINDING_RELATED_TABLES: Final[str] = "Error finding related tables: {error}"
ERROR_FALLBACK_SCHEMA_FETCH_FAILED: Final[str] = "Fallback schema fetch failed for {table_name}: {error}"
ERROR_CRITICAL_GENERATE_AND_EXECUTE: Final[str] = "[{request_id}] 💥 Critical error in generate-and-execute: {error}"
WARNING_ERROR_EXTRACTING_MODEL_CONFIG: Final[str] = "[{request_id}] ⚠️ Error extracting model_config from form: {error}"
ERROR_INSERT_EXECUTION_ERROR: Final[str] = "INSERT execution error: {error}"
ERROR_UPDATE_EXECUTION_ERROR: Final[str] = "UPDATE execution error: {error}"
ERROR_EXECUTE_UPDATE_ERROR: Final[str] = "Execute-update error: {error}"
ERROR_FETCHING_QUERY_HISTORY: Final[str] = "Error fetching query history: {error}"
ERROR_FETCHING_USAGE_STATS: Final[str] = "Error fetching usage stats: {error}"
ERROR_MODEL_CONFIG_VALIDATION_ERROR: Final[str] = "Model config validation error: {error}"
ERROR_FETCHING_TEMPLATES: Final[str] = "Error fetching templates: {error}"
ERROR_QUERY_EXECUTION_ERROR_GENERIC: Final[str] = "Query execution error: {error}"

# Error Messages - Connection Drivers
WARNING_CERTIFICATE_FILE_NOT_FOUND: Final[str] = "Certificate file not found: {cert_path}, using system CA store"
WARNING_FAILED_CREATE_CLIENT_COMPATIBILITY: Final[str] = "Failed to create client with compatibility mode: {error}"
WARNING_FAILED_GET_CLUSTER_INFO: Final[str] = "Failed to get cluster info: {error_type}: {error}"
ERROR_PING_ALSO_FAILED: Final[str] = "Ping also failed: {error_type}: {error}"
ERROR_FETCHING_INDICES_ELASTICSEARCH: Final[str] = "Error fetching indices from Elasticsearch: {error}"
WARNING_ES_COMPATIBILITY_ISSUE_COUNT: Final[str] = "ES compatibility issue, fallback to requests: {error}"
WARNING_ES_COMPATIBILITY_ISSUE_SEARCH: Final[str] = "ES compatibility issue, fallback to requests: {error}"
ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX: Final[str] = "Error fetching data from Elasticsearch index '{table_name}': {error}"
ERROR_FETCHING_MAPPING_ELASTICSEARCH_INDEX: Final[str] = "Error fetching mapping from Elasticsearch index '{table_name}': {error}"
WARNING_ES_CLIENT_COMPATIBILITY_ISSUE: Final[str] = "Elasticsearch client compatibility issue, falling back to requests: {error}"
ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED_GENERIC: Final[str] = "Elasticsearch query execution failed: {error}"
ERROR_EXTRACTING_AGGREGATION_RESULTS: Final[str] = "Error extracting aggregation results: {error}"
ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX_NAME: Final[str] = "Error fetching data from Elasticsearch index '{index_name}': {error}"
ERROR_INDIVIDUAL_DOCUMENT_UPDATE_FAILED: Final[str] = "Individual document update also failed: {error}"
WARNING_ES_CLIENT_UPDATE_BY_QUERY_FAILED: Final[str] = "Elasticsearch client update_by_query failed (will use requests fallback): {error}"
ERROR_FAILED_TO_UPDATE_DOCUMENT: Final[str] = "Failed to update document {doc_id}: {error}"
ERROR_REQUESTS_FALLBACK_FAILED: Final[str] = "Requests fallback also failed: {error}"
ERROR_ELASTICSEARCH_API_ERROR_INSERT: Final[str] = "Elasticsearch API error during insert: {error}"
WARNING_FAILED_CONVERT_NEO4J_TEMPORAL_NATIVE: Final[str] = "Failed to convert Neo4j temporal to native: {error}"
WARNING_ERROR_CLOSING_NEO4J_DRIVER: Final[str] = "Error closing Neo4j driver: {error}"
ERROR_NEO4J_CONNECTION_FAILED: Final[str] = "Neo4j connection failed: {error}"
WARNING_FAILED_GET_PATTERN_RELATIONSHIP: Final[str] = "Failed to get pattern for relationship {rel_type}: {error}"
ERROR_FETCHING_RELATIONSHIPS_NEO4J: Final[str] = "Error fetching relationships from Neo4j: {error}"
ERROR_FETCHING_LABELS_NEO4J: Final[str] = "Error fetching labels from Neo4j: {error}"
ERROR_FETCHING_DATA_NEO4J_LABEL: Final[str] = "Error fetching data from Neo4j label '{table_name}': {error}"
ERROR_FETCHING_SCHEMA_NEO4J_LABEL: Final[str] = "Error fetching schema from Neo4j label '{table_name}': {error}"
ERROR_FETCHING_TABLES_SQLITE: Final[str] = "Error fetching tables from SQLite: {error}"
ERROR_FETCHING_DATA_SQLITE_TABLE: Final[str] = "Error fetching data from SQLite table '{table_name}': {error}"
ERROR_FETCHING_SCHEMA_SQLITE_TABLE: Final[str] = "Error fetching schema from SQLite table '{table_name}': {error}"
WARNING_COUNT_FAILED_USING_ESTIMATE: Final[str] = "COUNT(*) failed for '{table_name}', using estimate: {error}"
WARNING_ERROR_VALIDATING_QUERY: Final[str] = "Error validating query: {error}"

# Error Messages - Main Application
# Note: ERROR_DATABASE_CONNECTION_ERROR is already defined above (line 414)
# ERROR_DATABASE_CONNECTION_ERROR_LOG: Final[str] = "Database connection error: {message}"
ERROR_VALIDATION_ERROR: Final[str] = "Validation error: {error}"
ERROR_UNEXPECTED_ERROR_GENERIC: Final[str] = "Unexpected error: {error}"

# Warning Messages - Database Operations
WARNING_DROPPING_ALL_TABLES: Final[str] = "Dropping all database tables..."
WARNING_ALL_TABLES_DROPPED: Final[str] = "All tables dropped"

# Error Messages - Prompt Templates
ERROR_FAILED_TO_PARSE_TEMPLATE_FILE: Final[str] = "Failed to parse template file: {error}"
ERROR_FAILED_TO_LOAD_TEMPLATES: Final[str] = "Failed to load templates: {error}"
ERROR_FAILED_TO_GET_TEMPLATE: Final[str] = "Failed to get template {category}.{template_name}: {error}"
ERROR_FAILED_TO_FORMAT_TEMPLATE: Final[str] = "Failed to format template {category}.{template_name}: {error}"
ERROR_FAILED_TO_GET_FEW_SHOT_EXAMPLES: Final[str] = "Failed to get few-shot examples for {category}: {error}"
ERROR_TEMPLATE_FILE_NOT_FOUND: Final[str] = "Template file not found: {config_file}"
ERROR_MISSING_TEMPLATE_VARIABLE: Final[str] = "Missing variable {variable} for template {category}.{template_name}"
ERROR_PROVIDER_NOT_FOUND_IN_CONFIG: Final[str] = "Provider '{provider}' not found in configuration"
ERROR_UNKNOWN_STEP_TYPE: Final[str] = "Unknown step type: {step_type}"
ERROR_FORBIDDEN_OPERATION: Final[str] = "Forbidden operation: {operation}"
ERROR_QUERY_MUST_START_WITH_SELECT_OR_WITH: Final[str] = "Query must start with SELECT or WITH"
ERROR_UNBALANCED_PARENTHESES: Final[str] = "Unbalanced parentheses"
ERROR_UNBALANCED_SINGLE_QUOTES: Final[str] = "Unbalanced single quotes"
ERROR_UNBALANCED_DOUBLE_QUOTES: Final[str] = "Unbalanced double quotes"

# Error Messages - Prompt Chain
ERROR_CHAIN_EXECUTION_FAILED: Final[str] = "Chain execution failed: {error}"

# Warning Messages - LLM Clients
WARNING_NEO4J_TEMPLATE_EMPTY_FALLBACK: Final[str] = "Neo4j user prompt template returned empty, using fallback"
WARNING_FAILED_TO_GET_SYNTAX_RULES: Final[str] = "Failed to get syntax rules for {database_type}: {error}"

# Warning Messages - Response Builder
WARNING_FAILED_FETCH_SCHEMA_ELASTICSEARCH_INDEX: Final[str] = "Failed to fetch schema for Elasticsearch index {index_name}: {error}"
WARNING_FALLING_BACK_FETCH_ALL_INDICES: Final[str] = "Falling back to fetching all indices"
WARNING_FAILED_FETCH_SCHEMA_TABLE: Final[str] = "Failed to fetch schema for table {table_name}: {error}"
WARNING_BATCH_SCHEMA_FETCH_FAILED: Final[str] = "Batch schema fetch failed for {db_type}, falling back to parallel: {error}"
WARNING_FAILED_FETCH_SCHEMA_NEO4J_LABEL: Final[str] = "Failed to fetch schema for Neo4j label {label_name}: {error}"
WARNING_FAILED_FETCH_RELATIONSHIPS_NEO4J: Final[str] = "Failed to fetch relationships from Neo4j: {error}, using empty dict"

# Warning Messages - Schema Analyzer
WARNING_FAILED_GET_STATISTICS_TABLE: Final[str] = "Failed to get statistics for table {table_name}: {error}"

# Error Messages - Intent Detector
ERROR_LLM_INTENT_DETECTION_FAILED: Final[str] = "LLM intent detection failed: {error}"

# Warning Messages - SQLite Driver
WARNING_FAILED_DETECT_AUTOINCREMENT: Final[str] = "Failed to detect AUTOINCREMENT columns: {error}"

# Error Messages - Query Executor (Additional)
ERROR_FAILED_TO_PARSE_ELASTICSEARCH_DSL: Final[str] = "Failed to parse Elasticsearch DSL query: {error}"

# Warning Messages - Query Generation Routes
WARNING_FAILED_TO_PARSE_MODEL_CONFIG_JSON: Final[str] = "[{request_id}] ⚠️ Failed to parse model_config JSON: {error}"
WARNING_FAILED_TO_CLEANUP_TEMP_FILE: Final[str] = "Failed to clean up temporary file {file_path}: {error}"

# Error Messages - SQLite Query Service
ERROR_FAILED_TO_FETCH_SQLITE_SCHEMA: Final[str] = "Failed to fetch SQLite schema: {error}"

# Warning Messages - Query Executor (Additional)
WARNING_CREATE_INDEX_DETECTED: Final[str] = "CREATE INDEX operation detected - cannot execute through query executor"
ERROR_CREATE_INDEX_CANNOT_EXECUTE: Final[str] = "CREATE INDEX operations cannot be executed through the query executor. Please use the Elasticsearch index management API directly with PUT request."
SUGGESTION_USE_PUT_ENDPOINT: Final[str] = "Use PUT /index_name endpoint with the mapping and settings JSON"
ERROR_ELASTICSEARCH_INSERT_PREVIEW_FAILED: Final[str] = "Elasticsearch insert preview failed: {error}"
ERROR_ELASTICSEARCH_UPDATE_EXECUTION_FAILED_MESSAGE: Final[str] = "Elasticsearch update execution failed: {error}"
WARNING_CLICK_EXECUTE_QUERY_INSERT: Final[str] = 'Click "Execute Query" to insert this document'
WARNING_PORT_CONNECTIVITY_TIMEOUT: Final[str] = "Port connectivity check timed out for {host}:{port}"

# Warning Messages - Query Executor
WARNING_CREATE_INDEX_DETECTED: Final[str] = "CREATE INDEX operation detected - cannot execute through query executor"
ERROR_CREATE_INDEX_CANNOT_EXECUTE: Final[str] = "CREATE INDEX operations cannot be executed through the query executor. Please use the Elasticsearch index management API directly with PUT request."
SUGGESTION_USE_PUT_ENDPOINT: Final[str] = "Use PUT /index_name endpoint with the mapping and settings JSON"

# Warning Messages - Elasticsearch (Additional)
WARNING_ERROR_CLOSING_ELASTICSEARCH_CLIENT: Final[str] = "Error closing Elasticsearch client: {error}"
WARNING_NO_AGGREGATIONS_FOUND: Final[str] = "No aggregations found in response"
WARNING_UNKNOWN_AGGREGATION_FORMAT: Final[str] = "Unknown aggregation format: {agg_data}"
WARNING_BONSAI_FREE_TIER_LIMITATION_DETECTED: Final[str] = "Bonsai free tier limitation detected - using individual document updates"
WARNING_BONSAI_FREE_TIER_DETECTED_FALLBACK: Final[str] = "Bonsai free tier detected in fallback - using individual document updates"
WARNING_BONSAI_FREE_TIER_LIMITATION_REQUESTS: Final[str] = "Bonsai free tier limitation detected in requests response"
WARNING_BONSAI_FREE_TIER_LIMITATION_RESPONSE_TEXT: Final[str] = "Bonsai free tier limitation detected in response text"
ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI: Final[str] = "Elasticsearch update failed: Bonsai free tier doesn't support _update_by_query. Individual update also failed: {error}"

# API Key Validation Messages
REASON_VALID_API_KEY_MISSING_CONTENTS_FIELD: Final[str] = "Valid API key and model exists (missing contents field error)"
REASON_VALID_API_KEY_400_ENDPOINT_EXISTS: Final[str] = "Valid API key (400 error indicates endpoint exists, key accepted)"
REASON_VALID_API_KEY_MISSING_MODEL_FIELD: Final[str] = "Valid API key and model exists (missing model field error)"
REASON_VALID_API_KEY_ENDPOINT_EXISTS: Final[str] = "Valid API key (400 error indicates endpoint exists)"
REASON_UNAUTHORIZED_INVALID_API_KEY: Final[str] = "Unauthorized - Invalid API key"
SUCCESS_API_KEY_MODEL_VALIDATED: Final[str] = "API key and model validated successfully"
SUCCESS_API_KEY_VALIDATED_SUCCESS: Final[str] = "API key validated successfully"

# Warning Messages - SQLite Query Service (Additional)
WARNING_DDL_OPERATION_DETECTED: Final[str] = "DDL operation detected"
WARNING_ANALYSIS_FAILED_PROCEED_CAUTION: Final[str] = "Analysis failed, proceed with caution"
WARNING_CRITICAL_WARNINGS_HEADER: Final[str] = "\nCritical Warnings:"
WARNING_LEVEL_LABEL: Final[str] = "Warning level:"
LABEL_ESTIMATED_ROWS_AFFECTED: Final[str] = "Estimated rows affected:"
LABEL_HAS_WHERE_CLAUSE: Final[str] = "Has WHERE clause:"

# Warning Messages - Elasticsearch Schema Cache
WARNING_ELASTICSEARCH_CACHED_SCHEMA_MISSING_INDEX: Final[str] = "⚠️ [ELASTICSEARCH] Cached schema doesn't contain requested index '{requested_index}'. Cached indices: {cached_indices}. Treating as cache miss."
WARNING_ELASTICSEARCH_INVALID_SCHEMA_STRUCTURE: Final[str] = "⚠️ [ELASTICSEARCH] Invalid schema structure for index '{requested_index}'. {additional_info}Treating as cache miss."
WARNING_ELASTICSEARCH_SCHEMA_MISSING_INDEX: Final[str] = "⚠️ [ELASTICSEARCH] Schema doesn't contain requested index '{requested_index}' before caching. Schema indices: {schema_indices}. This may indicate a schema fetch issue."
WARNING_ELASTICSEARCH_FAILED_FETCH_FIRST_INDEX: Final[str] = "❌ [ELASTICSEARCH] Failed to fetch first index: {error}"
WARNING_ELASTICSEARCH_FAILED_FETCH_INDEX_NO_FALLBACK: Final[str] = "⚠️ [ELASTICSEARCH] Failed to fetch index {index_name}, returning empty schema (no fallback to all indices)"

# Error Messages - Relationship Analysis
ERROR_NO_RELATIONSHIP_PATH_FOUND: Final[str] = "❌ No relationship path found between {table1} and {table2}."
ERROR_NO_DIRECT_RELATIONSHIP_FOUND: Final[str] = "❌ No direct relationship found between {table1} and {table2}."

# Warning Messages - Query Impact Analysis
WARNING_DELETING_FROM_MAY_AFFECT_CHILD_TABLES: Final[str] = "⚠️ Deleting from '{table_name}' may affect {child_count} child table(s): {child_tables}"

# Warning Messages - Model Configuration
WARNING_INVALID_MODEL_CONFIG_STRUCTURE: Final[str] = "{log_prefix} ⚠️ Invalid model config structure: {error}"
WARNING_INVALID_MODEL_CONFIG_VALUES: Final[str] = "{log_prefix} ⚠️ Invalid model config values: {error}"
WARNING_UNSUPPORTED_MODEL_CONFIG_TYPE: Final[str] = "{log_prefix} ⚠️ Unsupported model config type: {config_type}"

# Warning Messages - Neo4j Operations
WARNING_NEO4J_WRITE_OPERATION_DETECTED: Final[str] = "[{request_id}] ⚠️ Neo4j write operation detected - showing warning with confirmation required"

# Success Messages - Query Execution
SUCCESS_INSERT_QUERY_EXECUTED_SQLITE: Final[str] = "INSERT query executed successfully. {row_count} row(s) inserted. ⚠️ Note: Changes were made to a temporary copy. To persist changes, use return_file=True to download the modified database."
SUCCESS_INSERT_QUERY_EXECUTED: Final[str] = "INSERT query executed successfully. {rows_inserted} row(s) inserted."
SUCCESS_QUERY_GENERATED_AND_EXECUTED: Final[str] = "🎉 Query generated and executed successfully! Retrieved {rows} rows from {columns} columns in {time}ms."
SUCCESS_QUERY_SHOWING_LIMITED_ROWS: Final[str] = " (Showing {showing} of {total} total rows)"

# Warning Messages - Impact Analysis
WARNING_IMPACT_ANALYSIS_PREFIX: Final[str] = "⚠️ {warning}"

