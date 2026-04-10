"""
SQLite Query Executor

SQLite-specific implementation of the query executor.
"""

import re
import sqlite3
from typing import List, Dict, Any, Tuple

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor.services.executors.base import BaseExecutor
from app.apis.query_executor.services.executors.sql import SQLUtils
from app.core.constants import (
    ERROR_SQLITE_ERROR_GENERIC
)
from app.core.exceptions import DatabaseConnectionException


class SQLiteExecutor(BaseExecutor):
    """
    SQLite-specific query executor.
    
    Supports SELECT and DDL operations for SQLite.
    """

    def execute(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute queries on SQLite, including SELECT and DDL operations.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): SQL query to execute.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (rows, columns, total_count).
        
        Raises:
            DatabaseConnectionException: If query execution fails.
        """
        # Validate query format
        SQLUtils.validate_query_format(sql_query)

        # Validate query type
        self._validate_supported_query(sql_query)

        conn = None
        try:
            conn = sqlite3.connect(request.host)
            cursor = conn.cursor()
            query_upper = sql_query.strip().upper()

            if query_upper.startswith('SELECT'):
                return self._handle_select(cursor, sql_query, limit)

            return self._handle_ddl(cursor, conn, sql_query)

        except sqlite3.Error as e:
            raise DatabaseConnectionException(
                ERROR_SQLITE_ERROR_GENERIC.format(error=str(e)),
                "SQLITE_ERROR",
                {"error": str(e), "query": sql_query}
            )
        finally:
            if conn:
                conn.close()

    def _validate_supported_query(self, sql_query: str):
        """
        Validate query is a supported SQLite operation and detect malformed SQL.
        
        Args:
            sql_query (str): SQL query to validate.
        
        Returns:
            None: Validates query, raises exception if validation fails.
        
        Raises:
            DatabaseConnectionException: If query is not SELECT or is malformed.
        """
        query_upper = sql_query.strip().upper()

        # Validate malformed queries
        SQLUtils.validate_malformed_query(sql_query)

        allowed_operations = ('SELECT', 'CREATE', 'DROP')

        if not query_upper.startswith(allowed_operations):
            raise DatabaseConnectionException(
                "Only SELECT, CREATE, and DROP queries are allowed for SQLite databases",
                "INVALID_QUERY_TYPE",
                {"query": sql_query}
            )

    def _handle_ddl(self, cursor, conn, sql_query: str) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """Handle SQLite DDL operations."""
        cursor.execute(sql_query)
        conn.commit()

        query_upper = sql_query.strip().upper()
        operation = query_upper.split()[0] if query_upper else "DDL"
        table_name = SQLUtils.extract_table_name(sql_query, operation)
        if table_name == "unknown_table":
            create_match = re.search(
                r'(?:CREATE|DROP)\s+TABLE(?:\s+IF\s+(?:NOT\s+)?EXISTS)?\s+([`"]?\w+[`"]?)',
                sql_query,
                re.IGNORECASE,
            )
            if create_match:
                table_name = create_match.group(1).strip('`"')

        result = [{
            'status': 'success',
            'message': f"{operation} executed successfully",
            'rows_affected': cursor.rowcount if cursor.rowcount != -1 else 0,
            'operation': operation,
            'table': table_name,
        }]

        return result, ['status', 'message', 'rows_affected', 'operation', 'table'], 1

    def _handle_select(self, cursor, sql_query: str, limit: int) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle SQLite SELECT operations.
        
        Args:
            cursor: SQLite database cursor.
            sql_query (str): SELECT SQL query to execute.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result rows, column names, total_count).
        """
        # Try to get total count
        total_count = 0
        try:
            count_query = SQLUtils.convert_to_count_query(sql_query)
            if count_query:
                cursor.execute(count_query)
                count_result = cursor.fetchone()
                total_count = count_result[0] if count_result else 0
        except Exception as e:
            self.logger.debug(f"Could not get total count: {str(e)}")

        # Add LIMIT if not present
        if 'LIMIT' not in sql_query.strip().upper():
            sql_query = f"{sql_query.rstrip(';')} LIMIT {limit}"

        cursor.execute(sql_query)
        rows = cursor.fetchall()

        # Get column names
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        unique_column_names = SQLUtils.generate_unique_column_names(column_names, sql_query)

        # Convert rows to dictionaries
        results = []
        for row in rows:
            row_dict = {
                unique_column_names[i]: str(value) if value is not None else None
                for i, value in enumerate(row)
            }
            results.append(row_dict)

        total_count = total_count or len(results)
        return results, unique_column_names, total_count
