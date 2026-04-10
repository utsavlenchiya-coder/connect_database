"""
Query Service

Main entry point for query execution. Uses the Factory Pattern to dispatch
queries to the appropriate database-specific executor.

This service runs database operations in a thread pool to prevent blocking
the FastAPI event loop, ensuring the API remains responsive during long-running queries.
"""

import asyncio
from typing import List, Dict, Any, Tuple

from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_executor.services.executors.base import BaseExecutor, ExecutorError
from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
from app.apis.query_executor.services.executors.mysql import MySQLExecutor
from app.apis.query_executor.services.executors.neo4j import Neo4jExecutor
from app.apis.query_executor.services.executors.postgres import PostgresExecutor
from app.apis.query_executor.services.executors.sqlite import SQLiteExecutor
from app.core.constants import ERROR_QUERY_EXECUTION_ERROR
from app.core.exceptions import DatabaseConnectionException


class QueryService:
    """
    Main service for executing queries across different database types.
    
    Uses the Factory Pattern to select the appropriate executor based on
    the database type in the request.
    """

    def __init__(self):
        """Initialize the query service with executor registry."""
        self._executors: Dict[DatabaseType, BaseExecutor] = {
            DatabaseType.POSTGRESQL: PostgresExecutor(),
            DatabaseType.MYSQL: MySQLExecutor(),
            DatabaseType.SQLITE: SQLiteExecutor(),
            DatabaseType.NEO4J: Neo4jExecutor(),
            DatabaseType.ELASTICSEARCH: ElasticsearchExecutor(),
        }

    async def execute_query(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute a query on the specified database asynchronously.
        
        For async executors (Elasticsearch), calls execute() directly with await.
        For sync executors (MySQL, PostgreSQL, etc.), runs in thread pool to prevent blocking.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): SQL query to execute.
            limit: int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
            dry_run (bool): If True, execute in sandbox mode without committing changes.
            
        Returns:
            Tuple containing:
                - List of rows as dictionaries
                - List of column names
                - Total row count
                
        Raises:
            DatabaseConnectionException: If query execution fails
            ExecutorError: If query violates safety restrictions
        """
        database_type = request.database_type

        # Get the appropriate executor
        executor = self._executors.get(database_type)
        if not executor:
            raise DatabaseConnectionException(
                f"Unsupported database type: {database_type}",
                "UNSUPPORTED_DATABASE",
                {"database_type": database_type}
            )

        effective_bypass_safety = bypass_safety_checks or dry_run

        try:
            # Check if executor.execute is async (coroutine function)
            if asyncio.iscoroutinefunction(executor.execute):
                # Direct async call for async executors (no thread pool needed)
                result = await executor.execute(
                    request=request,
                    sql_query=sql_query,
                    limit=limit,
                    bypass_safety_checks=effective_bypass_safety,
                    dry_run=dry_run
                )
            else:
                # Use thread pool for synchronous executors to prevent blocking
                try:
                    # Python 3.9+ - preferred method
                    result = await asyncio.to_thread(
                        self._execute_query_sync,
                        executor,
                        request,
                        sql_query,
                        limit,
                        effective_bypass_safety,
                        dry_run
                    )
                except AttributeError:
                    # Fallback for Python < 3.9
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(
                        None,
                        self._execute_query_sync,
                        executor,
                        request,
                        sql_query,
                        limit,
                        effective_bypass_safety,
                        dry_run
                    )
            return result
        except ExecutorError:
            raise
        except DatabaseConnectionException:
            raise
        except Exception as e:
            raise DatabaseConnectionException(
                f"Query execution failed: {str(e)}",
                ERROR_QUERY_EXECUTION_ERROR,
                {"error": str(e), "query": sql_query}
            )

    def _execute_query_sync(
            self,
            executor: BaseExecutor,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int,
            bypass_safety_checks: bool,
            dry_run: bool
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Synchronous wrapper for query execution.
        
        This method is called from the thread pool to execute the actual
        database operation. It's separated to allow proper async/await handling.
        
        Args:
            executor (BaseExecutor): The database-specific executor instance.
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): SQL query to execute.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
            dry_run (bool): If True, execute in sandbox mode without committing changes.
            
        Returns:
            Tuple containing (rows, columns, total_count).
            
        Raises:
            ExecutorError: If query violates safety restrictions.
            DatabaseConnectionException: If query execution fails.
        """
        # Execute the query using the appropriate executor
        return executor.execute(
            request=request,
            sql_query=sql_query,
            limit=limit,
            bypass_safety_checks=bypass_safety_checks,
            dry_run=dry_run
        )

    def execute_query_sync(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Synchronous version of execute_query for backward compatibility.
        
        This method should only be used when called from synchronous code.
        For async contexts, use execute_query() instead.
        
        Note: This runs the query directly in the current thread (no async overhead).
        Use this only when you're certain you're in a synchronous context.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): SQL query to execute.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
            dry_run (bool): If True, execute in sandbox mode without committing changes.
            
        Returns:
            Tuple containing (rows, columns, total_count).
            
        Raises:
            DatabaseConnectionException: If query execution fails
            ExecutorError: If query violates safety restrictions
        """
        database_type = request.database_type

        # Get the appropriate executor
        executor = self._executors.get(database_type)
        if not executor:
            raise DatabaseConnectionException(
                f"Unsupported database type: {database_type}",
                "UNSUPPORTED_DATABASE",
                {"database_type": database_type}
            )

        # Execute directly (synchronous - for backward compatibility)
        effective_bypass_safety = bypass_safety_checks or dry_run
        try:
            return self._execute_query_sync(
                executor,
                request,
                sql_query,
                limit,
                effective_bypass_safety,
                dry_run
            )
        except ExecutorError:
            raise
        except DatabaseConnectionException:
            raise
        except Exception as e:
            raise DatabaseConnectionException(
                f"Query execution failed: {str(e)}",
                ERROR_QUERY_EXECUTION_ERROR,
                {"error": str(e), "query": sql_query}
            )


# Singleton instance for backward compatibility
query_executor = QueryService()
