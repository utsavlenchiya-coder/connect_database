"""
Async Helper Utilities

Provides async utilities for table fetching, task management, and request deduplication.
"""

import asyncio
from typing import Dict

from app.core.constants import (
    ERROR_DATABASE_FETCHING_TABLES,
    ERROR_FAILED_TO_RETRIEVE_TABLES,
    ERROR_UNKNOWN_ERROR_TYPE,
    ERROR_UNKNOWN_DATABASE_ERROR,
    ERROR_FETCHING_TABLES,
)
from app.core.exceptions import DatabaseConnectionException


def create_fetch_tables_task(request, connection_manager, logger_instance, response_class):
    """Create an asyncio task to fetch tables from a database.
    
    Creates an asynchronous task that fetches table information from the
    specified database connection. Handles timeouts, connection errors,
    and other exceptions with appropriate error responses.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request
            containing connection parameters (host, port, credentials, etc.).
        connection_manager (Any): Connection manager instance with a
            get_tables method for fetching table information.
        logger_instance (Any): Logger instance for logging operations and errors.
        response_class (Any): Response class constructor to use for creating
            success and error responses.
    
    Returns:
        asyncio.Task: Asynchronous task that will return a response_class instance
            with either success data (tables list) or error information.
    """
    async def _fetch_tables():
        """Inner function to fetch tables."""
        try:
            logger_instance.info(f"Fetching tables from {request.database_type}")
            # Use max to ensure at least 30 seconds timeout
            timeout_seconds = max(request.timeout or 30, 30)
            # ConnectionManager.get_tables is now async, call it directly
            tables = await asyncio.wait_for(
                connection_manager.get_tables(request, False),
                timeout=timeout_seconds
            )
            return response_class(
                success=True,
                message=f"Retrieved {len(tables)} tables successfully",
                data={
                    "tables": tables,
                    "count": len(tables),
                    "database_type": request.database_type
                }
            )
        except asyncio.TimeoutError:
            # Specific timeout handling
            error_msg = (
                f"Request timed out after {timeout_seconds}s "
                f"while fetching tables"
            )
            logger_instance.error(error_msg)
            return response_class(
                success=False,
                message="Database connection timeout",
                data=None,
                error_code="TABLES_FETCH_TIMEOUT",
                details={
                    "error": error_msg,
                    "timeout_seconds": timeout_seconds,
                    "database_type": str(request.database_type),
                    "host": request.host,
                    "port": request.port,
                    "suggestion": (
                        "Try increasing timeout or check "
                        "database availability"
                    )
                }
            )
        except DatabaseConnectionException as e:
            # Handle database-specific exceptions
            logger_instance.error(
                ERROR_DATABASE_FETCHING_TABLES.format(error=e.message)
            )
            return response_class(
                success=False,
                message=e.message or ERROR_FAILED_TO_RETRIEVE_TABLES,
                data=None,
                error_code=e.error_code or "TABLES_FETCH_ERROR",
                details={
                    "error": e.message or ERROR_UNKNOWN_DATABASE_ERROR,
                    "error_code": e.error_code,
                    "database_type": str(request.database_type),
                    "host": request.host,
                    "port": request.port,
                    **e.details
                }
            )
        except Exception as e:
            # Enhanced generic exception handling
            error_msg = (
                str(e) or
                ERROR_UNKNOWN_ERROR_TYPE.format(error_type=type(e).__name__)
            )
            logger_instance.error(
                ERROR_FETCHING_TABLES.format(error=error_msg),
                exc_info=True
            )
            return response_class(
                success=False,
                message=ERROR_FAILED_TO_RETRIEVE_TABLES,
                data=None,
                error_code="TABLES_FETCH_ERROR",
                details={
                    "error": error_msg,
                    "error_type": type(e).__name__,
                    "database_type": str(request.database_type),
                    "host": request.host,
                    "port": request.port,
                    "suggestion": (
                        "Check database credentials, network "
                        "connectivity, and firewall rules"
                    )
                }
            )
    
    return asyncio.create_task(_fetch_tables())


async def get_existing_task(request_key: str, inflight_table_requests: Dict, inflight_lock, logger_instance):
    """Get existing in-flight task if available.
    
    Checks if there's already an in-flight task for the given request key,
    implementing request deduplication to avoid duplicate database queries.
    Uses an async lock for thread-safe access to the inflight requests dictionary.
    
    Args:
        request_key (str): Unique key for request deduplication, typically
            a combination of connection parameters.
        inflight_table_requests (Dict[str, asyncio.Task]): Dictionary tracking
            in-flight requests, mapping request keys to their asyncio tasks.
        inflight_lock (asyncio.Lock): Async lock for thread-safe access to
            the inflight_table_requests dictionary.
        logger_instance (logging.Logger): Logger instance for logging
            deduplication events.
    
    Returns:
        Optional[asyncio.Task]: Existing in-flight task if one exists and
            is not yet completed, None otherwise. Completed tasks are removed
            from the tracking dictionary.
    """
    async with inflight_lock:
        if request_key not in inflight_table_requests:
            return None
        
        task_ref = inflight_table_requests[request_key]
        if not task_ref.done():
            logger_instance.info("Request for tables already in flight, reusing existing request")
            return task_ref
        
        # Task is done, remove it
        inflight_table_requests.pop(request_key, None)
        return None


