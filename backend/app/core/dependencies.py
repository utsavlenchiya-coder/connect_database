"""
Dependency Injection Functions

This module provides dependency functions for FastAPI's dependency injection system.
All services should be injected through these functions rather than instantiated directly.

This enables:
- Easy testing (can mock dependencies)
- Flexible service swapping
- Better lifecycle management
- Loose coupling between components
"""

from typing import Annotated
from fastapi import Depends
import logging

from app.apis.connection.services.connection_manager import ConnectionManager
from app.apis.connection.drivers.sqlite import SQLiteService
from app.core.cache.redis_cache import RedisSchemaCache

# Lazy import to avoid circular dependencies
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService

logger = logging.getLogger(__name__)


# ============================================================================
# Cache Dependencies
# ============================================================================

def get_redis_cache() -> RedisSchemaCache:
    """
    Get Redis cache instance.
    
    Returns:
        RedisSchemaCache: Redis cache instance for schema caching
    """
    return RedisSchemaCache()


# ============================================================================
# Connection Management Dependencies
# ============================================================================

def get_connection_manager() -> ConnectionManager:
    """
    Get ConnectionManager instance.
    
    This function creates a new ConnectionManager instance for each request.
    For better performance, you could implement singleton pattern here if needed.
    
    Returns:
        ConnectionManager: Connection manager instance
    """
    return ConnectionManager()


def get_sqlite_service() -> SQLiteService:
    """
    Get SQLiteService instance.
    
    Returns:
        SQLiteService: SQLite service instance for SQLite operations
    """
    return SQLiteService()


def get_sqlite_executor_service():
    """
    Get SQLiteQueryService instance.
    
    Returns:
        SQLiteQueryService: SQLite query service for query execution
    """
    from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
    return SQLiteQueryService()


# Type aliases for dependency injection
ConnectionManagerDep = Annotated[ConnectionManager, Depends(get_connection_manager)]
RedisCacheDep = Annotated[RedisSchemaCache, Depends(get_redis_cache)]
SQLiteServiceDep = Annotated[SQLiteService, Depends(get_sqlite_service)]
SQLiteExecutorServiceDep = Annotated["SQLiteQueryService", Depends(get_sqlite_executor_service)]


