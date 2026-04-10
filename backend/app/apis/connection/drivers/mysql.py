"""
MySQL Database Service

This module provides MySQL-specific database connection functionality
with comprehensive error handling and support for various MySQL deployments
including cloud providers like PlanetScale, AWS RDS, and traditional installations.
"""

import asyncio
import logging
import socket
import time
import ssl
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional, Tuple

import asyncmy
from asyncmy.errors import MySQLError
from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.registry import register_driver
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType,
)
from app.core.constants import (
    SKYSQL_DOMAIN,
    SKYSQL_ALT_DOMAIN,
    PLANETSCALE_DOMAIN,
    AWS_RDS_DOMAIN,
    ERROR_AUTHENTICATION_FAILED,
    ERROR_FAILED_TO_FETCH_TABLES,
    ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS,
    ERROR_FAILED_TO_FETCH_TABLE_SCHEMA,
    ERROR_FAILED_TO_FETCH_DATA_AFTER_RETRIES,
    ERROR_UNEXPECTED_ERROR,
    ERROR_DATABASE_NOT_FOUND,
    ERROR_MYSQL_ERROR,
    ERROR_SSL_CONNECTION_ERROR,
    ERROR_SSL_CONNECTION_REQUIRED_CLOUD,
    ERROR_CONNECTION_REFUSED,
    ERROR_CONNECTION_TIMEOUT,
    SUCCESS_CONNECTED_MYSQL,
    SUCCESS_CONNECTED_MYSQL_CLOUD,
    ERROR_CLOSING_CURSOR,
    ERROR_MYSQL_ERROR_FETCHING_TABLES,
    ERROR_FETCHING_TABLES_FROM_MYSQL,
    ERROR_FETCHING_SCHEMA_FROM_MYSQL_TABLE,
    ERROR_MYSQL_CONNECTION_FAILED,
    ERROR_DNS_RESOLUTION_FAILED,
    ERROR_PORT_CONNECTIVITY_CHECK_FAILED,
    ERROR_TRANSIENT_MYSQL_ERROR,
    ERROR_TRANSIENT_MYSQL_ERROR_RETRYING,
    ERROR_NETWORK_ERROR_FETCHING_TABLES_MYSQL,
    ERROR_NETWORK_ERROR_CONNECTING_MYSQL,
    WARNING_COUNT_FAILED_USING_ESTIMATE,
    WARNING_PORT_CONNECTIVITY_TIMEOUT
)
from app.core.exceptions import (
    DatabaseConnectionException,
    DatabaseAuthenticationException
)



@register_driver(DatabaseType.MYSQL)
class MySQLService(BaseDatabaseService):
    """
    MySQL database connection service.
    
    Provides comprehensive MySQL connection testing with support for:
    - Traditional MySQL installations
    - Cloud MySQL services (PlanetScale, AWS RDS, Google Cloud SQL, etc.)
    - SSL/TLS connections
    - Connection pooling and timeout handling
    - Detailed error reporting
    """

    def __init__(self, default_timeout: int = 5, use_connection_pool: bool = True):
        """Initialize MySQL service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds.
                Used when no timeout is specified in connection requests.
                Defaults to 5 seconds.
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
        """Test MySQL connection with comprehensive error handling.
        
        Validates connection parameters, creates a MySQL connection with retry
        logic for transient failures, and executes a simple query to verify
        connectivity. Handles various MySQL errors and provides detailed
        error messages.
        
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
            DatabaseConnectionException: If connection fails after all retries
                or if query execution fails.
        """
        start_time = time.time()

        try:
            # Validate request
            self._validate_request(request)
            self._log_connection_attempt(request)

            # Determine if SSL should be used
            ssl_enabled = self._determine_ssl_usage(request)

            # Create connection configuration
            connection_config = self._create_connection_config(request, ssl_enabled)

            # Test connection with retry logic for transient failures
            # Default to 5, but cut down to 2 for "unreachable" errors (2002/2003/2006)
            max_retries = 5
            current_max_retries = max_retries
            result = None

            self.logger.debug(f"Connecting to MySQL with config: {self._mask_password_config(connection_config)}")

            # Attempt connection with retry for transient failures
            attempt = 0
            while attempt < current_max_retries:
                try:
                    if attempt > 0:
                        self.logger.debug(
                            f"Connection attempt {attempt + 1}/{current_max_retries}"
                        )

                    # Use connection helper (handles pooling automatically)
                    async with self._get_connection(connection_config, request) as conn:
                        # Test connection with simple query
                        async with conn.cursor() as cursor:
                            await cursor.execute("SELECT VERSION(), DATABASE(), USER()")
                            result = await cursor.fetchone()

                        # Log successful connection details
                        if result:
                            version, database, user = result
                            self.logger.debug(f"Connected to MySQL {version} as {user} on database {database}")

                        break  # Success

                except MySQLError as e:
                    # For unreachable/timeouts, cap retries to 2 to avoid long waits
                    if e.errno in [2002, 2003, 2006] and current_max_retries > 2:
                        current_max_retries = 2
                        self.logger.info(
                            "Reducing MySQL retry attempts to 2 due to unreachable/timeout error "
                            f"(errno {e.errno})"
                        )

                    # Retry on network errors (common with serverless cold starts)
                    if (attempt < current_max_retries - 1 and
                            e.errno in [2003, 2002, 2006]):
                        self.logger.warning(
                            ERROR_NETWORK_ERROR_CONNECTING_MYSQL.format(error=str(e))
                        )
                        await asyncio.sleep(0.5)  # Non-blocking retry delay
                        continue
                    raise  # Re-raise if not retryable or last attempt
                finally:
                    attempt += 1

            response_time_ms = self._measure_connection_time(start_time)
            message = self._create_success_message(request.host, result)

            self._log_connection_result(True, message, response_time_ms)

            return self._create_success_response(request, message, response_time_ms, ssl_enabled)

        except MySQLError as e:
            response_time_ms = self._measure_connection_time(start_time)
            error_info = self._parse_mysql_error(e, request.host)

            self._log_connection_result(False, error_info["message"], response_time_ms)

            return self._create_error_response(
                error_info["message"],
                error_info["error_code"],
                response_time_ms,
                error_info["details"]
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
        """Create MySQL connection string (for compatibility with base class).
        
        Generates a string representation of MySQL connection parameters.
        Note that the MySQL connector actually uses a configuration dictionary
        rather than a connection string, but this method provides a string
        representation for logging and compatibility.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                and SSL settings.
            
        Returns:
            str: MySQL connection string representation with password masked
                as "***" for security. Format: "key1=value1 key2=value2 ..."
        """
        ssl_enabled = self._determine_ssl_usage(request)
        config = self._create_connection_config(request, ssl_enabled)

        # Convert config to string representation
        params = []
        for key, value in config.items():
            if key == 'password':  # NOSONAR - Masking password for security
                params.append(f"{key}=***")
            else:
                params.append(f"{key}={value}")

        return " ".join(params)

    def is_serverless_database(self, host: str) -> bool:
        """Check if the MySQL instance is serverless/cloud-based.
        
        Detects cloud-based MySQL services by checking the host address for
        known cloud provider indicators such as planetscale.com, AWS RDS,
        SkySQL domains, Azure Database, etc.
        
        First checks if the host is local/private, then checks for specific
        cloud provider indicators. This prevents false positives from generic
        keywords and ensures local databases are correctly identified.
        
        Args:
            host (str): Database host address to check for cloud indicators.
            
        Returns:
            bool: True if the host appears to be a serverless/cloud MySQL
                instance, False for traditional installations or local databases.
        """
        # First check if it's a local/private database
        if self.is_local_database(host):
            return False

        # Then check for specific cloud provider indicators
        # Removed generic keywords like 'cloud', 'serverless', 'aws.amazon.com',
        # 'azure.com', 'gcp.com', 'mariadb.com' to prevent false positives
        serverless_indicators = [
            PLANETSCALE_DOMAIN,  # PlanetScale MySQL (planetscale.com)
            'psdb.cloud',  # PlanetScale MySQL (actual hostname domain)
            AWS_RDS_DOMAIN,  # AWS RDS MySQL
            SKYSQL_DOMAIN,  # MariaDB SkySQL cloud database
            SKYSQL_ALT_DOMAIN,  # MariaDB SkySQL alternative domain
            '.mysql.database.azure.com',  # Azure Database for MySQL
            '.mysql.ondigitalocean.com',  # DigitalOcean Managed MySQL
            '.amazonaws.com',  # AWS services (more specific than aws.amazon.com)
            '.azure.com',  # Azure services (more specific than azure.com)
            '.googleapis.com'  # Google Cloud SQL (more specific than gcp.com)
        ]

        host_lower = host.lower()
        return any(indicator in host_lower for indicator in serverless_indicators)

    def _validate_port_connectivity(
            self,
            host: str,
            port: int,
            timeout: int = 3
    ) -> bool:
        """Test if MySQL port is accessible before attempting connection.
        
        Performs a TCP socket connection test to verify the port is open
        and accessible. This helps identify network/firewall issues early
        before attempting the full MySQL connection protocol.
        
        Args:
            host (str): Database host address to test connectivity to.
            port (int): Database port number to test (typically 3306 for MySQL).
            timeout (int): Connection timeout in seconds for the socket test.
                Defaults to 3 seconds.
            
        Returns:
            bool: True if port is accessible (socket connection succeeds),
                False if connection fails, times out, or DNS resolution fails.
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except socket.gaierror as e:
            # DNS resolution failed
            self.logger.warning(
                ERROR_DNS_RESOLUTION_FAILED.format(host=host, error=e)
            )
            return False
        except socket.timeout:
            self.logger.warning(
                WARNING_PORT_CONNECTIVITY_TIMEOUT.format(host=host, port=port)
            )
            return False
        except Exception as e:
            self.logger.warning(
                ERROR_PORT_CONNECTIVITY_CHECK_FAILED.format(host=host, port=port, error=e)
            )
            return False

    def _determine_ssl_usage(self, request: DatabaseConnectionRequest) -> bool:
        """Determine if SSL should be used for the connection.
        
        Auto-detects SSL requirements based on the host address. Cloud MySQL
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

    def create_connection_config(self, request: DatabaseConnectionRequest) -> Dict[str, Any]:
        """Create MySQL connection configuration dictionary (public method).
        
        Public interface for creating MySQL connection configuration. Determines
        SSL usage automatically and creates the appropriate configuration.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                timeout, and SSL settings.
            
        Returns:
            Dict[str, Any]: MySQL connection configuration dictionary suitable
                for mysql.connector.connect(). Includes host, port, user,
                password, database, connection_timeout, SSL settings, and
                other MySQL-specific options.
        """
        ssl_enabled = self._determine_ssl_usage(request)
        return self._create_connection_config(request, ssl_enabled)

    def _create_connection_config(self, request: DatabaseConnectionRequest, ssl_enabled: bool) -> Dict[str, Any]:
        """Create MySQL connection configuration dictionary.
        
        Builds a comprehensive MySQL connection configuration with appropriate
        timeout settings (increased for serverless databases to handle cold starts),
        SSL configuration, and MySQL-specific options.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, database,
                and timeout settings.
            ssl_enabled (bool): Whether SSL/TLS should be enabled for the
                connection. Affects SSL-related configuration options.
            
        Returns:
            Dict[str, Any]: MySQL connection configuration dictionary with keys:
                - host, port, user, password, database: Connection parameters
                - connection_timeout: Dynamic timeout (increased for serverless)
                - autocommit, charset, use_unicode: MySQL-specific options
                - ssl_disabled, ssl_verify_cert, ssl_verify_identity: SSL settings
                - tls_versions: TLS version requirements (for SkySQL)
        """
        # Dynamic timeout based on database type
        base_timeout = request.timeout or self.default_timeout

        # Increase timeout for cloud/serverless databases (cold start)
        if self.is_serverless_database(request.host):
            # Minimum 10 seconds for serverless to handle cold starts
            timeout = max(base_timeout, 10)
        else:
            timeout = base_timeout

        config = {
            'host': request.host,
            'port': request.port,
            'user': request.username,
            'password': request.password,  # NOSONAR - Required connection param
            'database': request.database,
            'database': request.database,
            'connect_timeout': timeout,  # Dynamic timeout (asyncmy uses connect_timeout)
            'autocommit': True,
            'charset': 'utf8mb4',
            'use_unicode': True,
            'sql_mode': 'TRADITIONAL',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"
        }

        # SSL configuration
        if ssl_enabled:
            # Create SSL Context for asyncmy
            ssl_ctx = ssl.create_default_context()
            ssl_ctx.check_hostname = False
            ssl_ctx.verify_mode = ssl.CERT_NONE
            
            # Special logic for SkySQL/Cloud if validation needed (simplified here for broad compatibility)
            # For strict security, we should enable verification, but existing logic disabled it (verify_cert=False)
            
            config['ssl'] = ssl_ctx
        
        return config

    @asynccontextmanager
    async def _get_connection(self, conn_config: Dict[str, Any], request: DatabaseConnectionRequest):
        """
        Get a database connection using connection pool if available, otherwise direct connection.
        
        This is a context manager that automatically handles connection cleanup.
        """
        conn = None
        using_pool = False

        # Try using connection pool if enabled
        if self.use_connection_pool and self.pool_manager:
            try:
                # Use async_get_connection from pool manager
                async with self.pool_manager.async_get_connection("mysql", conn_config) as conn:
                    using_pool = True
                    connection_acquired = True  # Flag that we successfully acquired connection
                    self.logger.debug(f"Using connection pool for {request.host}:{request.port}/{request.database}")
                    yield conn
                return
            except Exception as e:
                # If we successfully acquired the connection (yielded), any exception here
                # is likely from the usage code (e.g., query failure, timeout).
                # We MUST NOT fallback to direct connection in this case, as yielding again
                # would cause "RuntimeError: generator didn't stop after athrow()".
                if 'connection_acquired' in locals() and connection_acquired:
                    raise

                # Fallback to direct connection if pool fails (only if acquisition failed)
                self.logger.warning(f"Connection pool failed, using direct connection: {e}")

        # Fallback to direct connection
        try:
            conn = await asyncmy.connect(**conn_config)
            self.logger.debug(f"Using direct connection for {request.host}:{request.port}/{request.database}")
            yield conn
        finally:
            if conn and not using_pool:
                try:
                    conn.close()
                    # asyncmy generic connection close is not async? 
                    # asyncmy conn.close() IS synchronous (just sets flag), but ensuring cleanup might need wait_closed()
                    # But for simple usage close() is fine.
                except Exception as e:
                    self.logger.warning(f"Error closing MySQL connection: {e}")

    def _parse_mysql_error(self, error: MySQLError, host: str) -> Dict[str, Any]:
        """Parse MySQL error and provide meaningful error information.
        
        Analyzes MySQL error codes and messages to categorize errors into
        specific types with helpful suggestions. Handles common MySQL errors,
        SSL errors, and cloud provider-specific errors.
        
        Args:
            error (MySQLError): MySQL error exception object with errno attribute.
            host (str): Database host address where the error occurred.
            
        Returns:
            Dict[str, Any]: Dictionary containing parsed error information:
                - message (str): Human-readable error message
                - error_code (str): Machine-readable error code
                - details (Dict): Additional error details including:
                    - error_type (str): Type of error
                    - mysql_error_code (int): MySQL-specific error code
                    - host (str): Database host address
                    - original_error (str): Original error message
                    - Additional fields specific to error type
        """
        error_code = error.errno
        error_str = str(error).lower()
        host_lower = host.lower()

        # Handle common MySQL error codes
        if error_code in [1045, 1049, 2002, 2003, 2006]:
            return self._handle_common_mysql_errors(error, error_code, host, error_str)

        # Handle SSL/TLS errors
        if 'ssl' in error_str or 'tls' in error_str:
            return self._handle_ssl_errors(error, error_code, host)

        # Handle cloud provider specific errors
        if self._is_cloud_provider_error(host_lower, error_code):
            return self._handle_cloud_provider_errors(error, error_code, host, host_lower)

        # Generic MySQL error
        return self._create_generic_error_response(error, error_code, host)

    def _handle_common_mysql_errors(self, error: MySQLError, error_code: int, host: str, error_str: str) -> Dict[
        str, Any]:
        """Handle common MySQL error codes.
        
        Maps common MySQL error codes to user-friendly error messages and
        suggestions. Handles authentication, connection, timeout, and database
        not found errors.
        
        Args:
            error (MySQLError): MySQL error exception object.
            error_code (int): MySQL error code (errno) from the error object.
            host (str): Database host address where the error occurred.
            error_str (str): Lowercase error message string for pattern matching.
            
        Returns:
            Dict[str, Any]: Error response dictionary containing:
                - message (str): Human-readable error message
                - error_code (str): Machine-readable error code
                - details (Dict): Error details including error_type, mysql_error_code,
                    host, and original_error. Falls back to generic error if
                    error_code not recognized.
        """
        error_mappings = {
            1045: {
                "message": ERROR_AUTHENTICATION_FAILED,
                "error_code": "AUTHENTICATION_FAILED",
                "error_type": "authentication"
            },
            1049: {
                "message": "Database not found - Database may not exist or access denied",
                "error_code": "DATABASE_NOT_FOUND",
                "error_type": "database_not_found"
            },
            2003: {
                "message": ERROR_CONNECTION_REFUSED,
                "error_code": "CONNECTION_REFUSED",
                "error_type": "connection_refused"
            },
            2002: {
                "message": "Host unreachable - Check host address and network connectivity",
                "error_code": "HOST_UNREACHABLE",
                "error_type": "host_unreachable"
            },
            2006: {
                "message": ERROR_CONNECTION_TIMEOUT,
                "error_code": "CONNECTION_TIMEOUT",
                "error_type": "timeout"
            }
        }

        error_info = error_mappings.get(error_code)
        if error_info:
            return {
                "message": error_info["message"],
                "error_code": error_info["error_code"],
                "details": {
                    "error_type": error_info["error_type"],
                    "mysql_error_code": error_code,
                    "host": host,
                    "original_error": str(error)
                }
            }

        return self._create_generic_error_response(error, error_code, host)

    def _handle_ssl_errors(self, error: MySQLError, error_code: int, host: str) -> Dict[str, Any]:
        """Handle SSL/TLS related errors.
        
        Provides specific error messages for SSL/TLS connection failures,
        with different messages for cloud vs. local databases.
        
        Args:
            error (MySQLError): MySQL error exception object.
            error_code (int): MySQL error code (errno) from the error object.
            host (str): Database host address where the error occurred.
            
        Returns:
            Dict[str, Any]: Error response dictionary with SSL-specific error
                message and details. Includes cloud_database flag if applicable.
        """
        if self.is_serverless_database(host):
            return {
                "message": ERROR_SSL_CONNECTION_REQUIRED_CLOUD,
                "error_code": "SSL_REQUIRED",
                "details": {
                    "error_type": "ssl_required",
                    "mysql_error_code": error_code,
                    "host": host,
                    "cloud_database": True,
                    "original_error": str(error)
                }
            }
        else:
            return {
                "message": ERROR_SSL_CONNECTION_ERROR,
                "error_code": "SSL_ERROR",
                "details": {
                    "error_type": "ssl_error",
                    "mysql_error_code": error_code,
                    "host": host,
                    "original_error": str(error)
                }
            }

    def _is_cloud_provider_error(self, host_lower: str, error_code: int) -> bool:
        """Check if this is a cloud provider specific error.
        
        Determines if an error is likely related to a specific cloud provider
        based on the host address and error code combination.
        
        Args:
            host_lower (str): Database host address in lowercase for pattern matching.
            error_code (int): MySQL error code (errno) to check.
            
        Returns:
            bool: True if the error appears to be cloud provider-specific
                (host matches known cloud providers and error_code is in
                [1045, 2002, 2003]), False otherwise.
        """
        cloud_indicators = [
            PLANETSCALE_DOMAIN,
            AWS_RDS_DOMAIN,
            SKYSQL_DOMAIN,
            SKYSQL_ALT_DOMAIN
        ]

        return any(indicator in host_lower for indicator in cloud_indicators) and error_code in [1045, 2002, 2003]

    def _handle_cloud_provider_errors(self, error: MySQLError, error_code: int, host: str, host_lower: str) -> Dict[
        str, Any]:
        """Handle cloud provider specific errors.
        
        Provides cloud provider-specific error messages for PlanetScale, AWS RDS,
        and SkySQL (MariaDB Cloud) services. Includes provider-specific hints
        and suggestions.
        
        Args:
            error (MySQLError): MySQL error exception object.
            error_code (int): MySQL error code (errno) from the error object.
            host (str): Database host address where the error occurred.
            host_lower (str): Database host address in lowercase for pattern matching.
            
        Returns:
            Dict[str, Any]: Error response dictionary with cloud provider-specific
                error message, error_code, and details including provider name
                and hints. Falls back to generic error if provider not recognized.
        """
        # PlanetScale-specific errors
        if PLANETSCALE_DOMAIN in host_lower and error_code == 1045:
            return {
                "message": "PlanetScale authentication failed - Check credentials and database access",
                "error_code": "PLANETSCALE_AUTH_FAILED",
                "details": {
                    "error_type": "planetscale_auth_failed",
                    "provider": "planetscale",
                    "mysql_error_code": error_code,
                    "host": host,
                    "original_error": str(error)
                }
            }

        # AWS RDS-specific errors
        if AWS_RDS_DOMAIN in host_lower and error_code == 1045:
            return {
                "message": "AWS RDS authentication failed - Check credentials and security groups",
                "error_code": "AWS_RDS_AUTH_FAILED",
                "details": {
                    "error_type": "aws_rds_auth_failed",
                    "provider": "aws_rds",
                    "mysql_error_code": error_code,
                    "host": host,
                    "original_error": str(error)
                }
            }

        # SkySQL-specific errors (MariaDB Cloud)
        if SKYSQL_DOMAIN in host_lower or SKYSQL_ALT_DOMAIN in host_lower:
            return self._handle_skysql_errors(error, error_code, host)

        return self._create_generic_error_response(error, error_code, host)

    def _handle_skysql_errors(self, error: MySQLError, error_code: int, host: str) -> Dict[str, Any]:
        """Handle SkySQL specific errors.
        
        Provides SkySQL (MariaDB Cloud)-specific error messages with hints
        about SSL requirements and port configuration (typically 4080 for
        serverless instances).
        
        Args:
            error (MySQLError): MySQL error exception object.
            error_code (int): MySQL error code (errno) from the error object.
            host (str): Database host address where the error occurred.
            
        Returns:
            Dict[str, Any]: Error response dictionary with SkySQL-specific
                error message, error_code, and details including provider name,
                hints about SSL and port requirements. Falls back to generic
                error if error_code not recognized.
        """
        if error_code == 1045:
            return {
                "message": "SkySQL authentication failed - Verify username, password, and database access permissions",
                "error_code": "SKYSQL_AUTH_FAILED",
                "details": {
                    "error_type": "skysql_auth_failed",
                    "provider": "mariadb_skysql",
                    "mysql_error_code": error_code,
                    "host": host,
                    "hint": (
                        "Ensure SSL is enabled (required for SkySQL) and "
                        "port is correct (usually 4080 for serverless)"
                    ),
                    "original_error": str(error)
                }
            }
        elif error_code in [2002, 2003]:
            return {
                "message": "SkySQL connection failed - Check host address, port (4080), and network connectivity",
                "error_code": "SKYSQL_CONNECTION_FAILED",
                "details": {
                    "error_type": "skysql_connection_failed",
                    "provider": "mariadb_skysql",
                    "mysql_error_code": error_code,
                    "host": host,
                    "hint": "SkySQL requires SSL and uses port 4080 for serverless instances",
                    "original_error": str(error)
                }
            }

        return self._create_generic_error_response(error, error_code, host)

    def _create_generic_error_response(self, error: MySQLError, error_code: int, host: str) -> Dict[str, Any]:
        """Create a generic error response.
        
        Creates a fallback error response for MySQL errors that don't match
        specific error categories. Used when error parsing cannot determine
        a more specific error type.
        
        Args:
            error (MySQLError): MySQL error exception object.
            error_code (int): MySQL error code (errno) from the error object.
            host (str): Database host address where the error occurred.
            
        Returns:
            Dict[str, Any]: Generic error response dictionary containing:
                - message (str): Generic MySQL error message with error details
                - error_code (str): "MYSQL_ERROR"
                - details (Dict): Error details including error_type, mysql_error_code,
                    host, and original_error.
        """
        return {
            "message": ERROR_MYSQL_CONNECTION_FAILED.format(error=str(error)),
            "error_code": "MYSQL_ERROR",
            "details": {
                "error_type": "mysql_error",
                "mysql_error_code": error_code,
                "host": host,
                "original_error": str(error)
            }
        }

    def _create_success_message(self, host: str, connection_result: Optional[tuple]) -> str:
        """Create a success message based on connection details.
        
        Generates a human-readable success message for MySQL connection
        attempts, with different messages for cloud vs. local instances.
        
        Args:
            host (str): Database host address that was successfully connected to.
            connection_result (Optional[tuple]): Result from test query, typically
                containing MySQL version, database name, and username. Unused but
                kept for interface compatibility.
            
        Returns:
            str: Success message formatted with the host information.
                Different messages for cloud vs. local MySQL instances.
        """
        if self.is_serverless_database(host):
            return SUCCESS_CONNECTED_MYSQL_CLOUD.format(host=host)
        else:
            return SUCCESS_CONNECTED_MYSQL.format(host=host)

    def _mask_password_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Mask password in configuration for logging.
        
        Creates a copy of the configuration dictionary with the password
        field masked as "***" for secure logging.
        
        Args:
            config (Dict[str, Any]): Original MySQL connection configuration
                dictionary that may contain a password field.
            
        Returns:
            Dict[str, Any]: Copy of the configuration dictionary with password
                masked as "***" for security. Other fields remain unchanged.
        """
        masked_config = config.copy()
        if 'password' in masked_config:  # NOSONAR - Password masking function
            masked_config['password'] = '***'  # NOSONAR - Security feature
        return masked_config

    async def _get_table_row_count(self, cursor, table_name: str) -> int:
        """Get actual row count for a MySQL table.
        
        Executes a COUNT(*) query to get the exact number of rows in a table.
        This is slower than using estimated rows from information_schema but
        provides accurate counts.
        
        Args:
            cursor (Any): MySQL database cursor for executing queries.
            table_name (str): Name of the table to count rows for.
            
        Returns:
            int: Exact row count from COUNT(*) query. Returns 0 if query fails
                or table is empty.
        """
        try:
            await cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
            result = await cursor.fetchone()
            return result[0]
        except Exception:
            return 0

    async def get_tables(self, request: DatabaseConnectionRequest, include_row_counts: bool = False) -> list:
        """Get list of tables from MySQL database.
        
        Retrieves all user tables from the MySQL database with metadata.
        Uses estimated rows from information_schema by default for performance,
        with optional exact row counts.
        
        CRITICAL PERFORMANCE OPTIMIZATION:
        - Row counts (COUNT(*)) are OPTIONAL and disabled by default
        - Uses estimated rows from information_schema.TABLES (instant)
        - Actual row counts are fetched when user expands table (lazy loading)
        - Skipping row counts saves 15-50 seconds for databases with many tables
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            include_row_counts (bool): If True, runs COUNT(*) for each table
                to get exact row counts (SLOW - can take 15-50 seconds for
                many tables). If False, uses estimated rows from information_schema
                (FAST - instant). Defaults to False.
            
        Returns:
            list: List of table dictionaries, each containing:
                - name (str): Table name
                - type (str): Table type (typically "BASE TABLE")
                - estimated_rows (int): Row count (exact if include_row_counts=True,
                    estimated from information_schema otherwise)
                - size (str): Table size in MB
                - icon (str): Icon identifier for UI display ("table")
            
        Raises:
            DatabaseConnectionException: If connection fails, port is unreachable,
                authentication fails, or query execution fails.
        """
        conn = None
        cursor = None

        # STEP 1: Validate port connectivity first (skip for serverless)
        # Serverless databases may block raw socket connections but allow
        # MySQL protocol connections, so we skip this check for them
        is_serverless = self.is_serverless_database(request.host)

        if not is_serverless:
            if not self._validate_port_connectivity(
                    request.host,
                    request.port
            ):
                raise DatabaseConnectionException(
                    message=(
                        f"Cannot connect to MySQL port {request.port} "
                        f"on {request.host}"
                    ),
                    error_code="PORT_UNREACHABLE",
                    details={
                        "error_type": "Network Error",
                        "host": request.host,
                        "port": request.port,
                        "database": request.database,
                        "suggestion": (
                            "Check if MySQL server is running and "
                            "port is not blocked by firewall"
                        )
                    }
                )

        cursor = None
        try:
            # STEP 2: Create connection configuration
            config = self.create_connection_config(request)

            # STEP 3: Add connection retry logic for transient failures
            max_retries = 2

            for attempt in range(max_retries):
                try:
                    self.logger.debug(
                        f"Connection attempt {attempt + 1}/{max_retries}"
                    )

                    # Use connection helper (handles pooling automatically)
                    async with self._get_connection(config, request) as conn:
                        async with conn.cursor() as cursor:

                            # PERFORMANCE: Query includes TABLE_ROWS (estimated) from information_schema
                            # This is much faster than running COUNT(*) for each table
                            query = """
                            SELECT 
                                TABLE_NAME,
                                TABLE_TYPE,
                                TABLE_ROWS,
                                ROUND(((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024), 2) AS SIZE_MB
                            FROM information_schema.TABLES 
                            WHERE TABLE_SCHEMA = %s
                            AND TABLE_TYPE = 'BASE TABLE'
                            ORDER BY TABLE_NAME;
                            """

                            await cursor.execute(query, (request.database,))
                            results = await cursor.fetchall()

                            # Format results - use estimated rows by default (fast)
                            # Only run COUNT(*) if explicitly requested (slow)
                            tables = []
                            for row in results:
                                table_name, table_type, estimated_rows, size_mb = row

                                # OPTIMIZATION: Use estimated rows from information_schema (instant)
                                # Actual count will be fetched when user expands the table
                                if include_row_counts:
                                    # SLOW PATH: Get exact count with COUNT(*)
                                    row_count = await self._get_table_row_count(cursor, table_name)
                                else:
                                    # FAST PATH: Use estimated rows (~95% accurate for InnoDB)
                                    row_count = estimated_rows or 0

                                tables.append({
                                    "name": table_name,
                                    "type": table_type,
                                    "estimated_rows": row_count,
                                    "size": f"{size_mb} MB" if size_mb else "0 MB",
                                    "icon": "table"
                                })

                            return tables

                except MySQLError as e:
                    # Retry on network errors
                    if (attempt < max_retries - 1 and
                            e.errno in [2003, 2002, 2006]):
                        self.logger.warning(
                            f"Transient error (errno {e.errno}), retrying..."
                        )
                        await asyncio.sleep(0.5)  # Non-blocking retry delay
                        continue
                    raise  # Re-raise if not retryable or last attempt

        except MySQLError as e:
            self.logger.error(ERROR_MYSQL_ERROR_FETCHING_TABLES.format(str_error=str(e)))
            
            # Enhanced error details
            error_details = {
                "error_type": "MySQLError",
                "error_code": e.errno if hasattr(e, 'errno') else None,
                "host": request.host,
                "port": request.port,
                "database": request.database,
                "user": request.username,
                "original_error": str(e)
            }

            if e.errno == 1045:  # Access denied
                error_details["suggestion"] = (
                    "Check username, password, and IP allowlist"
                )
                raise DatabaseAuthenticationException(
                    (
                        "Database authentication failed. "
                        "Please check your credentials."
                    ),
                    "AUTHENTICATION_FAILED",
                    error_details
                )
            elif e.errno in [2002, 2003]:  # Connection errors
                error_details["suggestion"] = (
                    "Check if MySQL server is running and accessible"
                )
                raise DatabaseConnectionException(
                    message=(
                        f"Cannot connect to MySQL server at "
                        f"{request.host}:{request.port}"
                    ),
                    error_code="CONNECTION_REFUSED",
                    details=error_details
                )
            elif e.errno == 2006:  # Timeout
                error_details["suggestion"] = (
                    "Increase timeout or check network latency"
                )
                raise DatabaseConnectionException(
                    message="MySQL server connection timeout",
                    error_code="CONNECTION_TIMEOUT",
                    details=error_details
                )
            elif e.errno == 1049:  # Database not found
                error_details["suggestion"] = (
                    f"Database '{request.database}' may not exist"
                )
                raise DatabaseConnectionException(
                    message=ERROR_DATABASE_NOT_FOUND.format(database_name=request.database),
                    error_code="DATABASE_NOT_FOUND",
                    details=error_details
                )
            else:
                error_details["suggestion"] = (
                    "Check MySQL server logs for more details"
                )
                raise DatabaseConnectionException(
                    message=ERROR_MYSQL_ERROR.format(error=str(e)),
                    error_code="MYSQL_ERROR",
                    details=error_details
                )

        except socket.error as e:
            # Handle network errors explicitly
            self.logger.error(
                ERROR_NETWORK_ERROR_FETCHING_TABLES_MYSQL.format(error=str(e))
            )
            raise DatabaseConnectionException(
                message=(
                    ERROR_NETWORK_ERROR_CONNECTING_MYSQL.format(error=str(e))
                ),
                error_code="NETWORK_ERROR",
                details={
                    "error_type": "socket.error",
                    "error_message": str(e),
                    "host": request.host,
                    "port": request.port,
                    "database": request.database,
                    "suggestion": (
                        "Check network connectivity and firewall rules"
                    )
                }
            )

        except Exception as e:
            self.logger.error(
                ERROR_FETCHING_TABLES_FROM_MYSQL.format(error=str(e)),
                exc_info=True
            )

            # Enhanced generic error handling
            error_msg = str(e) or f"Unknown error of type {type(e).__name__}"
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLES.format(error=error_msg),
                error_code="TABLE_FETCH_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": error_msg,
                    "host": request.host,
                    "port": request.port,
                    "database": request.database,
                    "suggestion": (
                        "Check database accessibility and permissions"
                    )
                }
            )
        finally:
            # Ensure cursor is closed (connection is handled by context manager)
            # async context manager handles it
            pass

    async def get_table_data(self, request: DatabaseConnectionRequest, table_name: str, limit: int = 10, offset: int = 0) -> \
    Tuple[list, int]:
        """Get actual data from a specific MySQL table with pagination support.
        
        Retrieves paginated data from a MySQL table, including column information
        and total row count. Includes retry logic for serverless database cold starts.
        
        PERFORMANCE OPTIMIZATION FOR SERVERLESS:
        - Adds retry logic for cold start scenarios
        - Uses connection pooling-friendly approach
        - Optimized for SkySQL and other serverless MySQL instances

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the table to fetch data from.
            limit (int): Maximum number of rows to return. Defaults to 10.
            offset (int): Number of rows to skip for pagination. Defaults to 0.

        Returns:
            Tuple[list, int]: Tuple containing:
                - list: List of row dictionaries, each mapping column names to values
                    (values converted to strings for JSON serialization)
                - int: Total number of rows in the table (exact count or estimate
                    if COUNT(*) fails)

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails after retries.
        """
        # Add retry logic for serverless database cold starts
        max_retries = 2 if self.is_serverless_database(request.host) else 1
        last_error = None

        try:
            for attempt in range(max_retries):
                try:
                    config = self.create_connection_config(request)

                    if attempt > 0:
                        self.logger.info(f"Retry {attempt + 1}/{max_retries} for table '{table_name}'")
                        await asyncio.sleep(0.5)  # Non-blocking retry delay

                    # Use connection helper (handles pooling automatically)
                    async with self._get_connection(config, request) as conn:
                        async with conn.cursor() as cursor:

                            # First, get column information
                            column_query = """
                            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
                            FROM information_schema.COLUMNS
                            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                            ORDER BY ORDINAL_POSITION;
                            """
                            await cursor.execute(column_query, (request.database, table_name))
                            columns = await cursor.fetchall()

                            if not columns:
                                raise DatabaseConnectionException(
                                    message=ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS.format(table_name=table_name),
                                    error_code="TABLE_NOT_FOUND",
                                    details={"table_name": table_name}
                                )

                            # Get column names
                            column_names = [col[0] for col in columns]

                            # PERFORMANCE: Get total count with timeout awareness
                            # For serverless databases, COUNT(*) might take longer during cold start
                            try:
                                count_query = f"SELECT COUNT(*) FROM `{table_name}`;"
                                await cursor.execute(count_query)
                                result = await cursor.fetchone()
                                total_count = result[0]
                            except MySQLError as count_error:
                                # If COUNT fails, try to estimate from information_schema
                                self.logger.warning(
                                    WARNING_COUNT_FAILED_USING_ESTIMATE.format(table_name=table_name, error=count_error))
                                await cursor.execute(
                                    "SELECT TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s",
                                    (request.database, table_name)
                                )
                                estimate_result = await cursor.fetchone()
                                total_count = estimate_result[0] if estimate_result else 0

                            # Fetch data with pagination
                            data_query = f"SELECT * FROM `{table_name}` LIMIT %s OFFSET %s;"
                            await cursor.execute(data_query, (limit, offset))
                            rows = await cursor.fetchall()

                            # Convert rows to dictionaries
                            table_data = []
                            for row in rows:
                                row_dict = {}
                                for i, value in enumerate(row):
                                    column_name = column_names[i]
                                    # Convert None to empty string for JSON serialization
                                    row_dict[column_name] = str(value) if value is not None else ""
                                table_data.append(row_dict)

                            return table_data, total_count

                except MySQLError as e:
                    last_error = e
                    # Retry on transient errors for serverless databases
                    if attempt < max_retries - 1 and e.errno in [2003, 2002, 2006, 2013]:
                        self.logger.warning(ERROR_TRANSIENT_MYSQL_ERROR_RETRYING.format(errno=e.errno))
                        continue
                    raise  # Re-raise if not retryable or last attempt

                except Exception as e:
                    last_error = e
                    raise  # Don't retry on non-MySQL errors

            # If we get here, all retries failed
            error_msg = ERROR_FAILED_TO_FETCH_DATA_AFTER_RETRIES.format(table_name=table_name, max_retries=max_retries)
            self.logger.error(f"{error_msg}: {str(last_error)}")
            raise DatabaseConnectionException(
                message=error_msg,
                error_code="TABLE_DATA_FETCH_ERROR",
                details={"error_type": type(last_error).__name__, "error_message": str(last_error),
                         "table_name": table_name, "attempts": max_retries}
            )
        finally:
            # Ensure cursor is closed (connection is handled by context manager)
            pass

    async def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """Get table schema information including column details for MySQL.

        Retrieves comprehensive schema information for a MySQL table including
        column names, data types, nullability, default values, primary keys,
        and foreign keys.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the table to fetch schema from.

        Returns:
            list: List of column schema dictionaries, each containing:
                - column_name (str): Name of the column
                - data_type (str): MySQL data type
                - is_nullable (bool): Whether column allows NULL values
                - column_default (str): Default value as string, or empty string
                - ordinal_position (int): Column position (1-based)
                - column_key (str): "PK" for primary key, "FK" for foreign key,
                    empty string otherwise

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails.
        """
        cursor = None
        try:
            config = self.create_connection_config(request)

            # Use connection helper (handles pooling automatically)
            async with self._get_connection(config, request) as conn:
                async with conn.cursor() as cursor:

                    # Get detailed column information including key constraints
                    schema_query = """
                    SELECT 
                        c.COLUMN_NAME,
                        c.DATA_TYPE,
                        c.IS_NULLABLE,
                        c.COLUMN_DEFAULT,
                        c.ORDINAL_POSITION,
                        CASE 
                            WHEN kcu.CONSTRAINT_NAME = 'PRIMARY' THEN 'PK'
                            WHEN kcu.CONSTRAINT_NAME IS NOT NULL THEN 'FK'
                            ELSE ''
                        END as COLUMN_KEY
                    FROM information_schema.COLUMNS c
                    LEFT JOIN information_schema.KEY_COLUMN_USAGE kcu 
                        ON c.TABLE_SCHEMA = kcu.TABLE_SCHEMA 
                        AND c.TABLE_NAME = kcu.TABLE_NAME 
                        AND c.COLUMN_NAME = kcu.COLUMN_NAME
                    WHERE c.TABLE_SCHEMA = %s AND c.TABLE_NAME = %s
                    ORDER BY c.ORDINAL_POSITION;
                    """
                    await cursor.execute(schema_query, (request.database, table_name))
                    columns = await cursor.fetchall()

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
                            "column_name": col[0],
                            "data_type": col[1],
                            "is_nullable": col[2] == "YES",
                            "column_default": str(col[3]) if col[3] is not None else "",
                            "ordinal_position": col[4],
                            "column_key": col[5]
                        }
                        schema_data.append(column_info)

                    return schema_data

        except Exception as e:
            self.logger.error(ERROR_FETCHING_SCHEMA_FROM_MYSQL_TABLE.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_SCHEMA.format(table_name=table_name, error=str(e)),
                error_code="TABLE_SCHEMA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "table_name": table_name}
            )
        finally:
            pass
