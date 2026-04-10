"""
Shared utilities for connection endpoints.

This module provides common functions used across multiple endpoint files
to reduce code duplication and improve maintainability.
"""

import json
import os
from typing import Optional

from app.apis.connection import utils as conn_utils
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.constants import (
    ERROR_NO_FILE_PROVIDED,
    ALLOWED_SQLITE_EXTENSIONS,
    ERROR_INVALID_FILE_TYPE,
)
from fastapi import HTTPException, UploadFile, status


def parse_connection_request(request_json: str) -> DatabaseConnectionRequest:
    """Parse and validate connection request JSON.
    
    This function is shared across multiple endpoints to avoid code duplication.
    It parses a JSON string into a DatabaseConnectionRequest object and validates it.
    
    Args:
        request_json (str): JSON string containing connection parameters.
            Should contain fields like database_type, host, port, username, etc.
    
    Returns:
        DatabaseConnectionRequest: Validated connection request object.
    
    Raises:
        HTTPException: If JSON is invalid or validation fails.
            - 400 Bad Request: If JSON format is invalid
            - 400 Bad Request: If validation fails (e.g., missing required fields)
    
    Example:
        ```python
        request_json = '{"database_type": "postgresql", "host": "localhost", ...}'
        request = parse_connection_request(request_json)
        ```
    """
    try:
        request_data = json.loads(request_json)
        return DatabaseConnectionRequest(**request_data)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON format in 'request' field"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Validation error: {str(e)}"
        )


async def handle_sqlite_file_upload(file: Optional[UploadFile]) -> str:
    """Handle SQLite file upload and return temporary file path.
    
    This function validates and processes SQLite database file uploads.
    It checks file presence, validates file extension, and saves the file
    to a temporary location for processing.
    
    Args:
        file (Optional[UploadFile]): The uploaded file object from FastAPI.
            Should be a SQLite database file (.db, .sqlite, .sqlite3).
    
    Returns:
        str: Path to the temporary SQLite file where the uploaded content
            has been saved. This path can be used for database operations.
    
    Raises:
        HTTPException: If file validation fails.
            - 400 Bad Request: If file is missing
            - 400 Bad Request: If file has no filename
            - 400 Bad Request: If file extension is not allowed
                (must be one of: .db, .sqlite, .sqlite3)
    
    Example:
        ```python
        @router.post("/endpoint")
        async def my_endpoint(file: UploadFile = File(...)):
            temp_path = await handle_sqlite_file_upload(file)
            # Use temp_path for database operations
        ```
    
    Note:
        The temporary file should be cleaned up after use using
        `conn_utils.cleanup_temp_file(temp_path)`.
    """
    if not file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SQLite connection requires a file upload"
        )

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_NO_FILE_PROVIDED
        )

    file_extension = os.path.splitext(file.filename.lower())[1]
    if file_extension not in ALLOWED_SQLITE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_INVALID_FILE_TYPE.format(
                extensions=', '.join(ALLOWED_SQLITE_EXTENSIONS)
            )
        )

    content = await file.read()
    return await conn_utils.create_temp_sqlite_file(content, file_extension)


__all__ = [
    'parse_connection_request',
    'handle_sqlite_file_upload',
]

