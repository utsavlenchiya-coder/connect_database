"""
Data Retrieval Endpoints

This module handles endpoints for retrieving table data with pagination.
Router: /api/v1/connection
"""

import asyncio
import logging
import os
import inspect
from typing import Optional

from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.endpoints.shared import (
    parse_connection_request,
    handle_sqlite_file_upload,
)
from app.apis.connection.schemas import DatabaseType, DatabaseConnectionRequest
from app.apis.connection.services.connection_manager import ConnectionManager
from app.core.constants import (
    ERROR_TABLE_NAME_REQUIRED,
    ERROR_FAILED_TO_RETRIEVE_TABLE_DATA,
    ERROR_FAILED_TO_FETCH_TABLE_DATA,
    WARNING_FAILED_TO_CLEANUP_TEMP_FILE,
)
from app.core.dependencies import (
    get_connection_manager,
    get_sqlite_service
)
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


@router.post("/data", response_model=APIResponse)
@limiter.limit("30/minute")  # Allow frequent data retrieval
async def get_table_data(
        request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        table_name: str = Form(..., description="Name of the table/index to query"),
        page: int = Form(1, ge=1, description="Page number (1-based)"),
        limit: int = Form(10, ge=1, le=1000, description="Number of records per page"),
        file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
        connection_manager: ConnectionManager = Depends(get_connection_manager),
        sqlite_service: SQLiteService = Depends(get_sqlite_service)
):
    """
    Get data from a specific table/index with pagination (Unified Endpoint).
    
    **Authentication required (Bearer Token).**
    
    Args:
        conn_request (DatabaseConnectionRequest): Decrypted connection info from token.
        table_name (str): Name of the table/index to query.
        page (int): Page number (1-based).
        limit (int): Number of records per page.
        file (Optional[UploadFile]): Optional file upload (required for SQLite).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Response containing:
            - data (list): List of table rows.
            - pagination (dict): Pagination metadata.
            - database_type (str): Type of database.
    """
    temp_file_path = None

    try:
        # 1. Credentials extracted via Dependency
        # conn_request is already valid object from token

        if not table_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_TABLE_NAME_REQUIRED
            )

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

        # 3. Fetch Data
        timeout_seconds = max(conn_request.timeout or 30, 30)

        if conn_request.database_type == DatabaseType.SQLITE:
            # Use SQLite Service directly
            offset = (page - 1) * limit
            table_data, total_count = sqlite_service.get_table_data(conn_request, table_name, limit, offset)
        else:
            # Get the appropriate service based on database type
            service = connection_manager.get_service(conn_request.database_type)

            # Get table data using database-specific method
            if conn_request.database_type == "elasticsearch":
                # Use Elasticsearch-specific method
                table_data, total_count = await asyncio.wait_for(
                    asyncio.to_thread(
                        service.get_elasticsearch_data,
                        conn_request,
                        table_name,
                        page,
                        limit
                    ),
                    timeout=timeout_seconds
                )
            else:
                # Use generic method for SQL databases
                offset = (page - 1) * limit
                
                # Check if the driver method is async (like MySQL) or sync (like PostgreSQL/SQLite)
                if inspect.iscoroutinefunction(service.get_table_data):
                    table_data, total_count = await asyncio.wait_for(
                        service.get_table_data(
                            conn_request,
                            table_name,
                            limit,
                            offset
                        ),
                        timeout=timeout_seconds
                    )
                else:
                    # Run sync method in thread
                    table_data, total_count = await asyncio.wait_for(
                        asyncio.to_thread(
                            service.get_table_data,
                            conn_request,
                            table_name,
                            limit,
                            offset
                        ),
                        timeout=timeout_seconds
                    )

        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit
        has_next = page < total_pages
        has_previous = page > 1

        result_data = {
            "table_name": table_name,
            "data": table_data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total_rows": total_count,
                "total_pages": total_pages,
                "has_next": has_next,
                "has_previous": has_previous
            },
            "database_type": conn_request.database_type
        }

        if conn_request.database_type == DatabaseType.SQLITE and file:
            result_data["filename"] = file.filename
            result_data["file_size"] = file.size if hasattr(file, 'size') else 0

        return APIResponse(
            success=True,
            message=f"Table data retrieved for '{table_name}'",
            data=result_data,
            request_id=get_request_id(request)
        )

    except asyncio.TimeoutError:
        logger.error(f"Timeout retrieving data for table '{table_name}' after {timeout_seconds}s")
        return APIResponse(
            success=False,
            message=f"Request timed out after {timeout_seconds} seconds",
            data=None,
            error_code="TABLE_DATA_FETCH_TIMEOUT",
            request_id=get_request_id(request)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(ERROR_FAILED_TO_RETRIEVE_TABLE_DATA.format(table_name=table_name, error=str(e)))
        return APIResponse(
            success=False,
            message=ERROR_FAILED_TO_FETCH_TABLE_DATA.format(table_name=table_name, error=str(e)),
            data=None,
            error_code="TABLE_DATA_FETCH_ERROR",
            request_id=get_request_id(request)
        )
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))

