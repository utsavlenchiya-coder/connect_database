"""
Query Execution Endpoints

This module handles endpoints for executing SQL queries on SQLite databases.
Router: /api/v1/connection
"""

import logging
import sqlite3

from app.apis.connection import utils as conn_utils
from app.apis.connection.dependencies import (
    get_async_sqlite_operations
)
from app.core.deps import get_current_connection
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.sqlite.async_wrapper import AsyncSQLiteOperations
from app.core.constants import (
    ERROR_NO_ROWS_INSERTED,
    ERROR_NO_MATCHING_RECORDS,
    ERROR_INSERT_NO_ROWS_MESSAGE,
    ERROR_INSERT_NO_ROWS_SUGGESTION,
    ERROR_FAILED_TO_EXECUTE_INSERT,
    ERROR_FAILED_TO_EXECUTE_UPDATE,
    ERROR_SQLITE_INSERT_EXECUTION,
    ERROR_EXECUTING_SQLITE_INSERT,
    ERROR_SQLITE_UPDATE_EXECUTION,
    ERROR_EXECUTING_SQLITE_UPDATE,
    WARNING_INSERT_ZERO_ROWS,
    WARNING_UPDATE_ZERO_ROWS
)
from app.core.dependencies import get_sqlite_executor_service
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi import Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/execute-sqlite")
@limiter.limit("30/minute")  # Allow frequent query execution
async def execute_sqlite_query(
        request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: UploadFile = File(...),
        sql_query: str = Form(""),
        db: Session = Depends(get_db),
        async_operations: AsyncSQLiteOperations = Depends(get_async_sqlite_operations),
        executor=Depends(get_sqlite_executor_service)
):
    """
    Execute SQL query on SQLite database file.
    
    This endpoint executes SELECT queries on SQLite databases.
    
    **Authentication required (Bearer Token).**
    
    **Parameters:**
    - **file**: SQLite database file (.db, .sqlite, .sqlite3)
    - **sql_query**: SQL query to execute (typically SELECT)
    
    **Returns:**
    - JSON response with query results
    
    **Note:**
    - Only SELECT queries are supported
    - For INSERT/UPDATE operations, use the dedicated endpoints
    """
    temp_file_path = None
    try:
        if not sql_query or not sql_query.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SQL query is required"
            )

        try:
            file_extension = conn_utils.validate_sqlite_file(file)
        except (ValueError, HTTPException) as e:
            logger.error(f"Invalid SQLite file: {str(e)}")
            if isinstance(e, HTTPException):
                raise
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid SQLite file: {str(e)}"
            )

        # Create temporary file
        content = await file.read()
        temp_file_path = await conn_utils.create_temp_sqlite_file(content, file_extension)

        logger.info(f"Executing query on SQLite file: {file.filename}")

        # Execute the query using SQLiteExecutorService (synchronous)
        try:
            result = executor.execute_sqlite_select_query(temp_file_path, sql_query)

            return APIResponse(
                success=True,
                message="Query executed successfully",
                data={
                    "sql_query": sql_query,
                    "results": result.get("rows", []),
                    "row_count": result.get("total_count", 0),
                    "execution_time_ms": result.get("execution_time_ms", 0),
                    "filename": file.filename,
                    "database_type": "sqlite"
                },
                request_id=get_request_id(request)
            )
        except sqlite3.OperationalError as e:
            logger.error(f"SQLite error: {str(e)}")
            # Return 200 with success=False for SQLite errors (query syntax errors, etc.)
            return APIResponse(
                success=False,
                message="Query execution failed",
                error_code="QUERY_EXECUTION_ERROR",
                data={
                    "sql_query": sql_query,
                    "results": [],
                    "row_count": 0,
                    "error_message": str(e),
                    "filename": file.filename,
                    "database_type": "sqlite"
                },
                request_id=get_request_id(request)
            )
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to execute query: {str(e)}"
            )

    except HTTPException:
        conn_utils.cleanup_temp_file(temp_file_path)
        raise
    except Exception as e:
        conn_utils.cleanup_temp_file(temp_file_path)
        logger.error(f"Error executing SQLite query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute query: {str(e)}"
        )
    finally:
        conn_utils.cleanup_temp_file(temp_file_path)


@router.post("/execute-insert-sqlite")
@limiter.limit("30/minute")  # Allow frequent database writes
async def execute_sqlite_insert_query(
        request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: UploadFile = File(...),
        sql_query: str = Form(""),
        return_file: bool = Form(True),
        db: Session = Depends(get_db),
        async_operations: AsyncSQLiteOperations = Depends(get_async_sqlite_operations),
):
    """
    Manual execution endpoint for INSERT queries on SQLite databases.
    
    This endpoint executes INSERT queries that were previously blocked for safety.
    Use this after reviewing the generated INSERT query and confirming it's correct.
    
    **Authentication required (Bearer Token).**
    
    **Parameters:**
    - **file**: SQLite database file (.db, .sqlite, .sqlite3)
    - **sql_query**: INSERT SQL query to execute
    - **return_file**: If True, returns the modified database file for download (default: True)
    
    **Returns:**
    - If return_file=True: Downloads the modified SQLite database file
    - If return_file=False: Returns JSON with execution results
    
    **Important:**
    - The modified database file contains your inserted data
    - Download and replace your original file to persist changes
    - Original file is never modified (server works on a copy)
    
    **Safety Note:**
    This endpoint bypasses safety checks for INSERT operations only.
    """
    temp_file_path = None
    try:
        file_extension = conn_utils.validate_sqlite_file(file)

        # Create temporary file
        content = await file.read()
        temp_file_path = await conn_utils.create_temp_sqlite_file(content, file_extension)

        logger.info(f"Executing INSERT on SQLite file: {file.filename}")

        # Execute the INSERT query (async - non-blocking)
        try:
            row_count, execution_time = await async_operations.execute_insert_query(temp_file_path, sql_query)
            logger.info(f"INSERT executed successfully: {row_count} row(s) inserted")

            # Validation: Check if INSERT actually inserted rows
            if row_count == 0:
                logger.warning(WARNING_INSERT_ZERO_ROWS)
                conn_utils.cleanup_temp_file(temp_file_path)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": ERROR_NO_ROWS_INSERTED,
                        "message": ERROR_INSERT_NO_ROWS_MESSAGE,
                        "sql_query": sql_query,
                        "rows_inserted": 0,
                        "suggestion": ERROR_INSERT_NO_ROWS_SUGGESTION
                    }
                )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(ERROR_SQLITE_INSERT_EXECUTION.format(error=str(e)))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_FAILED_TO_EXECUTE_INSERT.format(error=str(e))
            )

        # Return appropriate response based on return_file flag
        if return_file:
            return FileResponse(
                path=temp_file_path,
                filename=file.filename,
                media_type='application/octet-stream',
                headers={
                    'X-Rows-Affected': str(row_count),
                    'X-Execution-Time': str(execution_time),
                    'X-File-Extension': file_extension
                }
            )
        else:
            return APIResponse(
                success=True,
                message="INSERT query executed successfully",
                data={
                    "sql_query": sql_query,
                    "rows_affected": row_count,
                    "execution_time_ms": execution_time * 1000,
                    "filename": file.filename,
                    "database_type": "sqlite"
                },
                request_id=get_request_id(request)
            )

    except HTTPException:
        conn_utils.cleanup_temp_file(temp_file_path)
        raise
    except Exception as e:
        conn_utils.cleanup_temp_file(temp_file_path)
        logger.error(ERROR_EXECUTING_SQLITE_INSERT.format(error=str(e)), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_FAILED_TO_EXECUTE_INSERT.format(error=str(e))
        )


@router.post("/execute-update-sqlite")
@limiter.limit("30/minute")  # Allow frequent database writes
async def execute_sqlite_update_query(
        request: Request,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        file: UploadFile = File(...),
        sql_query: str = Form(""),
        return_file: bool = Form(True),
        db: Session = Depends(get_db),
        async_operations: AsyncSQLiteOperations = Depends(get_async_sqlite_operations),
):
    """
    Manual execution endpoint for UPDATE queries on SQLite databases.
    
    This endpoint executes UPDATE queries that were previously blocked for safety.
    Use this after reviewing the generated UPDATE query and confirming it's correct.
    
    **Authentication required (Bearer Token).**
    
    **Parameters:**
    - **file**: SQLite database file (.db, .sqlite, .sqlite3)
    - **sql_query**: UPDATE SQL query to execute
    - **return_file**: If True, returns the modified database file for download (default: True)
    
    **Returns:**
    - If return_file=True: Downloads the modified SQLite database file
    - If return_file=False: Returns JSON with execution results
    
    **Important:**
    - The modified database file contains your updated data
    - Download and replace your original file to persist changes
    - Original file is never modified (server works on a copy)
    
    **Safety Note:**
    This endpoint bypasses safety checks for UPDATE operations only.
    """
    temp_file_path = None
    try:
        file_extension = conn_utils.validate_sqlite_file(file)

        # Create temporary file
        content = await file.read()
        temp_file_path = await conn_utils.create_temp_sqlite_file(content, file_extension)

        logger.info(f"Executing UPDATE on SQLite file: {file.filename}")

        # Execute the UPDATE query (async - non-blocking)
        try:
            row_count, execution_time, matching_rows_before = await async_operations.execute_update_query(
                temp_file_path, sql_query)
            logger.info(f"UPDATE executed: {row_count} row(s) updated (matched {matching_rows_before} rows before)")

            # Validation: Check if any rows were affected
            if matching_rows_before == 0:
                logger.warning(WARNING_UPDATE_ZERO_ROWS)
                conn_utils.cleanup_temp_file(temp_file_path)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": ERROR_NO_MATCHING_RECORDS,
                        "message": "The WHERE clause in your UPDATE query does not match any existing records in the database.",
                        "sql_query": sql_query,
                        "rows_matched": 0,
                        "suggestion": "Please verify the data exists in the database before executing UPDATE. Check your WHERE clause conditions."
                    }
                )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(ERROR_SQLITE_UPDATE_EXECUTION.format(error=str(e)))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_FAILED_TO_EXECUTE_UPDATE.format(error=str(e))
            )

        # Return appropriate response based on return_file flag
        if return_file:
            return FileResponse(
                path=temp_file_path,
                filename=file.filename,
                media_type='application/x-sqlite3',
                headers={
                    'X-Rows-Updated': str(row_count),
                    'X-Rows-Matched-Before': str(matching_rows_before),
                    'X-Execution-Time-Ms': str(int(execution_time * 1000)),
                    'X-File-Extension': file_extension,
                    'Content-Disposition': f'attachment; filename="{file.filename}"'
                }
            )
        else:
            return APIResponse(
                success=True,
                message=f"UPDATE query executed successfully: {row_count} row(s) updated",
                data={
                    "sql_query": sql_query,
                    "rows_affected": row_count,
                    "rows_matched_before": matching_rows_before,
                    "execution_time_ms": execution_time * 1000,
                    "filename": file.filename,
                    "database_type": "sqlite",
                    "validation": {
                        "matching_records_found": matching_rows_before > 0,
                        "records_matched": matching_rows_before
                    }
                },
                request_id=get_request_id(request)
            )

    except HTTPException:
        conn_utils.cleanup_temp_file(temp_file_path)
        raise
    except Exception as e:
        conn_utils.cleanup_temp_file(temp_file_path)
        logger.error(ERROR_EXECUTING_SQLITE_UPDATE.format(error=str(e)), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_FAILED_TO_EXECUTE_UPDATE.format(error=str(e))
        )
