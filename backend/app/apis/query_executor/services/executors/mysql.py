"""
MySQL Query Executor

MySQL-specific implementation of the query executor.
"""

from typing import List, Dict, Any, Tuple

import asyncmy
from asyncmy.errors import MySQLError
from app.apis.connection.drivers.mysql import MySQLService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor.services.executors.base import BaseExecutor
from app.apis.query_executor.services.executors.sql import SQLUtils
from app.core.constants import (
    ERROR_MYSQL_ERROR_GENERIC,
    ERROR_MYSQL_INSERT_ERROR,
    ERROR_MYSQL_UPDATE_ERROR,
    SUCCESS_INSERTED_ROWS,
    SUCCESS_UPDATED_ROWS,
    WARNING_ERROR_CLOSING_MYSQL_CURSOR,
    WARNING_ERROR_CLOSING_MYSQL_CONNECTION
)
from app.core.connection_pool import get_connection_pool_manager
from app.core.exceptions import DatabaseConnectionException


class MySQLExecutor(BaseExecutor):
    """
    MySQL-specific query executor.
    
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
        Execute queries on MySQL with support for SELECT, INSERT, UPDATE,
        and DDL operations.
        """
        # Validate query format
        SQLUtils.validate_query_format(sql_query)

        conn = None
        try:
            # Connection config - use MySQL service to get proper config with SSL support
            mysql_service = MySQLService()
            config = mysql_service.create_connection_config(request)
            config['autocommit'] = not dry_run
            
            # Remove keys that might confuse asyncmy if passed directly but not supported
            # (though our config creation is clean now, just careful)

            # Use connection pool manager
            pool_manager = get_connection_pool_manager()

            # Acquire connection from pool
            async with pool_manager.async_get_connection("mysql", config) as conn:
                async with conn.cursor() as cursor:
                    query_upper = sql_query.strip().upper()

                    # Handle INSERT operations
                    if query_upper.startswith('INSERT'):
                        return await self._handle_insert(cursor, conn, sql_query, dry_run)

                    # Handle UPDATE operations
                    if query_upper.startswith('UPDATE'):
                        return await self._handle_update(cursor, conn, sql_query, dry_run)

                    # Handle DELETE operations
                    if query_upper.startswith('DELETE'):
                        return await self._handle_delete(cursor, conn, sql_query, dry_run)

                    # Handle SELECT operations
                    if query_upper.startswith('SELECT'):
                        return await self._handle_select(cursor, sql_query, limit)

                    # Handle CREATE/DROP operations
                    if query_upper.startswith(('CREATE', 'DROP')):
                        return await self._handle_ddl(cursor, conn, sql_query, dry_run)

                    raise DatabaseConnectionException(
                        f"Unsupported query type: {query_upper.split()[0]}",
                        "INVALID_QUERY_TYPE",
                        {"query": sql_query}
                    )

        except MySQLError as e:
            raise DatabaseConnectionException(
                ERROR_MYSQL_ERROR_GENERIC.format(error=str(e)),
                "MYSQL_ERROR",
                {"error": str(e), "query": sql_query}
            )
        finally:
            if conn and not hasattr(conn, '_pool'): # Only close if it's NOT from a pool (fallback safety, though we always use pool now)
                 try:
                     # If we are using pool context manager, we shouldn't manually close, 
                     # but 'conn' variable scope is inside try... 
                     # Actually, with async with pool_manager... as conn: context, 
                     # the connection is returned to pool automatically on exit.
                     # However, 'conn' will be available here? 
                     # Wait, 'conn' is defined inside try block. 
                     # If we use `async with ... as conn`, conn is local to that block usually?
                     # No, in Python variables leak. But if exception happens BEFORE `as conn`, conn is None.
                     pass
                 except Exception as e:
                     self.logger.warning(WARNING_ERROR_CLOSING_MYSQL_CONNECTION.format(error=e))

    async def _handle_insert(self, cursor, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle MySQL INSERT operations.
        """
        try:
            # Extract table name for logging
            table_name = SQLUtils.extract_table_name(sql_query, "INSERT")

            # Execute INSERT
            await cursor.execute(sql_query)

            # Get affected row count
            affected_rows = cursor.rowcount

            await self._finalize_write(conn, dry_run)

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

        except MySQLError as e:
            raise DatabaseConnectionException(
                ERROR_MYSQL_INSERT_ERROR.format(error=str(e)),
                "MYSQL_INSERT_ERROR",
                {"error": str(e), "query": sql_query}
            )

    async def _handle_update(self, cursor, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle MySQL UPDATE operations.
        """
        try:
            # Extract table name for logging
            table_name = SQLUtils.extract_table_name(sql_query, "UPDATE")

            # Execute UPDATE
            await cursor.execute(sql_query)

            # Get affected row count
            affected_rows = cursor.rowcount

            await self._finalize_write(conn, dry_run)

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

        except MySQLError as e:
            raise DatabaseConnectionException(
                ERROR_MYSQL_UPDATE_ERROR.format(error=str(e)),
                "MYSQL_UPDATE_ERROR",
                {"error": str(e), "query": sql_query}
            )

    async def _handle_delete(self, cursor, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """Handle MySQL DELETE operations."""
        try:
            table_name = SQLUtils.extract_table_name(sql_query, "DELETE")
            await cursor.execute(sql_query)
            affected_rows = cursor.rowcount
            await self._finalize_write(conn, dry_run)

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
        except MySQLError as e:
            raise DatabaseConnectionException(
                f"MySQL DELETE failed: {str(e)}",
                "MYSQL_DELETE_ERROR",
                {"error": str(e), "query": sql_query}
            )

    async def _handle_select(self, cursor, sql_query: str, limit: int) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Handle MySQL SELECT operations.
        """
        # Try to get total count
        total_count = 0
        try:
            count_query = SQLUtils.convert_to_count_query(sql_query)
            if count_query:
                await cursor.execute(count_query)
                count_result = await cursor.fetchone()
                total_count = count_result[0] if count_result else 0
                # asyncmy default cursor doesn't need consumption logic like buffered cursor, 
                # but good to clean up if needed. fetchone is mostly fine.
        except Exception as e:
            self.logger.debug(f"Could not get total count: {str(e)}")

        # Add LIMIT if not present
        if 'LIMIT' not in sql_query.strip().upper():
            sql_query = f"{sql_query.rstrip(';')} LIMIT {limit}"

        await cursor.execute(sql_query)
        rows = await cursor.fetchall()

        # Get column names and ensure duplicates remain accessible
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

    async def _handle_ddl(self, cursor, conn, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """Handle MySQL DDL operations."""
        query_upper = sql_query.strip().upper()
        operation = query_upper.split()[0] if query_upper else "DDL"

        await cursor.execute(sql_query)
        await self._finalize_write(conn, dry_run)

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

    async def _finalize_write(self, conn, dry_run: bool) -> None:
        """Commit or roll back a MySQL write depending on sandbox mode."""
        if dry_run:
            await conn.rollback()
        else:
            await conn.commit()
