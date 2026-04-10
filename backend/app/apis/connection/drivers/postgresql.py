"""
PostgreSQL Database Service

This module provides PostgreSQL-specific database connection functionality
with comprehensive error handling and support for various PostgreSQL deployments
including cloud providers like Neon, Supabase, and traditional installations.
"""

import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional, Tuple, List

import asyncpg
from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.registry import register_driver
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType,
)
from app.core.constants import (
    ERROR_AUTHENTICATION_FAILED,
    ERROR_FAILED_TO_FETCH_TABLES,
    ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS,
    ERROR_FAILED_TO_FETCH_TABLE_DATA,
    ERROR_FAILED_TO_FETCH_TABLE_SCHEMA,
    ERROR_CONNECTION_REFUSED,
    ERROR_CONNECTION_TIMEOUT,
    SUCCESS_CONNECTED_POSTGRESQL,
    SUCCESS_CONNECTED_POSTGRESQL_CLOUD,
    ERROR_CLOSING_POSTGRESQL_CONNECTION,
    ERROR_CLOSING_CURSOR,
    ERROR_POSTGRESQL_ERROR,
    ERROR_FETCHING_TABLES_FROM_POSTGRESQL,
    ERROR_FETCHING_DATA_FROM_POSTGRESQL_TABLE,
    ERROR_FETCHING_SCHEMA_FROM_POSTGRESQL_TABLE,
    ERROR_POSTGRESQL_CONNECTION_FAILED,
    ERROR_BATCH_SCHEMA_FETCH_POSTGRESQL,
    ERROR_SSL_CONNECTION_ERROR,
    ERROR_SSL_CONNECTION_REQUIRED_CLOUD,
    ERROR_UNEXPECTED_ERROR
)
from app.core.exceptions import DatabaseConnectionException


@register_driver(DatabaseType.POSTGRESQL)
class PostgreSQLService(BaseDatabaseService):
    """
    PostgreSQL database connection service.
    
    Provides comprehensive PostgreSQL connection testing with support for:
    - Traditional PostgreSQL installations
    - Cloud PostgreSQL services (Neon, Supabase, AWS RDS, etc.)
    - SSL/TLS connections
    - Connection pooling and timeout handling
    - Detailed error reporting
    """

    # Default PostgreSQL connection parameters
    DEFAULT_HOST: str = ""
    DEFAULT_PORT: int = 5432
    DEFAULT_USER: str = ""
    DEFAULT_PASSWORD: str = ""
    DEFAULT_DBNAME: str = "postgres"

    def __init__(self, default_timeout: int = 5, use_connection_pool: bool = True):
        """Initialize PostgreSQL service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds.
                Optimized to 5 seconds for faster feedback. Used when no timeout
                is specified in connection requests.
            use_connection_pool (bool): Whether to use connection pooling for
                better performance and resource management. Defaults to True.
        """
        super().__init__(default_timeout)
        self.logger = logging.getLogger(__name__)
        self.use_connection_pool = use_connection_pool

        # Initialize connection pool manager if pooling is enabled
        if self.use_connection_pool:
            try:
                from app.core.connection_pool import get_connection_pool_manager
                self.pool_manager = get_connection_pool_manager()
            except Exception as e:
                self.logger.warning(
                    f"Failed to initialize connection pool manager: {e}. Falling back to direct connections.")
                self.use_connection_pool = False
                self.pool_manager = None
        else:
            self.pool_manager = None

    async def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
        """Test PostgreSQL connection with comprehensive error handling.
        
        Validates connection parameters, builds connection configuration, and
        executes a simple query to verify connectivity. Handles various PostgreSQL
        errors and provides detailed error messages.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                and SSL settings.
            
        Returns:
            DatabaseConnectionResponse: Connection test result containing:
                - success (bool): Whether connection was successful
                - status (ConnectionStatus): Connection status
                - message (str): Human-readable message
                - connection_info (Optional[DatabaseConnectionInfo]): Connection details
                - response_time_ms (Optional[float]): Connection response time
            
        Raises:
            DatabaseConnectionException: If connection fails or query execution
                fails. Errors are caught and returned as error responses.
        """
        start_time = time.time()

        try:
            # Validate request
            self._validate_request(request)
            self._log_connection_attempt(request)

            # Determine if SSL should be used
            ssl_enabled = self._determine_ssl_usage(request)

            # Build connection parameters
            conn_params = self._build_connection_params(request, ssl_enabled)

            # Execute connection test
            result = await self._execute_connection_test(conn_params, request)

            response_time_ms = self._measure_connection_time(start_time)
            message = self._create_success_message(request.host, result)

            self._log_connection_result(True, message, response_time_ms)

            return self._create_success_response(request, message, response_time_ms, ssl_enabled)

        except asyncpg.InvalidPasswordError as e:
            response_time_ms = self._measure_connection_time(start_time)
            error_info = {
                "message": ERROR_AUTHENTICATION_FAILED,
                "error_code": "AUTHENTICATION_FAILED",
                "details": {"error_type": "authentication", "host": request.host, "original_error": str(e)}
            }
            self._log_connection_result(False, error_info["message"], response_time_ms)
            return self._create_error_response(
                error_info["message"], error_info["error_code"], response_time_ms, error_info["details"]
            )

        except (asyncpg.ConnectionDoesNotExistError, asyncpg.CannotConnectNowError,
                asyncpg.ConnectionRejectionError, asyncpg.TooManyConnectionsError) as e:
            response_time_ms = self._measure_connection_time(start_time)
            error_info = self._parse_asyncpg_connection_error(e, request.host)
            self._log_connection_result(False, error_info["message"], response_time_ms)
            return self._create_error_response(
                error_info["message"], error_info["error_code"], response_time_ms, error_info["details"]
            )

        except asyncpg.PostgresError as e:
            response_time_ms = self._measure_connection_time(start_time)
            message = ERROR_POSTGRESQL_ERROR.format(error=str(e))
            self._log_connection_result(False, message, response_time_ms)
            return self._create_error_response(
                message, "POSTGRESQL_ERROR", response_time_ms,
                {"error_type": type(e).__name__, "error_message": str(e)}
            )

        except Exception as e:
            response_time_ms = self._measure_connection_time(start_time)
            message = ERROR_UNEXPECTED_ERROR.format(error=str(e))

            self._log_connection_result(False, message, response_time_ms)

            return self._create_error_response(
                message,
                "UNEXPECTED_ERROR",
                response_time_ms,
                {"error_type": type(e).__name__, "error_message": str(e)}
            )

    def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
        """Create PostgreSQL connection string with proper parameters.
        
        Generates a PostgreSQL connection string with SSL settings and
        keepalive optimizations for serverless databases (Neon, Supabase).
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                timeout, and SSL settings.
            
        Returns:
            str: PostgreSQL connection string in the format
                "key1=value1 key2=value2 ..." with all connection parameters.
                Includes keepalive settings for serverless databases.
        """
        # Base connection parameters with defaults
        conn_params = {
            'host': request.host or self.DEFAULT_HOST,
            'port': request.port if request.port > 0 else self.DEFAULT_PORT,
            'user': request.username or self.DEFAULT_USER,
            'password': request.password or self.DEFAULT_PASSWORD,  # NOSONAR - Required connection param
            'dbname': request.database or self.DEFAULT_DBNAME,
            'connect_timeout': request.timeout or self.default_timeout,
            'application_name': 'database_validator_api'
        }

        # Determine SSL settings
        ssl_enabled = self._determine_ssl_usage(request)
        if ssl_enabled:
            conn_params['sslmode'] = 'require'

        # PERFORMANCE OPTIMIZATION: For Neon.tech and other serverless databases
        # Add keepalive settings to reduce connection overhead
        if self.is_serverless_database(request.host):
            # Optimize for serverless PostgreSQL (Neon, Supabase, etc.)
            conn_params['keepalives'] = '1'  # Enable TCP keepalives
            conn_params['keepalives_idle'] = '30'  # Start keepalives after 30s idle
            conn_params['keepalives_interval'] = '10'  # Send keepalive every 10s
            conn_params['keepalives_count'] = '3'  # Max 3 keepalive packets
            # Use connection pooling mode for Neon pooler
            if '-pooler' in request.host:
                conn_params['sslmode'] = 'require'  # Pooler requires SSL

        # Convert to connection string format
        conn_string = " ".join([f"{k}={v}" for k, v in conn_params.items()])
        return conn_string

    def is_serverless_database(self, host: str) -> bool:
        """Check if the PostgreSQL instance is serverless/cloud-based.
        
        Detects cloud-based PostgreSQL services by checking the host address
        for known cloud provider indicators such as neon.tech, supabase.co,
        AWS RDS, Azure Database, etc.
        
        First checks if the host is local/private, then checks for specific
        cloud provider indicators. This prevents false positives from generic
        keywords and ensures local databases are correctly identified.
        
        Args:
            host (str): Database host address to check for cloud indicators.
            
        Returns:
            bool: True if the host appears to be a serverless/cloud PostgreSQL
                instance, False for traditional installations or local databases.
        """
        # First check if it's a local/private database
        if self.is_local_database(host):
            return False

        # Then check for specific cloud provider indicators
        # Removed generic keywords like 'cloud', 'serverless', 'aws.amazon.com',
        # 'azure.com', 'gcp.com' to prevent false positives
        serverless_indicators = [
            'neon.tech',
            'supabase.co',
            '.rds.amazonaws.com',  # AWS RDS PostgreSQL
            '.postgres.database.azure.com',  # Azure Database for PostgreSQL
            '.amazonaws.com',  # AWS services (more specific than aws.amazon.com)
            '.azure.com',  # Azure services (more specific than azure.com)
            '.googleapis.com'  # Google Cloud SQL (more specific than gcp.com)
        ]

        host_lower = host.lower()
        return any(indicator in host_lower for indicator in serverless_indicators)

    def _determine_ssl_usage(self, request: DatabaseConnectionRequest) -> bool:
        """Determine if SSL should be used for the connection.
        
        Auto-detects SSL requirements based on the host address. Cloud PostgreSQL
        services typically require SSL, while local installations may not.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                with host, port, and optional explicit SSL setting.
            
        Returns:
            bool: True if SSL should be used, False otherwise. Returns the
                explicit SSL setting if provided, otherwise auto-detects based
                on whether the host is a cloud service.
        """
        # If explicitly specified, use that value
        if request.ssl is not None:
            return request.ssl

        # Auto-detect based on host
        return self.is_serverless_database(request.host)

    def _create_error_dict(self, message: str, error_code: str, error_type: str, host: str, error: Exception,
                           **extra_details) -> Dict[str, Any]:
        """Helper to create error dictionary.
        
        Creates a standardized error dictionary structure for PostgreSQL errors
        with consistent fields and optional additional details.
        
        Args:
            message (str): Human-readable error message.
            error_code (str): Machine-readable error code identifier.
            error_type (str): Type/category of error (e.g., "authentication",
                "ssl_error", "timeout").
            host (str): Database host address where the error occurred.
            error (Exception): Original exception object for extracting error
                message and type information.
            **extra_details (Any): Additional error details to include in the details
                dictionary (e.g., provider, suggestion, timeout value).
            
        Returns:
            Dict[str, Any]: Error dictionary with structure containing:
                - message (str): Error message.
                - error_code (str): Error code.
                - details (Dict[str, Any]): Error details including error_type, host,
                    original_error, and any extra_details provided.
        """
        details = {
            "error_type": error_type,
            "host": host,
            "original_error": str(error)
        }
        details.update(extra_details)
        return {
            "message": message,
            "error_code": error_code,
            "details": details
        }

    def _check_authentication_error(self, error_str: str, error: Exception, host: str) -> Optional[Dict[str, Any]]:
        """Check for authentication errors.
        
        Detects PostgreSQL authentication failures by checking for password
        authentication error patterns in the error message.
        
        Args:
            error_str (str): Lowercase error message string for pattern matching.
            error (Exception): Original exception object for error details.
            host (str): Database host address where the error occurred.
            
        Returns:
            Optional[Dict[str, Any]]: Error dictionary with authentication error
                information if authentication error detected, None otherwise.
        """
        if 'password authentication failed' in error_str:
            return self._create_error_dict(
                ERROR_AUTHENTICATION_FAILED,
                "AUTHENTICATION_FAILED",
                "authentication",
                host,
                error
            )
        return None

    def _check_ssl_error(self, error_str: str, error: Exception, host: str) -> Optional[Dict[str, Any]]:
        """Check for SSL/TLS errors.
        
        Detects SSL/TLS related errors by checking for SSL-related keywords
        in the error message. Provides different messages for cloud vs. local
        databases.
        
        Args:
            error_str (str): Lowercase error message string for pattern matching.
            error (Exception): Original exception object for error details.
            host (str): Database host address where the error occurred.
            
        Returns:
            Optional[Dict[str, Any]]: Error dictionary with SSL error information
                if SSL error detected, None otherwise. Includes cloud_database
                flag for cloud services.
        """
        if any(ssl_error in error_str for ssl_error in ['ssl', 'tls', 'sslmode']):
            if self.is_serverless_database(host):
                return self._create_error_dict(
                    ERROR_SSL_CONNECTION_REQUIRED_CLOUD,
                    "SSL_REQUIRED",
                    "ssl_required",
                    host,
                    error,
                    cloud_database=True
                )
            return self._create_error_dict(
                ERROR_SSL_CONNECTION_ERROR,
                "SSL_ERROR",
                "ssl_error",
                host,
                error
            )
        return None

    def _check_common_errors(self, error_str: str, error: Exception, host: str) -> Optional[Dict[str, Any]]:
        """Check for common connection errors.
        
        Detects common PostgreSQL connection errors including timeouts, connection
        refused, database not found, and host unreachable errors.
        
        Args:
            error_str (str): Lowercase error message string for pattern matching.
            error (Exception): Original exception object for error details.
            host (str): Database host address where the error occurred.
            
        Returns:
            Optional[Dict[str, Any]]: Error dictionary with common error information
                if a common error pattern is detected, None otherwise.
        """
        error_checks = [
            ('timeout', ERROR_CONNECTION_TIMEOUT, "CONNECTION_TIMEOUT", "timeout"),
            ('connection refused', ERROR_CONNECTION_REFUSED, "CONNECTION_REFUSED", "connection_refused"),
        ]

        for keyword, message, error_code, error_type in error_checks:
            if keyword in error_str:
                return self._create_error_dict(message, error_code, error_type, host, error)

        if 'database' in error_str and ('does not exist' in error_str or 'not exist' in error_str):
            return self._create_error_dict(
                "Database not found - Database may not exist or access denied",
                "DATABASE_NOT_FOUND",
                "database_not_found",
                host,
                error
            )

        if 'host' in error_str and ('not known' in error_str or 'unreachable' in error_str):
            return self._create_error_dict(
                "Host unreachable - Check host address and network connectivity",
                "HOST_UNREACHABLE",
                "host_unreachable",
                host,
                error
            )

        return None

    def _check_cloud_specific_errors(self, error_str: str, error: Exception, host: str, host_lower: str) -> Optional[
        Dict[str, Any]]:
        """Check for cloud-provider specific errors.
        
        Detects cloud provider-specific errors for Neon.tech and Supabase
        services, providing provider-specific error messages and suggestions.
        
        Args:
            error_str (str): Lowercase error message string for pattern matching.
            error (Exception): Original exception object for error details.
            host (str): Database host address where the error occurred.
            host_lower (str): Database host address in lowercase for provider
                pattern matching.
            
        Returns:
            Optional[Dict[str, Any]]: Error dictionary with cloud provider-specific
                error information if provider-specific error detected, None otherwise.
                Includes provider name in details.
        """
        if 'neon.tech' in host_lower and 'timeout' in error_str:
            return self._create_error_dict(
                "Neon database connection timeout - Check credentials and database status",
                "NEON_TIMEOUT",
                "neon_timeout",
                host,
                error,
                provider="neon"
            )

        if 'supabase.co' in host_lower and 'timeout' in error_str:
            return self._create_error_dict(
                "Supabase database connection timeout - Check credentials and database status",
                "SUPABASE_TIMEOUT",
                "supabase_timeout",
                host,
                error,
                provider="supabase"
            )

        return None

    def _create_success_message(self, host: str, connection_result: Optional[tuple]) -> str:
        """Create a success message based on connection details.
        
        Generates a human-readable success message for PostgreSQL connection
        attempts, with different messages for cloud vs. local instances.
        
        Args:
            host (str): Database host address that was successfully connected to.
            connection_result (Optional[tuple]): Result from test query, typically
                containing database version, database name, and username. Unused
                but kept for interface compatibility.
            
        Returns:
            str: Success message formatted with the host information.
                Different messages for cloud vs. local PostgreSQL instances.
        """
        if self.is_serverless_database(host):
            return SUCCESS_CONNECTED_POSTGRESQL_CLOUD.format(host=host)
        else:
            return SUCCESS_CONNECTED_POSTGRESQL.format(host=host)

    def _mask_password(self, connection_string: str) -> str:
        """Mask password in connection string for logging.
        
        Replaces password values in connection strings with "***" for secure
        logging. Uses regex to find and replace password=... patterns.
        
        Args:
            connection_string (str): Original connection string that may contain
                a password parameter.
            
        Returns:
            str: Connection string with password masked as "***" for security.
        """
        # Password masking function for secure logging
        return re.sub(r'password=[^\s]+', 'password=***', connection_string)  # NOSONAR

    def _build_connection_params(self, request: DatabaseConnectionRequest, ssl_enabled: bool) -> Dict[str, Any]:
        """Build connection parameters for asyncpg.
        
        Creates a dictionary of connection parameters suitable for asyncpg.connect().
        Includes SSL settings and keepalive optimizations for serverless databases.
        Uses default values for PostgreSQL when parameters are missing or empty.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                and timeout settings.
            ssl_enabled (bool): Whether SSL/TLS should be enabled for the
                connection. Affects sslmode parameter.
            
        Returns:
            Dict[str, Any]: Connection parameters dictionary with keys:
                - host, port, user, password, database: Connection parameters
                    (with defaults applied if missing)
                - connect_timeout: Connection timeout (capped at 10 seconds)
                - application_name: Application identifier
                - sslmode: SSL mode if SSL enabled
                - keepalives, keepalives_idle, keepalives_interval, keepalives_count:
                    TCP keepalive settings for serverless databases
        """
        connect_timeout = min(request.timeout or self.default_timeout, 10)

        # Use default values for PostgreSQL when parameters are missing or empty
        conn_params = {
            'host': request.host or self.DEFAULT_HOST,
            'port': request.port if request.port > 0 else self.DEFAULT_PORT,
            'user': request.username or self.DEFAULT_USER,
            'password': request.password or self.DEFAULT_PASSWORD,  # NOSONAR - Required connection param
            'database': request.database or self.DEFAULT_DBNAME,
            'timeout': connect_timeout,  # asyncpg uses 'timeout' not 'connect_timeout'
        }

        # asyncpg uses 'ssl' parameter (True/False or ssl context), not 'sslmode'
        if ssl_enabled:
            conn_params['ssl'] = True

        # Note: asyncpg doesn't support psycopg2-style keepalive parameters
        # Connection keepalive is handled at OS/socket level

        return conn_params

    @asynccontextmanager
    async def _get_connection(self, conn_params: Dict[str, Any], request: DatabaseConnectionRequest):
        """
        Get a database connection using connection pool if available, otherwise direct connection.
        
        This is a context manager that automatically handles connection cleanup.
        
        Args:
            conn_params: Connection parameters dictionary
            request: Database connection request (for logging)
            
        Yields:
            Database connection object
        """
        conn = None
        
        # Connection pool disabled: existing pool uses psycopg2, incompatible with asyncpg



        # Fallback to direct connection
        try:
            conn = await asyncpg.connect(**conn_params)
            self.logger.debug(f"Direct asyncpg connection to {request.host}:{request.port}/{request.database}")
            yield conn
        finally:
            if conn:
                try:
                    await conn.close()
                except Exception as e:
                    self.logger.warning(ERROR_CLOSING_POSTGRESQL_CONNECTION.format(error=e))

    async def _execute_connection_test(self, conn_params: Dict[str, Any], request: DatabaseConnectionRequest) -> Optional[tuple]:
        """Execute connection test and return result.
        
        Establishes a PostgreSQL connection and executes a simple query to verify
        connectivity. Returns connection metadata including database version,
        database name, and username. Uses connection pool if available for better
        performance.
        
        Args:
            conn_params (Dict[str, Any]): Connection parameters dictionary for
                asyncpg.connect().
            request (DatabaseConnectionRequest): Database connection request
                (used for logging purposes).
            
        Returns:
            Optional[tuple]: Query result tuple containing (1, database_name, username)
                if connection succeeds, None otherwise. The connection is automatically
                closed after the test.
        """
        self.logger.debug(f"Connecting to {request.host}:{request.port}/{request.database}")

        async with self._get_connection(conn_params, request) as conn:
            # asyncpg doesn't use cursors - execute queries directly on connection
            result = await conn.fetchrow("SELECT 1, current_database(), current_user")

            if result and self.logger.isEnabledFor(logging.DEBUG):
                _, database, user = result
                self.logger.debug(f"Connected to PostgreSQL as {user} on database {database}")

            return result

    async def _get_exact_row_count(self, conn, table_name: str) -> int:
        """Get exact row count using COUNT(*).
        
        Executes a COUNT(*) query to get the exact number of rows in a table.
        This is slower than using estimated rows from pg_class but provides
        accurate counts.
        
        Args:
            conn (asyncpg.Connection): PostgreSQL database connection for executing queries.
            table_name (str): Name of the table to count rows for.
            
        Returns:
            int: Exact row count from COUNT(*) query. Returns 0 if query fails
                or table is empty.
        """
        count_result = await conn.fetchval(f'SELECT COUNT(*) FROM "{table_name}"')
        if count_result is not None:
            return int(count_result)
        return 0

    async def _get_estimated_row_count(self, conn, table_name: str) -> int:
        """Get estimated row count from pg_class statistics.
        
        Retrieves estimated row count from PostgreSQL's pg_class system catalog.
        This is much faster than COUNT(*) but may be less accurate, especially
        for tables that haven't been analyzed recently.
        
        Args:
            conn (asyncpg.Connection): PostgreSQL database connection for executing queries.
            table_name (str): Name of the table to get estimated row count for.
            
        Returns:
            int: Estimated row count from pg_class.reltuples. Returns 0 if
                estimate not available or negative.
        """
        stats_query = """
        SELECT reltuples::BIGINT as estimate
        FROM pg_class
        WHERE relname = $1 AND relkind = 'r'
        """
        stats_result = await conn.fetchval(stats_query, table_name)
        if stats_result is not None and stats_result >= 0:
            return int(stats_result)
        return 0

    async def _get_table_row_count_with_fallback(self, conn, table_name: str) -> int:
        """Get row count with fallback to estimate if COUNT fails.
        
        Attempts to get exact row count using COUNT(*), but falls back to
        estimated row count from pg_class if COUNT(*) fails. This provides
        resilience while maintaining performance.
        
        Args:
            conn (asyncpg.Connection): PostgreSQL database connection for executing queries.
            table_name (str): Name of the table to get row count for.
            
        Returns:
            int: Row count - exact if COUNT(*) succeeds, estimated if COUNT(*)
                fails but pg_class query succeeds, or 0 if both fail.
        """
        try:
            return await self._get_exact_row_count(conn, table_name)
        except Exception:
            try:
                return await self._get_estimated_row_count(conn, table_name)
            except Exception:
                return 0

    async def _format_table_result(self, row: tuple, include_row_counts: bool, conn=None) -> Dict:
        """Format table result into dictionary.
        
        Converts a database row result into a formatted dictionary with
        optional row count calculation.
        
        Args:
            row (tuple): Database row result containing (table_name, table_type, size).
            include_row_counts (bool): Whether to include row counts in the result.
                If True, conn must be provided.
            conn (Optional[asyncpg.Connection]): PostgreSQL database connection for executing row count queries.
                Required if include_row_counts is True, can be None otherwise. Defaults to None.
            
        Returns:
            Dict[str, Any]: Formatted table dictionary containing:
                - name (str): Table name
                - type (str): Table type
                - size (str): Table size (human-readable)
                - icon (str): Icon identifier ("table")
                - estimated_rows (int): Row count if include_row_counts is True,
                    otherwise 0
        """
        # Access row fields by name (asyncpg.Record)
        table_name = row['table_name']
        table_type = row['table_type']
        size = row['size']
        
        table_dict = {
            "name": table_name,
            "type": table_type,
            "size": size or "0 bytes",
            "icon": "table"
        }

        if include_row_counts and conn:
            table_dict["estimated_rows"] = await self._get_table_row_count_with_fallback(conn, table_name)
        else:
            table_dict["estimated_rows"] = 0

        return table_dict

    async def get_tables(self, request: DatabaseConnectionRequest, include_row_counts: bool = True) -> list:
        """Get list of tables from PostgreSQL database.
        
        Retrieves all user tables from the PostgreSQL database with metadata.
        Uses estimated rows from pg_class by default for performance, with
        optional exact row counts.
        
        CRITICAL PERFORMANCE OPTIMIZATION:
        - Row counts (COUNT(*)) are OPTIONAL and can be skipped
        - Skipping row counts saves 5-15 seconds for databases with many tables
        - Use include_row_counts=False for schema fetching (much faster!)
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            include_row_counts (bool): If True, calculates row counts for each
                table (SLOW - can take 5-15 seconds for many tables). If False,
                skips row count calculation (FAST). Defaults to True for
                backward compatibility.
            
        Returns:
            List[Dict[str, Any]]: List of table dictionaries, each containing:
                - name (str): Table name.
                - type (str): Table type (typically "BASE TABLE").
                - estimated_rows (int): Row count (exact if include_row_counts=True,
                    otherwise 0).
                - size (str): Table size (human-readable).
                - icon (str): Icon identifier ("table").
            
        Raises:
            DatabaseConnectionException: If connection fails or query execution
                fails.
        """
        try:
            # Build connection parameters
            ssl_enabled = self._determine_ssl_usage(request)
            conn_params = self._build_connection_params(request, ssl_enabled)
            conn_params['timeout'] = request.timeout or self.default_timeout

            # Use connection helper (handles pooling automatically)
            async with self._get_connection(conn_params, request) as conn:
                # Query to get all tables first
                query = """
            SELECT 
                t.table_name,
                t.table_type,
                pg_size_pretty(pg_total_relation_size(c.oid)) as size
            FROM information_schema.tables t
            LEFT JOIN pg_class c ON t.table_name = c.relname
            WHERE t.table_schema = 'public'
            AND t.table_type = 'BASE TABLE'
            ORDER BY t.table_name;
            """

                results = await conn.fetch(query)

                # Format results using helper method
                tables = [
                    await self._format_table_result(row, include_row_counts, conn)
                    for row in results
                ]

                return tables

        except Exception as e:
            self.logger.error(ERROR_FETCHING_TABLES_FROM_POSTGRESQL.format(error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLES.format(error=str(e)),
                error_code="TABLE_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e)}
            )

    async def get_table_data(self, request: DatabaseConnectionRequest, table_name: str, limit: int = 10, offset: int = 0) -> Tuple[list, int]:
        """Get actual data from a specific PostgreSQL table with pagination support.

        Retrieves paginated data from a PostgreSQL table, including column information
        and total row count. Converts all values to strings for JSON serialization,
        handling None values as empty strings.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the table to fetch data from.
            limit (int): Maximum number of rows to return. Defaults to 10.
            offset (int): Number of rows to skip for pagination. Defaults to 0.

        Returns:
            Tuple[List[Dict[str, Any]], int]: Tuple containing:
                - List[Dict[str, Any]]: List of row dictionaries, each mapping column names to values
                    (values converted to strings for JSON serialization).
                - int: Total number of rows in the table (exact count).

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails.
        """
        try:
            # Build connection parameters
            ssl_enabled = self._determine_ssl_usage(request)
            conn_params = self._build_connection_params(request, ssl_enabled)
            conn_params['timeout'] = request.timeout or self.default_timeout

            # Use connection helper (handles pooling automatically)
            async with self._get_connection(conn_params, request) as conn:
                # First, get column information
                column_query = """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = $1
                ORDER BY ordinal_position;
                """
                columns = await conn.fetch(column_query, table_name)

                if not columns:
                    raise DatabaseConnectionException(
                        message=ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS.format(table_name=table_name),
                        error_code="TABLE_NOT_FOUND",
                        details={"table_name": table_name}
                    )

                # Get column names
                column_names = [col['column_name'] for col in columns]

                # Get total count first
                total_count = await conn.fetchval(f'SELECT COUNT(*) FROM "{table_name}"')

                # Fetch data with pagination
                data_query = f'SELECT * FROM "{table_name}" LIMIT $1 OFFSET $2'
                rows = await conn.fetch(data_query, limit, offset)

                # Convert rows to dictionaries
                table_data = []
                for row in rows:
                    row_dict = {}
                    for column_name in column_names:
                        value = row[column_name]
                        # Convert None to empty string for JSON serialization
                        row_dict[column_name] = str(value) if value is not None else ""
                    table_data.append(row_dict)

                return table_data, total_count

        except Exception as e:
            self.logger.error(ERROR_FETCHING_DATA_FROM_POSTGRESQL_TABLE.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_DATA.format(table_name=table_name, error=str(e)),
                error_code="TABLE_DATA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "table_name": table_name}
            )

    async def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """Get table schema information including column details for PostgreSQL.

        Retrieves comprehensive schema information for a PostgreSQL table including
        column names, data types, nullability, default values, primary keys,
        and foreign keys.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the table to fetch schema from.

        Returns:
            List[Dict[str, Any]]: List of column schema dictionaries, each containing:
                - column_name (str): Name of the column.
                - data_type (str): PostgreSQL data type.
                - is_nullable (bool): Whether column allows NULL values.
                - column_default (str): Default value as string, or empty string.
                - ordinal_position (int): Column position (1-based).
                - column_key (str): "PK" for primary key, "FK" for foreign key,
                    empty string otherwise.

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails.
        """
        try:
            # Build connection parameters
            ssl_enabled = self._determine_ssl_usage(request)
            conn_params = self._build_connection_params(request, ssl_enabled)
            conn_params['timeout'] = request.timeout or self.default_timeout

            # Use connection helper (handles pooling automatically)
            async with self._get_connection(conn_params, request) as conn:
                # Get detailed column information including key constraints
                schema_query = """
                SELECT 
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    c.column_default,
                    c.ordinal_position,
                    CASE 
                        WHEN pk.column_name IS NOT NULL THEN 'PK'
                        WHEN fk.column_name IS NOT NULL THEN 'FK'
                        ELSE ''
                    END as column_key
                FROM information_schema.columns c
                LEFT JOIN (
                    SELECT ku.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage ku 
                        ON tc.constraint_name = ku.constraint_name
                    WHERE tc.constraint_type = 'PRIMARY KEY' 
                        AND tc.table_schema = 'public' 
                        AND tc.table_name = $1
                ) pk ON c.column_name = pk.column_name
                LEFT JOIN (
                    SELECT ku.column_name
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage ku 
                        ON tc.constraint_name = ku.constraint_name
                    WHERE tc.constraint_type = 'FOREIGN KEY' 
                        AND tc.table_schema = 'public' 
                        AND tc.table_name = $2
                ) fk ON c.column_name = fk.column_name
                WHERE c.table_schema = 'public' AND c.table_name = $3
                ORDER BY c.ordinal_position;
                """
                columns = await conn.fetch(schema_query, table_name, table_name, table_name)

                if not columns:
                    raise DatabaseConnectionException(
                        message=ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS.format(table_name=table_name),
                        error_code="TABLE_NOT_FOUND",
                        details={"table_name": table_name}
                    )

                # Convert to list of dictionaries
                schema_data = []
                for col in columns:
                    column_info = {
                        "column_name": col['column_name'],
                        "data_type": col['data_type'],
                        "is_nullable": col['is_nullable'] == "YES",
                        "column_default": str(col['column_default']) if col['column_default'] is not None else "",
                        "ordinal_position": col['ordinal_position'],
                        "column_key": col['column_key']
                    }
                    schema_data.append(column_info)

                return schema_data

        except Exception as e:
            self.logger.error(ERROR_FETCHING_SCHEMA_FROM_POSTGRESQL_TABLE.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_SCHEMA.format(table_name=table_name, error=str(e)),
                error_code="TABLE_SCHEMA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "table_name": table_name}
            )
