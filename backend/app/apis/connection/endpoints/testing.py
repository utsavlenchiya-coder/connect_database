"""
Connection Testing Endpoints

This module handles database connection testing and validation endpoints.
Router: /api/v1/connection
"""

import logging
import os
from typing import Optional

from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.endpoints.shared import (
    parse_connection_request,
    handle_sqlite_file_upload
)
from app.apis.connection.schemas import DatabaseType
from app.apis.connection.services.connection_manager import ConnectionManager
from app.core.constants import (
    ERROR_DATABASE_CONNECTION_ERROR_LOG,
    ERROR_UNEXPECTED_ERROR_TESTING_CONNECTION,
    WARNING_FAILED_TO_CLEANUP_TEMP_FILE,
    ERROR_SQLITE_FILE_VALIDATION_FAILED,
    ERROR_UNKNOWN_DATABASE_ERROR,
    ERROR_VALIDATING_SQLITE_FILE,
    ERROR_FILE_VALIDATION_ERROR
)
from app.core.dependencies import (
    get_connection_manager,
    get_sqlite_service
)
from app.core.deps import get_current_connection
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.exceptions import DatabaseConnectionException
from app.core.logger import get_logger
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Request
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
logger = get_logger(__name__)

router = APIRouter()


@router.post("/test", response_model=APIResponse)
@limiter.limit("20/minute")  # Prevent connection spam
async def test_connection(
    request: Request,
        # The dependency now parses and decrypts the token to get the connection request
        # This replaces the 'request: str = Form(...)' which required credentials in every call
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: Optional[UploadFile] = File(None),
        db: Session = Depends(get_db),
        connection_manager: ConnectionManager = Depends(get_connection_manager)
):
    """
    Test a database connection (Unified Endpoint).
    
    Handles both file-based (SQLite) and network-based (PostgreSQL, MySQL, etc.) connections.
    
    Args:
        request (str): JSON string containing `DatabaseConnectionRequest` fields (host, port, etc.).
        file (Optional[UploadFile]): Optional file upload (required for new SQLite connections).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Connection success status and details including:
            - success (bool): Whether connection succeeded.
            - message (str): Status message.
            - data (dict): Connection info and response time.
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
                    detail="SQLite connection requires a file upload or a valid file path in 'host'"
                )

        # 3. Test Connection
        logger.info(f"Testing {conn_request.database_type} connection")
        response = await connection_manager.test_connection(conn_request)

        # 4. Prepare Response
        response_data = {
            "status": response.status,
            "connection_info": response.connection_info,
            "response_time_ms": response.response_time_ms,
            "timestamp": response.timestamp,
            "error_code": response.error_code,
            "error_details": response.error_details,
        }

        # Inject temp path for SQLite if applicable
        if conn_request.database_type == DatabaseType.SQLITE and temp_file_path:
            if response.connection_info:
                response.connection_info.host = temp_file_path

        return APIResponse(
            success=response.success,
            message=response.message,
            data=response_data,
            request_id=get_request_id(request)
        )

    except DatabaseConnectionException as e:
        logger.error(ERROR_DATABASE_CONNECTION_ERROR_LOG.format(message=e.message))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": e.message,
                "error_code": e.error_code,
                "details": e.details
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(ERROR_UNEXPECTED_ERROR_TESTING_CONNECTION.format(error=str(e)), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))


@router.post("/validate-sqlite-file", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent file upload abuse
async def validate_sqlite_file(
    request: Request,
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
        sqlite_service: SQLiteService = Depends(get_sqlite_service)
):
    """
    Validate a SQLite database file upload.
    
    Args:
        file (UploadFile): SQLite database file (.db, .sqlite, .sqlite3).
        db (Session): Database session dependency.
    
    Returns:
        DetailedResponse: Validation result including:
            - success (bool): Whether validation succeeded.
            - data (dict): File metadata and validation details.
    """
    temp_file_path = None
    try:
        # Create temporary file using the shared helper
        # Note: handle_sqlite_file_upload raises HTTPException if file is invalid
        temp_file_path = await handle_sqlite_file_upload(file)

        # Validate the SQLite file
        validation_result = sqlite_service.validate_database_file(temp_file_path)

        request_id = get_request_id(request)

        if validation_result.get("valid", False):
            return APIResponse(
                success=True,
                message="SQLite file validated successfully",
                data={
                    "filename": file.filename,
                    "file_size": file.size,
                    # Note: UploadFile.size might not be available in all contexts, but is in newer FastAPI/Starlette. If not, we can use os.path.getsize(temp_file_path)
                    "validation": validation_result
                },
                request_id=request_id
            )
        else:
            return APIResponse(
                success=False,
                message=ERROR_SQLITE_FILE_VALIDATION_FAILED.format(
                    error=validation_result.get('error', ERROR_UNKNOWN_DATABASE_ERROR)
                ),
                error_code="VALIDATION_FAILED",
                data={
                    "filename": file.filename,
                    "file_size": file.size,
                    "validation": validation_result
                },
                request_id=request_id
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(ERROR_VALIDATING_SQLITE_FILE.format(error=str(e)), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_FILE_VALIDATION_ERROR.format(error=str(e))
        )
    finally:
        # Clean up temporary file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                logger.warning(WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=e))
