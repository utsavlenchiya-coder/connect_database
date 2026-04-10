"""
Table Listing Endpoints

This module handles endpoints for retrieving database table information.
Router: /api/v1/connection
"""

import asyncio
import logging
import os
from typing import Dict, Optional

from app.apis.connection import utils as conn_utils
from app.apis.connection.endpoints.shared import (
    parse_connection_request,
    handle_sqlite_file_upload,
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.connection.services.connection_manager import ConnectionManager
from app.core.constants import (
    ERROR_FAILED_TO_FETCH_TABLES,
    WARNING_FAILED_TO_CLEANUP_TEMP_FILE,
    WARNING_EXISTING_REQUEST_FAILED,
)
from app.core.dependencies import get_connection_manager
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
logger = logging.getLogger(__name__)

router = APIRouter()

# Request deduplication: Track in-flight requests to prevent duplicate concurrent requests
_inflight_table_requests: Dict[str, asyncio.Task] = {}
_inflight_lock = asyncio.Lock()


async def _execute_table_fetch(
        conn_request: DatabaseConnectionRequest,
        request_key: str,
        connection_manager: ConnectionManager
) -> APIResponse:
    """Internal helper to execute table fetch with deduplication.

    Args:
        conn_request (DatabaseConnectionRequest): The connection request object.
        request_key (str): Unique key for request deduplication.

    Returns:
        DetailedResponse: The response object containing table list or error.
    """

    # Check for existing task
    existing_task = await conn_utils.get_existing_task(request_key, _inflight_table_requests, _inflight_lock, logger)
    if existing_task is not None:
        try:
            return await existing_task
        except Exception as e:
            logger.warning(WARNING_EXISTING_REQUEST_FAILED.format(error=e))
            async with _inflight_lock:
                _inflight_table_requests.pop(request_key, None)

    # Create task helper function
    async def _fetch_tables_with_cleanup():
        """Fetch tables and clean up request tracking."""
        try:
            task = conn_utils.create_fetch_tables_task(
                conn_request, connection_manager, logger, APIResponse
            )
            return await task
        finally:
            async with _inflight_lock:
                _inflight_table_requests.pop(request_key, None)

    # Create new task
    task = asyncio.create_task(_fetch_tables_with_cleanup())
    async with _inflight_lock:
        _inflight_table_requests[request_key] = task

    return await task


@router.post("/tables", response_model=APIResponse)
@limiter.limit("20/minute")  # Prevent schema enumeration
async def get_tables(
        request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
        connection_manager: ConnectionManager = Depends(get_connection_manager)
):
    """
    Get list of tables from a database (Unified Endpoint).
    
    **Authentication required (Bearer Token).**
    
    Args:
        conn_request (DatabaseConnectionRequest): Decrypted connection info from token.
        file (Optional[UploadFile]): Optional file upload (required for SQLite).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Response containing:
            - tables (list): List of table names.
            - count (int): Total table count.
            - database_type (str): Type of database connected.
    
    **Performance**: Request deduplication prevents duplicate concurrent requests.
    """
    temp_file_path = None

    try:
        # 1. Credentials extracted via Dependency
        # conn_request is already valid object from token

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

        # 3. Request Deduplication and Execution
        request_key = f"{conn_request.database_type}:{conn_request.host}:{conn_request.port}:{conn_request.database}:{conn_request.username}"

        result = await _execute_table_fetch(conn_request, request_key, connection_manager)

        # Add filename/size info if SQLite
        if conn_request.database_type == DatabaseType.SQLITE and file and result.success and result.data:
            result.data["filename"] = file.filename
            result.data["file_size"] = file.size if hasattr(file, 'size') else 0

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(ERROR_FAILED_TO_FETCH_TABLES.format(error=str(e)), exc_info=True)
        return APIResponse(
            success=False,
            message=ERROR_FAILED_TO_FETCH_TABLES.format(error=str(e)),
            data=None,
            error_code="TABLES_FETCH_ERROR",
            request_id=get_request_id(request)
        )
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))

