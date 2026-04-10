"""
Async Wrapper for SQLite Operations

Provides async wrappers for blocking SQLite operations to prevent
blocking the event loop in async FastAPI endpoints.
"""

import asyncio
import logging
from typing import Dict, Any, List, Tuple, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.sqlite.operations import SQLiteOperationsService

logger = logging.getLogger(__name__)


class AsyncSQLiteOperations:
    """Async wrapper for SQLiteOperationsService.
    
    Wraps blocking SQLite operations in asyncio.to_thread() to prevent
    blocking the event loop in async FastAPI endpoints. This allows the
    server to remain responsive and handle multiple concurrent requests
    while database operations execute in background threads.
    
    All methods are async and delegate to the synchronous SQLiteOperationsService,
    running operations in a thread pool to avoid blocking the event loop.
    
    Example:
        ```python
        async_ops = AsyncSQLiteOperations(SQLiteOperationsService())
        row_count, exec_time = await async_ops.execute_insert_query(
            "/path/to/db.sqlite",
            "INSERT INTO users (name) VALUES ('John')"
        )
        ```
    
    Note:
        This wrapper is essential for production use. Without it, blocking
        SQLite operations would freeze the entire FastAPI server, preventing
        it from handling other requests.
    """

    def __init__(self, operations_service: SQLiteOperationsService):
        """Initialize async wrapper.
        
        Args:
            operations_service (SQLiteOperationsService): The synchronous
                operations service to wrap. All async methods will delegate
                to this service, running its methods in a thread pool.
        
        Raises:
            TypeError: If operations_service is not an instance of
                SQLiteOperationsService.
        """
        self.operations = operations_service
        self.logger = logger

    async def validate_database_file(self, file_path: str) -> Dict[str, Any]:
        """Validate a SQLite database file (async).
        
        Checks if the file exists, is readable, and is a valid SQLite database.
        This operation runs in a separate thread to avoid blocking the event loop.
        
        Args:
            file_path (str): Path to the SQLite database file to validate.
                Can be an absolute or relative path.
    
        Returns:
            Dict[str, Any]: Validation result dictionary containing:
                - valid (bool): Whether the file is a valid SQLite database.
                - error (Optional[str]): Error message if validation failed.
                - file_size (Optional[int]): Size of the file in bytes.
                - version (Optional[str]): SQLite version if valid.
        
        Raises:
            FileNotFoundError: If the file does not exist.
            PermissionError: If the file cannot be read due to permissions.
        
        Note:
            This method is async but the actual validation runs in a thread.
            The async/await pattern prevents blocking the event loop.
        """
        return await asyncio.to_thread(
            self.operations.validate_database_file,
            file_path
        )

    async def get_all_table_schemas(
            self,
            connection_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """
        Get schemas for all tables in the database (async).
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection request.
    
        Returns:
            Dict[str, Any]: Dictionary mapping table names to their schemas.
        """
        return await asyncio.to_thread(
            self.operations.get_all_table_schemas,
            connection_request
        )

    async def setup_sqlite_connection(
            self,
            temp_file_path: str
    ) -> Tuple[Any, DatabaseConnectionRequest]:
        """
        Setup SQLite service and connection request (async).
        
        Args:
            temp_file_path (str): Path to temporary SQLite file.
    
        Returns:
            Tuple[Any, DatabaseConnectionRequest]: Tuple of (SQLiteService, DatabaseConnectionRequest).
            
        Raises:
            ValueError: If the SQLite file is invalid or validation fails
        """
        return await asyncio.to_thread(
            self.operations.setup_sqlite_connection,
            temp_file_path
        )

    async def execute_insert_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Tuple[int, int]:
        """Execute INSERT query on SQLite database (async).
        
        Executes an INSERT statement on the SQLite database. This operation
        runs in a separate thread to avoid blocking the event loop, allowing
        the server to handle other requests concurrently.
        
        Args:
            temp_file_path (str): Path to the SQLite database file where the
                INSERT will be executed. The file must exist and be writable.
            sql_query (str): The INSERT SQL query to execute. Must be a valid
                SQL INSERT statement. Example: "INSERT INTO users (name) VALUES ('John')".
    
        Returns:
            Tuple[int, int]: A tuple containing:
                - row_count (int): Number of rows inserted. Typically 1 for
                    single-row inserts, but can be more for bulk inserts.
                - execution_time_ms (int): Query execution time in milliseconds.
                    Includes connection time, query execution, and commit time.
        
        Raises:
            sqlite3.OperationalError: If the SQL query is invalid or the
                database schema doesn't match (e.g., table doesn't exist,
                column doesn't exist, constraint violation).
            sqlite3.IntegrityError: If the INSERT violates a constraint
                (e.g., UNIQUE, NOT NULL, FOREIGN KEY).
            FileNotFoundError: If the database file doesn't exist.
            PermissionError: If the database file is not writable.
        
        Note:
            The query is automatically committed after execution. If you need
            transaction control, use the synchronous SQLiteOperationsService
            directly.
        """
        return await asyncio.to_thread(
            self.operations.execute_insert_query,
            temp_file_path,
            sql_query
        )

    async def execute_update_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Tuple[int, int, int]:
        """
        Execute UPDATE query on SQLite database (async).
        
        Args:
            temp_file_path (str): Path to SQLite database file.
            sql_query (str): UPDATE SQL query.
    
        Returns:
            Tuple[int, int, int]: Tuple of (row_count, execution_time_ms, matching_rows_before_update).
        """
        return await asyncio.to_thread(
            self.operations.execute_update_query,
            temp_file_path,
            sql_query
        )

    async def execute_select_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Tuple[List[Dict], List[str], int]:
        """
        Execute SELECT query on SQLite database (async).
        
        Args:
            temp_file_path (str): Path to SQLite database file.
            sql_query (str): SELECT SQL query.
    
        Returns:
            Tuple[List[Dict], List[str], int]: Tuple of (results, columns, row_count).
        """
        return await asyncio.to_thread(
            self.operations.execute_select_query,
            temp_file_path,
            sql_query
        )

    async def get_table_data_paginated(
            self,
            connection_request: DatabaseConnectionRequest,
            table_name: str,
            limit: int,
            offset: int
    ) -> Tuple[List[Dict], int]:
        """
        Get paginated table data (async).
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection request.
            table_name (str): Table name.
            limit (int): Number of rows to fetch.
            offset (int): Number of rows to skip.
    
        Returns:
            Tuple[List[Dict], int]: Tuple of (table_data, total_count).
        """
        return await asyncio.to_thread(
            self.operations.get_table_data_paginated,
            connection_request,
            table_name,
            limit,
            offset
        )

    async def generate_sql_with_validation(
            self,
            question: str,
            all_schemas: Dict
    ) -> Optional[str]:
        """
        Generate SQL from question with validation (async).
        
        Args:
            question (str): Natural language question.
            all_schemas (Dict[str, Any]): All table schemas.
    
        Returns:
            Optional[str]: Generated SQL query or None.
        """
        return await asyncio.to_thread(
            self.operations.generate_sql_with_validation,
            question,
            all_schemas
        )


__all__ = ['AsyncSQLiteOperations']
