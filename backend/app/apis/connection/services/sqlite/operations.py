"""
SQLite Operations Service

Handles all SQLite-specific database operations including:
- File validation and setup
- Connection management
- Schema operations
- Query execution

Implements QueryExecutor and SchemaProvider protocols for polymorphism.
"""

import logging
import re
import sqlite3
import time
from typing import Dict, Any, List, Tuple, Optional

from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.rule_based_query_generator import RuleBasedQueryGenerator
from app.core.constants import (
    ERROR_INVALID_SQLITE_FILE_DETAILED,
    ERROR_UNKNOWN_ERROR_DEFAULT,
    WARNING_UPDATE_NO_WHERE_CLAUSE,
    WARNING_CANNOT_CHECK_UPDATE_MATCH_COUNT,
)

logger = logging.getLogger(__name__)


class SQLiteOperationsService:
    """
    Service for SQLite-specific database operations.
    
    Implements:
    - QueryExecutor protocol (execute_insert_query, execute_update_query, execute_select_query)
    - SchemaProvider protocol (get_all_table_schemas)
    """

    def __init__(self, query_generator: Optional[RuleBasedQueryGenerator] = None):
        """
        Initialize SQLite operations service.
        
        Args:
            query_generator (Optional[RuleBasedQueryGenerator]): Optional query generator instance.
                If not provided, a new instance will be created.
        """
        self.sqlite_service = SQLiteService()
        self.logger = logger
        self.query_generator = query_generator or RuleBasedQueryGenerator()

    def validate_database_file(self, file_path: str) -> Dict[str, Any]:
        """
        Validate a SQLite database file.
        
        Args:
            file_path (str): Path to SQLite database file.
    
        Returns:
            Dict[str, Any]: Validation result dictionary.
        """
        return self.sqlite_service.validate_database_file(file_path)

    def get_all_table_schemas(self, connection_request: DatabaseConnectionRequest) -> Dict[str, Any]:
        """
        Get schemas for all tables in the database.
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection request.
    
        Returns:
            Dict[str, Any]: Dictionary mapping table names to their schemas.
        """
        tables = self.sqlite_service.get_tables(connection_request)
        all_schemas = {}

        for table in tables:
            try:
                schema = self.sqlite_service.get_table_schema(connection_request, table["name"])
                all_schemas[table["name"]] = schema
            except Exception as e:
                self.logger.warning(f"Failed to get schema for table {table['name']}: {e}")
                all_schemas[table["name"]] = []

        return all_schemas

    def setup_sqlite_connection(self, temp_file_path: str) -> Tuple[SQLiteService, DatabaseConnectionRequest]:
        """
        Setup SQLite service and connection request.
        
        Args:
            temp_file_path (str): Path to temporary SQLite file.
    
        Returns:
            Tuple[SQLiteService, DatabaseConnectionRequest]: Tuple of (SQLiteService, DatabaseConnectionRequest).
            
        Raises:
            ValueError: If the SQLite file is invalid or validation fails
        """
        # Validate file
        validation_result = self.sqlite_service.validate_database_file(temp_file_path)
        if not validation_result.get("valid", False):
            error_msg = validation_result.get('error', ERROR_UNKNOWN_ERROR_DEFAULT)
            raise ValueError(ERROR_INVALID_SQLITE_FILE_DETAILED.format(error=error_msg))

        connection_request = DatabaseConnectionRequest(
            database_type="sqlite",
            host=temp_file_path,
            port=0,
            username="",
            password="",
            database="",
            ssl=False,
            timeout=10
        )

        return self.sqlite_service, connection_request

    def execute_insert_query(self, temp_file_path: str, sql_query: str) -> Tuple[int, int]:
        """
        Execute INSERT query on SQLite database.
        
        Args:
            temp_file_path (str): Path to SQLite database file.
            sql_query (str): INSERT SQL query.
    
        Returns:
            Tuple[int, int]: Tuple of (row_count, execution_time_ms).
        """
        start_time = time.time()
        conn = sqlite3.connect(temp_file_path)
        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)
            conn.commit()
            row_count = cursor.rowcount
            execution_time = int((time.time() - start_time) * 1000)
            return row_count, execution_time
        finally:
            conn.close()

    def execute_update_query(self, temp_file_path: str, sql_query: str) -> Tuple[int, int, int]:
        """
        Execute UPDATE query on SQLite database.
        
        Args:
            temp_file_path (str): Path to SQLite database file.
            sql_query (str): UPDATE SQL query.
    
        Returns:
            Tuple[int, int, int]: Tuple of (row_count, execution_time_ms, matching_rows_before_update).
        """
        start_time = time.time()
        conn = sqlite3.connect(temp_file_path)
        try:
            cursor = conn.cursor()

            # Check how many rows will be affected BEFORE executing
            matching_rows_before = self._check_update_match_count(cursor, sql_query)

            # Execute the UPDATE
            cursor.execute(sql_query)
            conn.commit()
            row_count = cursor.rowcount
            execution_time = int((time.time() - start_time) * 1000)
            return row_count, execution_time, matching_rows_before
        finally:
            conn.close()

    def _check_update_match_count(self, cursor, update_query: str) -> int:
        """
        Check how many rows match the WHERE clause before UPDATE.
        
        Args:
            cursor (sqlite3.Cursor): Database cursor.
            update_query (str): UPDATE SQL query.
    
        Returns:
            int: Number of matching rows (-1 if no WHERE clause).
        """
        try:
            # Extract table name and WHERE clause from UPDATE query
            # Pattern: UPDATE table_name SET ... WHERE ...
            match = re.match(
                r'UPDATE\s+(\w+)\s+SET\s+.+?\s+WHERE\s+(.+)',
                update_query.strip(),
                re.IGNORECASE | re.DOTALL
            )

            if not match:
                # No WHERE clause - will update all rows
                self.logger.warning(WARNING_UPDATE_NO_WHERE_CLAUSE)
                return -1  # Special value indicating "all rows"

            table_name = match.group(1)
            where_clause = match.group(2)

            # Create SELECT COUNT query to check matching rows
            count_query = f"SELECT COUNT(*) FROM {table_name} WHERE {where_clause}"
            cursor.execute(count_query)
            result = cursor.fetchone()
            return result[0] if result else 0

        except Exception as e:
            self.logger.warning(WARNING_CANNOT_CHECK_UPDATE_MATCH_COUNT.format(error=str(e)))
            return -1  # Return -1 if we can't determine

    def execute_select_query(
            self,
            temp_file_path: str,
            sql_query: str
    ) -> Tuple[List[Dict], List[str], int]:
        """
        Execute SELECT query on SQLite database.
        
        Args:
            temp_file_path (str): Path to SQLite database file.
            sql_query (str): SELECT SQL query.
    
        Returns:
            Tuple[List[Dict], List[str], int]: Tuple of (results, columns, row_count).
        """
        conn = sqlite3.connect(temp_file_path)
        conn.row_factory = sqlite3.Row

        try:
            cursor = conn.cursor()
            cursor.execute(sql_query)

            if sql_query.strip().upper().startswith('SELECT'):
                results = [dict(row) for row in cursor.fetchall()]
                row_count = len(results)
                columns = list(results[0].keys()) if results else []
            else:
                results = []
                row_count = cursor.rowcount
                columns = []

            conn.commit()
            return results, columns, row_count
        finally:
            conn.close()

    def get_table_data_paginated(
            self,
            connection_request: DatabaseConnectionRequest,
            table_name: str,
            limit: int,
            offset: int
    ) -> Tuple[List[Dict], int]:
        """
        Get paginated table data.
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection request.
            table_name (str): Table name.
            limit (int): Number of rows to fetch.
            offset (int): Number of rows to skip.
    
        Returns:
            Tuple[List[Dict], int]: Tuple of (table_data, total_count).
        """
        return self.sqlite_service.get_table_data(
            connection_request, table_name, limit, offset
        )

    def generate_sql_with_validation(
            self,
            question: str,
            all_schemas: Dict
    ) -> Optional[str]:
        """
        Generate SQL from question with validation.
        
        Args:
            question (str): Natural language question.
            all_schemas (Dict[str, Any]): All table schemas.
    
        Returns:
            Optional[str]: Generated SQL query or None.
        """
        tables = list(all_schemas.keys())
        table_dicts = [{"name": name} for name in tables]

        generated_sql = self.query_generator.generate_sql_from_question(
            question=question,
            schemas=all_schemas,
            tables=table_dicts
        )

        return generated_sql


__all__ = ['SQLiteOperationsService']
