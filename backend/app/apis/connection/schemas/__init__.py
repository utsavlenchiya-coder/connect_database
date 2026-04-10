"""
Database-related Pydantic Models

This package provides all Pydantic models for database connection requests,
responses, and related data structures.

All models are re-exported here for backward compatibility with existing imports.
You can import from this package or from specific submodules.

Example:
    # Both of these work:
    from app.apis.connection.schemas import DatabaseConnectionRequest
    from app.apis.connection.schemas.connection import DatabaseConnectionRequest
"""

# Common enums and response models
from app.apis.connection.schemas.common import (
    DatabaseType,
    ConnectionStatus,
    ApiResponse,
    HealthCheckResponse,
)
# Connection request and response models
from app.apis.connection.schemas.connection import (
    DatabaseConnectionRequest,
    DatabaseConnectionInfo,
    DatabaseConnectionResponse,
    ConnectionTestRequest,
    SQLiteConnectionRequest,
)
# Pagination models
from app.apis.connection.schemas.pagination import (
    PaginationParams,
    TableDataRequest,
    PaginatedTableData,
)
# Validation error models
from app.apis.connection.schemas.validation import (
    ValidationError,
    ValidationErrorDetail,
)

# Re-export everything for backward compatibility
__all__ = [
    # Common
    'DatabaseType',
    'ConnectionStatus',
    'ApiResponse',
    'HealthCheckResponse',
    # Connection
    'DatabaseConnectionRequest',
    'DatabaseConnectionInfo',
    'DatabaseConnectionResponse',
    'ConnectionTestRequest',
    'SQLiteConnectionRequest',
    # Validation
    'ValidationError',
    'ValidationErrorDetail',
    # Pagination
    'PaginationParams',
    'TableDataRequest',
    'PaginatedTableData',
]
