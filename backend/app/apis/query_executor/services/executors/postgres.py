"""
PostgreSQL Query Executor

PostgreSQL-specific implementation of the query executor.
"""

from typing import List, Dict, Any, Tuple

import asyncpg
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor.services.executors.base import BaseExecutor, ExecutorError
from app.apis.query_executor.services.executors.sql import SQLUtils
from app.core.constants import (
    ERROR_POSTGRESQL_ERROR_GENERIC,
    ERROR_POSTGRESQL_INSERT_ERROR,
    ERROR_POSTGRESQL_INSERT_ERROR,
    ERROR_POSTGRESQL_UPDATE_ERROR,
    SUCCESS_INSERTED_ROWS,
    SUCCESS_UPDATED_ROWS
)
from app.core.connection_pool import get_connection_pool_manager
from app.core.exceptions import DatabaseConnectionException


class PostgresExecutor(BaseExecutor):
    """
    PostgreSQL-specific query executor.
    
    Supports SELECT, INSERT, UPDATE, and DDL operations with comprehensive
    safety checks and validation.
    """

    async def execute(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute query on PostgreSQL with support for SELECT, INSERT, UPDATE,
        and DDL operations.
        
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

        try:
            pool_manager = get_connection_pool_manager()
            
            # Prepare parameters for pool
            ssl_mode = "require" if request.ssl else "prefer"
            params = {
                "host": request.host,
                "port": request.port,
                "user": request.username,
                "password": request.password,
                "database": request.database,
                "timeout": request.timeout or 10,
                "ssl": ssl_mode
            }

            async with pool_manager.async_get_connection("postgresql", params) as conn:
                # Validate malformed queries
                SQLUtils.validate_malformed_query(sql_query)

                query_upper = sql_query.strip().upper()

                # Handle INSERT operations
                if query_upper.startswith('INSERT'):
                    return await self._handle_insert(conn, sql_query, dry_run)

                # Handle SELECT operations
                if query_upper.startswith('SELECT'):
                    return await self._handle_select(conn, sql_query, limit)

                # Handle UPDATE operations
                if query_upper.startswith('UPDATE'):
                    return await self._handle_update(conn, sql_query, dry_run)

                # Handle DELETE operations
                if query_upper.startswith('DELETE'):
                    return await self._handle_delete(conn, sql_query, dry_run)

                # Handle CREATE/DROP operations
                if query_upper.startswith(('CREATE', 'DROP')):
                    return await self._handle_ddl(conn, sql_query, dry_run)

                raise DatabaseConnectionException(
                    f"Unsupported query type: {query_upper.split()[0]}",
                    "INVALID_QUERY_TYPE",
                    {"query": sql_query}
                )

        except asyncpg.PostgresError as e:
            raise DatabaseConnectionException(
                ERROR_POSTGRESQL_ERROR_GENERIC.format(error=str(e)),
                "POSTGRESQL_ERROR",
                {"error": str(e), "query": sql_query}
            )



    async def _handle_insert(self, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle PostgreSQL INSERT operations.
        
        Args:
            conn: PostgreSQL database connection.
            sql_query (str): INSERT SQL query to execute.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result rows, column names, row count).
        
        Raises:
            ExecutorError: If INSERT operation fails.
        """
        try:
            # Extract table name for logging
            table_name = SQLUtils.extract_table_name(sql_query, "INSERT")

            result_status = await self._execute_write_query(conn, sql_query, dry_run)
            # Extract affected rows from status string (e.g., "INSERT 0 5" means 5 rows)
            affected_rows = int(result_status.split()[-1]) if result_status else 0

            # Return success result
            result = [{
                'status': 'success',
                'message': (
                    f"Dry run preview successful. Would insert {affected_rows} rows into {table_name}."
                    if dry_run else
                    SUCCESS_INSERTED_ROWS.format(affected_rows=affected_rows, table_name=table_name)
                ),
                'rows_affected': affected_rows,
                'operation': 'INSERT',
                'table': table_name
            }]

            return result, ['status', 'message', 'rows_affected', 'operation', 'table'], 1

        except asyncpg.PostgresError as e:
            raise ExecutorError(ERROR_POSTGRESQL_INSERT_ERROR.format(error=str(e)))

    async def _handle_update(self, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle PostgreSQL UPDATE operations.
        
        Args:
            conn: PostgreSQL database connection.
            sql_query (str): UPDATE SQL query to execute.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result rows, column names, row count).
        
        Raises:
            ExecutorError: If UPDATE operation fails.
        """
        try:
            # Extract table name for logging
            table_name = SQLUtils.extract_table_name(sql_query, "UPDATE")

            result_status = await self._execute_write_query(conn, sql_query, dry_run)
            # Extract affected rows from status string (e.g., "UPDATE 5" means 5 rows)
            affected_rows = int(result_status.split()[-1]) if result_status else 0

            # Return success result
            result = [{
                'status': 'success',
                'message': (
                    f"Dry run preview successful. Would update {affected_rows} rows in {table_name}."
                    if dry_run else
                    SUCCESS_UPDATED_ROWS.format(affected_rows=affected_rows, table_name=table_name)
                ),
                'rows_affected': affected_rows,
                'operation': 'UPDATE',
                'table': table_name
            }]

            return result, ['status', 'message', 'rows_affected', 'operation', 'table'], 1

        except asyncpg.PostgresError as e:
            raise ExecutorError(ERROR_POSTGRESQL_UPDATE_ERROR.format(error=str(e)))

    async def _handle_delete(self, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """Handle PostgreSQL DELETE operations."""
        try:
            table_name = SQLUtils.extract_table_name(sql_query, "DELETE")
            result_status = await self._execute_write_query(conn, sql_query, dry_run)
            affected_rows = int(result_status.split()[-1]) if result_status else 0

            result = [{
                'status': 'success',
                'message': (
                    f"Dry run preview successful. Would delete {affected_rows} rows from {table_name}."
                    if dry_run else
                    f"Deleted {affected_rows} rows from {table_name}"
                ),
                'rows_affected': affected_rows,
                'operation': 'DELETE',
                'table': table_name
            }]

            return result, ['status', 'message', 'rows_affected', 'operation', 'table'], 1
        except asyncpg.PostgresError as e:
            raise ExecutorError(f"PostgreSQL DELETE failed: {str(e)}")

    async def _handle_select(self, conn, sql_query: str, limit: int) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle PostgreSQL SELECT operations.
        
        Args:
            conn: PostgreSQL database connection.
            sql_query (str): SELECT SQL query to execute.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result rows, column names, total_count).
        """
        # Try to get total count from original query (without LIMIT)
        total_count = 0
        try:
            count_query = SQLUtils.convert_to_count_query(sql_query)
            if count_query:
                total_count = await conn.fetchval(count_query)
                total_count = total_count if total_count else 0
        except Exception as e:
            self.logger.debug(f"Could not get total count: {str(e)}")
            total_count = 0

        # Add LIMIT if not present
        query_upper = sql_query.strip().upper()
        if 'LIMIT' not in query_upper:
            sql_query = f"{sql_query.rstrip(';')} LIMIT {limit}"

        rows = await conn.fetch(sql_query)

        # Get column names from first row (asyncpg.Record has keys())
        if rows:
            column_names = list(rows[0].keys())
            unique_column_names = SQLUtils.generate_unique_column_names(column_names, sql_query)
        else:
            column_names = []
            unique_column_names = []

        # Convert rows to dictionaries preserving duplicate column values
        results = []
        for row in rows:
            row_dict = {}
            for i, key in enumerate(unique_column_names):
                value = row[column_names[i]] if i < len(column_names) else None
                row_dict[key] = str(value) if value is not None else None
            results.append(row_dict)

        # If we couldn't get the count, use the length of results
        if total_count == 0:
            total_count = len(results)

        return results, unique_column_names, total_count

    async def _handle_ddl(self, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """Handle PostgreSQL DDL operations."""
        query_upper = sql_query.strip().upper()
        operation = query_upper.split()[0] if query_upper else "DDL"
        await self._execute_write_query(conn, sql_query, dry_run)

        result = [{
            'status': 'success',
            'message': (
                f"Dry run preview successful. {operation} was tested without committing changes."
                if dry_run else
                f'{operation} executed successfully'
            ),
            'rows_affected': 0,
            'operation': operation,
            'table': SQLUtils.extract_table_name(sql_query, operation),
        }]

        return result, ['status', 'message', 'rows_affected', 'operation', 'table'], 1

    async def _execute_write_query(self, conn, sql_query: str, dry_run: bool = False) -> str:
        """Execute a PostgreSQL write query, rolling back when sandbox mode is enabled."""
        if not dry_run:
            return await conn.execute(sql_query)

        transaction = conn.transaction()
        await transaction.start()
        try:
            result_status = await conn.execute(sql_query)
            await transaction.rollback()
            return result_status
        except Exception:
            await transaction.rollback()
            raise
