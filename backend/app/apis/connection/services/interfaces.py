"""
Service Interfaces (Protocols)

Defines abstract interfaces for database operations using Python's Protocol
for structural subtyping. This enables polymorphism and makes the codebase
extensible to support multiple database types without changing endpoint logic.
"""

from typing import Protocol, Dict, Any, List, Tuple, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest


class QueryExecutor(Protocol):
    """Protocol for query execution services.
    
    Any class implementing this protocol can execute SQL queries
    on a database, regardless of the underlying database type.
    This enables polymorphism and allows swapping database implementations
    without changing endpoint code.
    
    Example:
        A PostgreSQL service can implement this protocol to provide
        the same interface as SQLite, allowing endpoints to work
        with either database type transparently.
    """

    def execute_insert_query(self, file_path: str, sql_query: str) -> Tuple[int, int]:
        """Execute an INSERT query.
        
        Args:
            file_path (str): Path to database file or connection identifier.
                For SQLite, this is a file path. For network databases,
                this may be a connection string or identifier.
            sql_query (str): INSERT SQL query to execute. Must be a valid
                INSERT statement for the target database.
        
        Returns:
            Tuple[int, int]: A tuple containing:
                - row_count (int): Number of rows inserted.
                - execution_time_ms (int): Query execution time in milliseconds.
        
        Raises:
            DatabaseError: If the query execution fails or the database
                connection is invalid.
        """
        ...

    def execute_update_query(self, file_path: str, sql_query: str) -> Tuple[int, int, int]:
        """Execute an UPDATE query.
        
        Args:
            file_path (str): Path to database file or connection identifier.
                For SQLite, this is a file path. For network databases,
                this may be a connection string or identifier.
            sql_query (str): UPDATE SQL query to execute. Must be a valid
                UPDATE statement for the target database.
        
        Returns:
            Tuple[int, int, int]: A tuple containing:
                - row_count (int): Number of rows updated.
                - execution_time_ms (int): Query execution time in milliseconds.
                - matching_rows_before (int): Number of rows that matched
                    the WHERE clause before the update. Returns -1 if
                    WHERE clause is missing or cannot be determined.
        
        Raises:
            DatabaseError: If the query execution fails or the database
                connection is invalid.
        """
        ...

    def execute_select_query(
            self,
            file_path: str,
            sql_query: str
    ) -> Tuple[List[Dict], List[str], int]:
        """Execute a SELECT query.
        
        Args:
            file_path (str): Path to database file or connection identifier.
                For SQLite, this is a file path. For network databases,
                this may be a connection string or identifier.
            sql_query (str): SELECT SQL query to execute. Must be a valid
                SELECT statement for the target database.
        
        Returns:
            Tuple[List[Dict], List[str], int]: A tuple containing:
                - results (List[Dict]): List of result rows, where each row
                    is a dictionary mapping column names to values.
                - columns (List[str]): List of column names in the result set.
                - row_count (int): Total number of rows returned.
        
        Raises:
            DatabaseError: If the query execution fails or the database
                connection is invalid.
        """
        ...


class SchemaProvider(Protocol):
    """Protocol for schema retrieval services.
    
    Any class implementing this protocol can provide database schema
    information, regardless of the underlying database type. This enables
    unified schema access across different database implementations.
    
    Example:
        Both SQLite and PostgreSQL services can implement this protocol
        to provide schema information in a consistent format, allowing
        query generation to work with any database type.
    """

    def get_all_table_schemas(
            self,
            connection_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Get schemas for all tables in the database.
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection
                request containing connection parameters (host, port, credentials, etc.).
                The implementation should use these parameters to establish
                a connection and retrieve schema information.
        
        Returns:
            Dict[str, Any]: Dictionary mapping table names to their schemas.
                Each table's schema should be a list of column definitions,
                where each column definition is a dictionary containing
                column metadata (name, type, constraints, etc.).
        
        Raises:
            DatabaseConnectionException: If the connection fails or the
                database is unreachable.
            ValueError: If the connection request is invalid or missing
                required parameters.
        """
        ...


class QueryResponseBuilder(Protocol):
    """Protocol for building query response objects.
    
    Any class implementing this protocol can build standardized response
    objects for query execution results. This ensures consistent response
    formatting across different database types and query types.
    
    The protocol handles both safe queries (SELECT) and unsafe queries
    (DELETE, INSERT, UPDATE) with appropriate safety checks and warnings.
    """

    async def get_schema_cached(
            self,
            connection_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Get schema from cache or fetch if cache miss.
        
        This method implements a cache-aside pattern: it first checks
        the cache for the schema, and if not found, fetches it from
        the database and stores it in the cache for future use.
        
        Args:
            connection_request (DatabaseConnectionRequest): Database connection
                request containing connection parameters. Used as the cache key
                to identify the schema for a specific database connection.
        
        Returns:
            Dict[str, Any]: Dictionary containing schema information with
                a 'tables' key. The 'tables' key maps to a dictionary where
                keys are table names and values are table schema definitions.
        
        Raises:
            DatabaseConnectionException: If the database connection fails
                when fetching schema on cache miss.
        """
        ...

    def handle_unsafe_query(
            self,
            query_upper: str,
            generated_sql: str,
            question: str,
            connection_request: DatabaseConnectionRequest,
            schema_for_analysis: Dict,
            filename: str,
            content: bytes,
            start_time: float
    ) -> Optional[Any]:
        """Handle unsafe queries (DELETE, INSERT, UPDATE).
        
        This method analyzes unsafe queries and generates appropriate responses
        with safety warnings and impact analysis. Unsafe queries are typically
        blocked from automatic execution and require manual confirmation.
        
        Args:
            query_upper (str): Uppercase SQL query string. Used for case-insensitive
                query type detection (DELETE, INSERT, UPDATE).
            generated_sql (str): The generated SQL query in its original case.
                This is the actual query that would be executed.
            question (str): The original natural language question from the user.
                Used for context in error messages and responses.
            connection_request (DatabaseConnectionRequest): Database connection
                request containing connection parameters. Used for impact analysis.
            schema_for_analysis (Dict): Database schema dictionary used to analyze
                the potential impact of the query. Should contain table and column
                information.
            filename (str): Name of the database file (for SQLite) or database
                identifier. Used in response metadata.
            content (bytes): File content bytes (for SQLite). Used to calculate
                file size in responses.
            start_time (float): Timestamp when query processing started (from
                time.time()). Used to calculate execution time.
        
        Returns:
            Optional[Any]: A DetailedResponse object if an unsafe query is detected
                (DELETE, INSERT, or UPDATE), containing safety warnings and impact
                analysis. Returns None if the query is safe (e.g., SELECT) or
                cannot be classified.
        
        Note:
            This method does not execute the query. It only analyzes and generates
            a response indicating that the query would be blocked for safety.
        """
        ...

    def execute_safe_query(
            self,
            generated_sql: str,
            temp_file_path: str,
            question: str,
            filename: str,
            content: bytes,
            start_time: float,
            schema_for_analysis: Optional[Dict] = None
    ) -> Any:
        """Execute safe queries (SELECT, etc.).
        
        This method executes queries that are considered safe (typically SELECT
        statements) and returns the results. It also performs schema validation
        if a schema is provided, to catch errors before execution.
        
        Args:
            generated_sql (str): The SQL query to execute. Should be a safe query
                like SELECT. The query is validated against the schema if provided.
            temp_file_path (str): Path to the temporary database file (for SQLite)
                or connection identifier. The query will be executed against this
                database.
            question (str): The original natural language question from the user.
                Used for context in responses and error messages.
            filename (str): Name of the database file or identifier. Used in
                response metadata.
            content (bytes): File content bytes (for SQLite). Used to calculate
                file size in responses.
            start_time (float): Timestamp when query processing started (from
                time.time()). Used to calculate total execution time.
            schema_for_analysis (Optional[Dict]): Optional database schema dictionary
                used to validate the query before execution. If provided, the query
                is checked against the schema to ensure tables and columns exist.
                Defaults to None, in which case validation is skipped.
        
        Returns:
            Any: A DetailedResponse object containing:
                - success (bool): Whether the query executed successfully.
                - message (str): Human-readable message about the execution.
                - data (Dict): Query results, execution time, and metadata.
                - error_code (Optional[str]): Error code if execution failed.
                - details (Optional[Dict]): Additional error details if failed.
        
        Raises:
            DatabaseError: If the query execution fails due to database errors
                (e.g., syntax errors, missing tables/columns).
            ValidationError: If schema validation fails and the query references
                invalid tables or columns.
        """
        ...


__all__ = [
    'QueryExecutor',
    'SchemaProvider',
    'QueryResponseBuilder',
]
