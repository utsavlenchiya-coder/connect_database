"""
Base Database Service

This module defines the abstract base class for all database services,
providing common functionality and enforcing consistent interfaces.
"""

import ipaddress
import logging
import socket
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseConnectionInfo,
    ConnectionStatus
)
from app.core.constants import (
    ERROR_HOST_ADDRESS_CANNOT_BE_EMPTY,
    ERROR_USERNAME_CANNOT_BE_EMPTY,
    ERROR_PASSWORD_CANNOT_BE_EMPTY,
    ERROR_DATABASE_NAME_CANNOT_BE_EMPTY,
    ERROR_PORT_RANGE
)
from app.core.exceptions import DatabaseConnectionException


class BaseDatabaseService(ABC):
    """
    Abstract base class for database connection services.
    
    Provides common functionality and enforces consistent interfaces
    across all database service implementations.
    """

    def __init__(self, default_timeout: int = 5):
        """
        Initialize the database service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds
        """
        self.default_timeout = default_timeout
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
        """
        Test database connection with the provided credentials.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request parameters
            
        Returns:
            DatabaseConnectionResponse: Connection test result
            
        Raises:
            DatabaseConnectionException: If connection fails
        """
        pass

    @abstractmethod
    def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
        """
        Create a connection string for the database.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request parameters
            
        Returns:
            str: Connection string
        """
        pass

    def is_local_database(self, host: str) -> bool:
        """
        Check if the database is on a local/private network.
        
        Detects local databases by checking:
        1. Explicit localhost identifiers (localhost, 127.0.0.1, ::1, 0.0.0.0)
        2. Private IP address ranges (RFC 1918: 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
        3. Loopback and link-local addresses
        4. .local domain suffix (mDNS/Bonjour)
        5. DNS resolution to private IP addresses
        
        Args:
            host (str): Database host address (IP or hostname)
            
        Returns:
            bool: True if the host is on a local/private network, False otherwise
        """
        if not host:
            return False

        host_lower = host.lower().strip()

        # 1. Check explicit localhost identifiers
        if host_lower in ['localhost', '127.0.0.1', '::1', '0.0.0.0', '::']:
            return True

        # 2. Check .local domain suffix (mDNS/Bonjour)
        if host_lower.endswith('.local'):
            return True

        # 3. Check if it's a direct IP address
        try:
            ip = ipaddress.ip_address(host)
            # Check if private IP (RFC 1918), loopback, or link-local
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                return True
        except ValueError:
            # Not a valid IP address, it's a hostname - continue to DNS resolution
            pass

        # 4. Try to resolve hostname to IP and check if private
        try:
            resolved_ip = socket.gethostbyname(host)
            ip = ipaddress.ip_address(resolved_ip)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                return True
        except (socket.gaierror, socket.error, ValueError):
            # DNS resolution failed or invalid - assume remote
            pass

        # 5. If none of the above, not local
        return False

    @abstractmethod
    def is_serverless_database(self, host: str) -> bool:
        """
        Check if the database is a serverless/cloud database.
        
        Args:
            host (str): Database host address
            
        Returns:
            bool: True if serverless database, False otherwise
        """
        pass

    def _create_connection_info(self, request: DatabaseConnectionRequest, ssl_enabled: bool) -> DatabaseConnectionInfo:
        """
        Create connection info object from request.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
            ssl_enabled (bool): Whether SSL is enabled
            
        Returns:
            DatabaseConnectionInfo: Connection information
        """
        return DatabaseConnectionInfo(
            host=request.host,
            port=request.port,
            database=request.database,
            username=request.username,
            ssl_enabled=ssl_enabled,
            timeout=request.timeout or self.default_timeout
        )

    def _create_success_response(
            self,
            request: DatabaseConnectionRequest,
            message: str,
            response_time_ms: float,
            ssl_enabled: bool
    ) -> DatabaseConnectionResponse:
        """
        Create a successful connection response.
        
        Args:
            request (DatabaseConnectionRequest): Original connection request
            message (str): Success message
            response_time_ms (float): Response time in milliseconds
            ssl_enabled (bool): Whether SSL was used
            
        Returns:
            DatabaseConnectionResponse: Success response
        """
        return DatabaseConnectionResponse(
            success=True,
            status=ConnectionStatus.SUCCESS,
            message=message,
            connection_info=self._create_connection_info(request, ssl_enabled),
            response_time_ms=response_time_ms,
            timestamp=datetime.now(timezone.utc)
        )

    def _create_error_response(
            self,
            message: str,
            error_code: str,
            response_time_ms: float,
            error_details: Optional[Dict[str, Any]] = None
    ) -> DatabaseConnectionResponse:
        """
        Create an error connection response.
        
        Args:
            message (str): Error message
            error_code (str): Error code
            response_time_ms (float): Response time in milliseconds
            error_details (Optional[Dict[str, Any]]): Additional error details
            
        Returns:
            DatabaseConnectionResponse: Error response
        """
        return DatabaseConnectionResponse(
            success=False,
            status=ConnectionStatus.FAILED,
            message=message,
            error_code=error_code,
            error_details=error_details,
            response_time_ms=response_time_ms,
            timestamp=datetime.now(timezone.utc)
        )

    def _measure_connection_time(self, start_time: float) -> float:
        """
        Calculate connection time in milliseconds.
        
        Args:
            start_time (float): Start time from time.time()
            
        Returns:
            float: Connection time in milliseconds
        """
        return (time.time() - start_time) * 1000

    def _validate_request(self, request: DatabaseConnectionRequest) -> None:
        """
        Validate connection request parameters.
        
        Args:
            request (DatabaseConnectionRequest): Connection request to validate
            
        Returns:
            None: This method validates and raises exceptions if validation fails
            
        Raises:
            DatabaseConnectionException: If validation fails
        """
        if not request.host.strip():
            raise DatabaseConnectionException(
                ERROR_HOST_ADDRESS_CANNOT_BE_EMPTY,
                "INVALID_HOST",
                {"field": "host", "value": request.host}
            )

        # For SQLite, only host (file path) is required
        if request.database_type == "sqlite":
            return

        # For other databases, validate standard fields
        if not request.username.strip():
            raise DatabaseConnectionException(
                ERROR_USERNAME_CANNOT_BE_EMPTY,
                "INVALID_USERNAME",
                {"field": "username", "value": request.username}
            )

        if not request.password.strip():
            raise DatabaseConnectionException(
                ERROR_PASSWORD_CANNOT_BE_EMPTY,
                "INVALID_PASSWORD",
                {"field": "password"}
            )

        # For Elasticsearch, database field is optional (uses indices)
        # For Neo4j, database field is optional (defaults to 'neo4j')
        if request.database_type not in ["elasticsearch", "neo4j"]:
            if not request.database.strip():
                raise DatabaseConnectionException(
                    ERROR_DATABASE_NAME_CANNOT_BE_EMPTY,
                    "INVALID_DATABASE",
                    {"field": "database", "value": request.database}
                )

        if request.port <= 0 or request.port > 65535:
            raise DatabaseConnectionException(
                ERROR_PORT_RANGE,
                "INVALID_PORT",
                {"field": "port", "value": request.port}
            )

    def _log_connection_attempt(self, request: DatabaseConnectionRequest) -> None:
        """
        Log connection attempt for monitoring and debugging.
        
        Args:
            request (DatabaseConnectionRequest): Connection request being attempted
            
        Returns:
            None: This method logs and returns nothing
        """
        self.logger.info(
            f"Attempting {request.database_type} connection to {request.host}:{request.port}/{request.database} "
            f"as user {request.username}"
        )

    def _log_connection_result(self, success: bool, message: str, response_time_ms: float) -> None:
        """
        Log connection result for monitoring and debugging.
        
        Args:
            success (bool): Whether connection was successful
            message (str): Result message
            response_time_ms (float): Response time in milliseconds
            
        Returns:
            None: This method logs and returns nothing
        """
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(
            f"Connection {status}: {message} (Response time: {response_time_ms:.2f}ms)"
        )

    @abstractmethod
    def get_tables(self, request: DatabaseConnectionRequest) -> list:
        """
        Get list of tables from the database.

        Args:
            request (DatabaseConnectionRequest): Database connection request parameters

        Returns:
            list: List of tables with metadata

        Raises:
            DatabaseConnectionException: If connection fails
        """
        pass

    @abstractmethod
    def get_table_data(self, request: DatabaseConnectionRequest, table_name: str, limit: int = 10, offset: int = 0) -> \
    Tuple[list, int]:
        """
        Get actual data from a specific table with pagination support.

        Args:
            request (DatabaseConnectionRequest): Database connection request parameters
            table_name (str): Name of the table to fetch data from
            limit (int): Maximum number of rows to return
            offset (int): Number of rows to skip

        Returns:
            Tuple[list, int]: Tuple containing (list of table rows, total count)

        Raises:
            DatabaseConnectionException: If connection fails
        """
        pass

    @abstractmethod
    def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """
        Get table schema information including column details.

        Args:
            request (DatabaseConnectionRequest): Database connection request parameters
            table_name (str): Name of the table to fetch schema from

        Returns:
            list: List of column schema information with details like:
                - column_name: Name of the column
                - data_type: Data type of the column
                - is_nullable: Whether the column allows NULL values
                - column_default: Default value for the column
                - column_key: Key type (PK, FK, etc.)
                - ordinal_position: Position of the column in the table

        Raises:
            DatabaseConnectionException: If connection fails
        """
        pass
