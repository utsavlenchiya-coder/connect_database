"""
Schema Endpoints

This module handles endpoints for retrieving and caching database schema information.
Router: /api/v1/connection
"""

import asyncio
import logging
import os
from typing import Optional

from app.apis.connection.dependencies import get_async_sqlite_operations
from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.endpoints.shared import (
    parse_connection_request,
    handle_sqlite_file_upload,
)
from app.apis.connection.schemas import DatabaseType, DatabaseConnectionRequest
from app.apis.connection.services.connection_manager import ConnectionManager
from app.apis.connection.services.sqlite.async_wrapper import AsyncSQLiteOperations
from app.apis.query_generation.services.analysis.cache import schema_cache
from app.apis.query_generation.services.execution.response import response_builder
from app.core.constants import (
    ERROR_FETCHING_SCHEMA,
    ERROR_FAILED_TO_FETCH_TABLE_SCHEMA,
    ERROR_SCHEMA_FETCH_RETURNED_NONE,
    LOG_SCHEMA_PREFETCHED_TEMPLATE,
    ERROR_PREFETCH_FAILED_TEMPLATE,
    ERROR_DURING_SCHEMA_FETCH,
    WARNING_FAILED_TO_CLEANUP_TEMP_FILE,
)
from app.core.dependencies import (
    get_connection_manager,
    get_sqlite_service
)
from app.core.logger import get_logger
from app.core.deps import get_current_connection
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi import Request
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
logger = get_logger(__name__)

router = APIRouter()


@router.post("/schema", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent schema enumeration
async def get_schema(
    request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        table_name: str = Form("", description="Name of the table to analyze"),
        file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
        async_operations: AsyncSQLiteOperations = Depends(get_async_sqlite_operations),
        connection_manager: ConnectionManager = Depends(get_connection_manager),
        sqlite_service: SQLiteService = Depends(get_sqlite_service)
):
    """
    Get schema information for a specific table (Unified Endpoint).
    
    **Authentication required (Bearer Token).**
    
    Args:
        conn_request (DatabaseConnectionRequest): Decrypted connection info from token.
        table_name (str): Name of the table to analyze. Use "all" to get all schemas (SQLite only).
        file (Optional[UploadFile]): Optional file upload (required for SQLite).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Response containing:
            - table_name (str): Name of the requested table.
            - schema (dict): Schema details (columns, types, keys).
            - database_type (str): Type of database.
    """
    temp_file_path = None

    try:
        # 1. Credentials extracted via Dependency

        # 2. Handle SQLite File Upload
        if conn_request.database_type == DatabaseType.SQLITE:
            if file:
                temp_file_path = await handle_sqlite_file_upload(file)
                conn_request.host = temp_file_path
            elif not conn_request.host:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="SQLite connection requires a file upload or a valid file path"
                )

        # 3. Fetch Schema
        if conn_request.database_type == DatabaseType.SQLITE:
            # Special handling for SQLite "all" tables or specific table
            if not table_name or table_name == "all":
                # For SQLite, we might want to return all schemas if table_name is empty/all
                # The previous implementation supported "all".
                all_schemas = await async_operations.get_all_table_schemas(conn_request)
                return APIResponse(
                    success=True,
                    message=f"Schema retrieved for {len(all_schemas)} tables",
                    data={
                        "all_schemas": all_schemas,
                        "database_type": "sqlite",
                        "filename": file.filename if file else "unknown",
                        "file_size": file.size if file else 0,
                        "table_count": len(all_schemas)
                    },
                    request_id=get_request_id(request)
                )
            else:
                schema = sqlite_service.get_table_schema(conn_request, table_name)
                return APIResponse(
                    success=True,
                    message=f"Schema retrieved for table '{table_name}'",
                    data={
                        "table_name": table_name,
                        "schema": schema,
                        "database_type": "sqlite",
                        "filename": file.filename if file else "unknown",
                        "file_size": file.size if file else 0
                    },
                    request_id=get_request_id(request)
                )
        else:
            # Standard database handling
            if not table_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="table_name is required for non-SQLite databases"
                )

            # Handle "all" for standard databases - fetch complete schema
            if table_name == "all":
                logger.info(f"Fetching all schemas for {conn_request.database_type}")
                timeout_seconds = max(conn_request.timeout or 60, 30)
                try:
                    all_schema = await asyncio.wait_for(
                        response_builder.fetch_database_schema(conn_request, use_cache=True, wait_for_prefetch=False),
                        timeout=timeout_seconds
                    )
                    # Extract tables/nodes based on database type
                    if conn_request.database_type == "neo4j":
                        tables_data = all_schema.get('nodes', {})
                        count_type = "nodes"
                    else:
                        tables_data = all_schema.get('tables', {})
                        count_type = "tables"

                    return APIResponse(
                        success=True,
                        message=f"Schema retrieved for {len(tables_data)} {count_type}",
                        data={
                            "all_schemas": tables_data,
                            "database_type": conn_request.database_type,
                            "table_count": len(tables_data) if count_type == "tables" else 0,
                            "node_count": len(tables_data) if count_type == "nodes" else 0
                        },
                        request_id=get_request_id(request)
                    )
                except asyncio.TimeoutError:
                    logger.error(f"Timeout fetching all schemas after {timeout_seconds}s")
                    return APIResponse(
                        success=False,
                        message=f"Request timed out after {timeout_seconds} seconds",
                        data=None,
                        error_code="SCHEMA_FETCH_TIMEOUT",
                        request_id=get_request_id(request)
                    )

            # Single table schema fetch
            logger.info(f"Fetching schema for table: {table_name}")
            timeout_seconds = max(conn_request.timeout or 30, 30)
            schema = await asyncio.wait_for(
                connection_manager.get_table_schema(
                    conn_request,
                    table_name
                ),
                timeout=timeout_seconds
            )

            return APIResponse(
                success=True,
                message=f"Schema retrieved for table '{table_name}'",
                data={
                    "table_name": table_name,
                    "schema": schema,
                    "database_type": conn_request.database_type
                },
                request_id=get_request_id(request)
            )

    except asyncio.TimeoutError:
        timeout_seconds = conn_request.timeout if 'conn_request' in locals() else 30
        logger.error(f"Timeout fetching schema for table '{table_name}' after {timeout_seconds}s")
        return APIResponse(
            success=False,
            message=f"Request timed out after {timeout_seconds} seconds",
            data=None,
            error_code="SCHEMA_FETCH_TIMEOUT",
            request_id=get_request_id(request)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(ERROR_FETCHING_SCHEMA.format(error=str(e)))
        return APIResponse(
            success=False,
            message=ERROR_FAILED_TO_FETCH_TABLE_SCHEMA.format(table_name=table_name, error=str(e)),
            data=None,
            error_code="SCHEMA_FETCH_ERROR",
            request_id=get_request_id(request)
        )
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))


@router.post("/prefetch-schema", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent resource exhaustion
async def prefetch_schema(
    request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db)
):
    """
    Pre-fetch and cache database schema in the background (Unified Endpoint).
    
    **Authentication required (Bearer Token).**
    
    Args:
        conn_request (DatabaseConnectionRequest): Decrypted connection info from token.
        file (Optional[UploadFile]): Optional file upload (required for SQLite).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Response containing:
            - tables_count (int): Number of tables found.
            - schema_cached (bool): Whether schema was successfully cached.
            - database_type (str): Type of database.
    """
    temp_file_path = None

    try:
        # 1. Credentials extracted via Dependency

        # 2. Handle SQLite File Upload
        if conn_request.database_type == DatabaseType.SQLITE:
            if file:
                temp_file_path = await handle_sqlite_file_upload(file)
                conn_request.host = temp_file_path
            elif not conn_request.host:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="SQLite connection requires a file upload or a valid file path"
                )

        # 3. Prefetch Schema
        logger.info(f"Pre-fetching schema for {conn_request.database_type} connection to {conn_request.host}")

        # Mark prefetch as started
        schema_cache.mark_prefetch_start(conn_request)

        schema = None
        try:
            # Fetch schema asynchronously (will be cached automatically)
            # Add timeout to prevent hanging connections (60 seconds max for schema fetch)
            timeout_seconds = max(conn_request.timeout or 60, 30)

            # For SQLite, ensure we wait longer if needed? 
            # The logic inside fetch_database_schema should handle it.

            schema = await asyncio.wait_for(
                response_builder.fetch_database_schema(conn_request, use_cache=True, wait_for_prefetch=False),
                timeout=timeout_seconds
            )
        except asyncio.TimeoutError:
            logger.error(f"Timeout pre-fetching schema for {conn_request.database_type} after {timeout_seconds}s")
            schema_cache.mark_prefetch_complete(conn_request)
            return APIResponse(
                success=False,
                message=f"Schema pre-fetch timed out after {timeout_seconds} seconds",
                data=None,
                error_code="SCHEMA_PREFETCH_TIMEOUT",
                request_id=get_request_id(request)
            )
        except Exception as inner_e:
            logger.error(ERROR_DURING_SCHEMA_FETCH.format(error=str(inner_e)), exc_info=True)
            schema_cache.mark_prefetch_complete(conn_request)
            raise
        finally:
            schema_cache.mark_prefetch_complete(conn_request)

        # Validate schema was fetched successfully
        if schema is None:
            logger.error(f"❌ [PREFETCH FAILED] Schema fetch returned None for {conn_request.host}")
            return APIResponse(
                success=False,
                message="Schema pre-fetch failed: No schema data returned. Schema will be fetched on-demand when generating queries.",
                data={
                    "schema_cached": False,
                    "will_fetch_on_demand": True,
                    "database_type": conn_request.database_type,
                    "error": ERROR_SCHEMA_FETCH_RETURNED_NONE,
                    "recovery": "Schema will be fetched automatically on query generation"
                },
                error_code="SCHEMA_PREFETCH_ERROR",
                request_id=get_request_id(request)
            )

        # Get table/node count
        if conn_request.database_type == "neo4j":
            count = len(schema.get('nodes', {}))
            count_type = "nodes"
        else:
            count = len(schema.get('tables', {}))
            count_type = "tables"

        logger.info(LOG_SCHEMA_PREFETCHED_TEMPLATE.format(count=count, type=count_type))

        result_data = {
            "tables_count": count if count_type == "tables" else 0,
            "nodes_count": count if count_type == "nodes" else 0,
            "schema_cached": True,
            "database_type": conn_request.database_type,
            "cache_ttl_minutes": 10
        }

        if conn_request.database_type == DatabaseType.SQLITE and file:
            result_data["filename"] = file.filename
            result_data["file_size"] = file.size if hasattr(file, 'size') else 0

        return APIResponse(
            success=True,
            message=f"Schema pre-fetched and cached successfully. {count} {count_type} available.",
            data=result_data,
            request_id=get_request_id(request)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            ERROR_PREFETCH_FAILED_TEMPLATE.format(
                host=conn_request.host if 'conn_request' in locals() else "unknown",
                database=conn_request.database if 'conn_request' in locals() else "unknown",
                error=str(e)
            ),
            exc_info=True
        )
        # Ensure prefetch is marked as complete even on error
        try:
            if 'conn_request' in locals():
                schema_cache.mark_prefetch_complete(conn_request)
        except Exception:
            pass

        return APIResponse(
            success=False,
            message=f"Schema pre-fetch failed: {str(e)}. Schema will be fetched on-demand when generating queries.",
            data={
                "schema_cached": False,
                "will_fetch_on_demand": True,
                "database_type": conn_request.database_type if 'conn_request' in locals() else "unknown",
                "error_type": type(e).__name__,
                "error": str(e),
                "recovery": "Schema will be fetched automatically on query generation (may take 5-30 seconds)",
                "cache_impact": "Cache miss expected on first query generation"
            },
            request_id=get_request_id(request),
            error_code="SCHEMA_PREFETCH_ERROR"
        )
    finally:
        # Clean up temporary file for SQLite
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))

