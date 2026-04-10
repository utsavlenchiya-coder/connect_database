"""
File Handling Utilities for SQLite

Handles SQLite file uploads, temporary file creation, validation, and cleanup.
All file operations are designed to work with FastAPI's async endpoints.
"""

import asyncio
import os
import tempfile
from datetime import datetime
from typing import Optional

from app.core.constants import (
    ALLOWED_SQLITE_EXTENSIONS,
    ERROR_NO_FILE_PROVIDED,
    ERROR_INVALID_FILE_TYPE,
    ERROR_QUESTION_REQUIRED,
    ERROR_SQL_QUERY_REQUIRED,
    ERROR_ONLY_INSERT_ALLOWED,
)


def validate_sqlite_file(file) -> str:
    """
    Validate SQLite file and return file extension.
    
    Args:
        file (UploadFile): UploadFile object.
    
    Returns:
        str: File extension.
    
    Raises:
        ValueError: If file validation fails.
    """
    if not file.filename:
        raise ValueError(ERROR_NO_FILE_PROVIDED)
    
    file_extension = os.path.splitext(file.filename.lower())[1]
    if file_extension not in ALLOWED_SQLITE_EXTENSIONS:
        raise ValueError(
            ERROR_INVALID_FILE_TYPE.format(extensions=', '.join(ALLOWED_SQLITE_EXTENSIONS))
        )
    
    return file_extension


def _create_temp_sqlite_file_sync(content: bytes, file_extension: str) -> str:
    """
    Synchronous helper to create temporary SQLite file.
    
    Args:
        content (bytes): File content bytes.
        file_extension (str): File extension.
    
    Returns:
        str: Path to temporary file.
    """
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=file_extension)
    temp_file.write(content)
    temp_file_path = temp_file.name
    temp_file.close()
    return temp_file_path


async def create_temp_sqlite_file(content: bytes, file_extension: str) -> str:
    """
    Create temporary SQLite file asynchronously and return path.
    
    Args:
        content (bytes): File content bytes
        file_extension (str): File extension
        
    Returns:
        Path to temporary file
        
    Note:
        This function wraps the synchronous file operation in asyncio.to_thread
        to avoid blocking the event loop in async functions.
    """
    return await asyncio.to_thread(_create_temp_sqlite_file_sync, content, file_extension)


def cleanup_temp_file(temp_file_path: Optional[str]) -> None:
    """
    Clean up temporary SQLite file.
    
    Args:
        temp_file_path (Optional[str]): Path to temporary file.
    
    Returns:
        None: Removes file if it exists.
    """
    if temp_file_path and os.path.exists(temp_file_path):
        try:
            os.unlink(temp_file_path)
        except OSError:
            pass


def validate_file_provided(file) -> None:
    """
    Validate that file is provided with filename.
    
    Args:
        file (UploadFile): UploadFile object.
    
    Returns:
        None: Raises exception if validation fails.
    
    Raises:
        ValueError: If file not provided.
    """
    if not file.filename:
        raise ValueError(ERROR_NO_FILE_PROVIDED)


def validate_sql_query_provided(sql_query: str) -> None:
    """
    Validate that SQL query is provided and not empty.
    
    Args:
        sql_query (str): SQL query string.
    
    Returns:
        None: Raises exception if validation fails.
    
    Raises:
        ValueError: If query is empty.
    """
    if not sql_query.strip():
        raise ValueError(ERROR_SQL_QUERY_REQUIRED)


def validate_insert_query_type(sql_query: str) -> None:
    """
    Validate that SQL query is an INSERT statement.
    
    Args:
        sql_query (str): SQL query string.
    
    Returns:
        None: Raises exception if validation fails.
    
    Raises:
        ValueError: If not an INSERT query.
    """
    if not sql_query.strip().upper().startswith("INSERT"):
        raise ValueError(ERROR_ONLY_INSERT_ALLOWED)


def validate_file_extension(filename: str) -> str:
    """
    Validate file extension and return it.
    
    Args:
        filename (str): File name.
    
    Returns:
        str: File extension.
    
    Raises:
        ValueError: If extension is invalid.
    """
    file_extension = os.path.splitext(filename.lower())[1]
    if file_extension not in ALLOWED_SQLITE_EXTENSIONS:
        raise ValueError(
            ERROR_INVALID_FILE_TYPE.format(extensions=', '.join(ALLOWED_SQLITE_EXTENSIONS))
        )
    return file_extension


def validate_insert_request(file, sql_query: str) -> str:
    """
    Validate INSERT query request and return file extension.
    
    Args:
        file (UploadFile): Uploaded SQLite database file.
        sql_query (str): SQL INSERT query to validate.
    
    Returns:
        str: File extension of the uploaded file.
    
    Raises:
        ValueError: If validation fails.
    """
    validate_file_provided(file)
    validate_sql_query_provided(sql_query)
    validate_insert_query_type(sql_query)
    return validate_file_extension(file.filename)


def generate_modified_filename(original_filename: str, file_extension: str) -> str:
    """
    Generate a timestamped filename for modified database.
    
    Args:
        original_filename (str): Original filename.
        file_extension (str): File extension.
    
    Returns:
        str: New filename with timestamp.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(original_filename)[0]
    return f"{base_name}_modified_{timestamp}{file_extension}"


def validate_sqlite_generation_request(file, question: str) -> str:
    """
    Validate request parameters and return file extension.
    
    Args:
        file (UploadFile): UploadFile object.
        question (str): Natural language question.
    
    Returns:
        str: File extension.
        
    Raises:
        ValueError: If validation fails
    """
    if not file.filename:
        raise ValueError(ERROR_NO_FILE_PROVIDED)
    
    if not question.strip():
        raise ValueError(ERROR_QUESTION_REQUIRED)
    
    file_extension = os.path.splitext(file.filename.lower())[1]
    if file_extension not in ALLOWED_SQLITE_EXTENSIONS:
        raise ValueError(
            ERROR_INVALID_FILE_TYPE.format(extensions=', '.join(ALLOWED_SQLITE_EXTENSIONS))
        )
    
    return file_extension

