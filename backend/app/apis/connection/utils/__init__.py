"""
Database Utilities Package

This package provides modular utilities for database operations, replacing
the monolithic `utils.py` file. All functions are exported here for backward
compatibility with existing imports.

Architecture:
- Each module focuses on a single responsibility (SRP)
- Functions are organized by domain (connection strings, validation, errors, etc.)
- Backward-compatible exports maintain existing API contracts
"""

# Connection String Utilities
from app.apis.connection.utils.connection_strings import (
    build_connection_string,
)

# Formatting Utilities
from app.apis.connection.utils.formatting import (
    format_query_results,
)

# Detection Utilities
from app.apis.connection.utils.detection import (
    detect_database_from_host,
    validate_connection_params,
    get_default_port,
)

# Validation Utilities
from app.apis.connection.utils.validation import (
    validate_sql_query,
    detect_query_type,
    sanitize_table_name,
    extract_tables_from_sql,
    estimate_query_cost,
)

# Error Parsing Utilities
from app.apis.connection.utils.errors import (
    parse_database_error,
)

# File Handling Utilities
from app.apis.connection.utils.file_handling import (
    validate_sqlite_file,
    create_temp_sqlite_file,
    cleanup_temp_file,
    validate_file_provided,
    validate_sql_query_provided,
    validate_insert_query_type,
    validate_file_extension,
    validate_insert_request,
    generate_modified_filename,
    validate_sqlite_generation_request,
)

# Security Utilities
from app.apis.connection.utils.security import (
    mask_sensitive_data,
)

# Async Helper Utilities
from app.apis.connection.utils.async_helpers import (
    create_fetch_tables_task,
    get_existing_task,
)

# Configuration Service (replaces default_params.py and get_database_defaults)
from app.apis.connection.utils.configuration import (
    DatabaseConfigurationService,
    DatabaseConfigProfile,
    DatabaseCapabilities,
    DatabaseConnectionParams,
    get_database_config_service,
    # Backward compatibility functions (moved from __init__.py for better organization)
    get_default_connection_params,
    get_default_connection_params_for_frontend,
)
# Internal functions (exported for backward compatibility with tests)
# Note: These are internal implementation details and may change
from app.apis.connection.utils.connection_strings import (
    _encode_credentials,
    _build_postgresql_string,
    _build_mysql_string,
    _build_neo4j_string,
    _build_elasticsearch_string,
)
from app.apis.connection.utils.validation import (
    _check_dangerous_patterns,
    _validate_delete_query,
    _validate_update_query,
    _validate_select_query,
)
from app.apis.connection.utils.errors import (
    _parse_postgresql_error,
    _parse_mysql_error,
    _parse_sqlite_error,
    _parse_neo4j_error,
    _parse_elasticsearch_error,
)

# Public API exports (maintains backward compatibility with old utils.py)
__all__ = [
    # Connection strings
    'build_connection_string',
    
    # Formatting
    'format_query_results',
    
    # Detection
    'detect_database_from_host',
    'validate_connection_params',
    'get_default_port',
    
    # Validation
    'validate_sql_query',
    'detect_query_type',
    'sanitize_table_name',
    'extract_tables_from_sql',
    'estimate_query_cost',
    
    # Error parsing
    'parse_database_error',
    
    # File handling
    'validate_sqlite_file',
    'create_temp_sqlite_file',
    'cleanup_temp_file',
    'validate_file_provided',
    'validate_sql_query_provided',
    'validate_insert_query_type',
    'validate_file_extension',
    'validate_insert_request',
    'generate_modified_filename',
    'validate_sqlite_generation_request',
    
    # Security
    'mask_sensitive_data',
    
    # Async helpers
    'create_fetch_tables_task',
    'get_existing_task',
    
    # Configuration (new)
    'DatabaseConfigurationService',
    'DatabaseConfigProfile',
    'DatabaseCapabilities',
    'DatabaseConnectionParams',
    'get_database_config_service',
    
    # Backward compatibility
    'get_database_defaults',
    'get_supported_database_types',
    'get_default_connection_params',
    'get_default_connection_params_for_frontend',
    
    # Internal functions (for tests only - may be removed in future)
    '_encode_credentials',
    '_build_postgresql_string',
    '_build_mysql_string',
    '_build_neo4j_string',
    '_build_elasticsearch_string',
    '_check_dangerous_patterns',
    '_validate_delete_query',
    '_validate_update_query',
    '_validate_select_query',
    '_parse_postgresql_error',
    '_parse_mysql_error',
    '_parse_sqlite_error',
    '_parse_neo4j_error',
    '_parse_elasticsearch_error',
]

