"""
Elasticsearch Database Service

This module provides Elasticsearch-specific database connection functionality
with comprehensive error handling and support for various Elasticsearch deployments
including cloud providers like Bonsai, Elastic Cloud, AWS OpenSearch, and local installations.

File Purpose:
    - Provides connection testing for Elasticsearch clusters
    - Supports both serverless (Bonsai) and local Elasticsearch instances
    - Handles SSL/TLS connections with and without certificates
    - Implements index management and data retrieval operations

Code Explanation:
    - ElasticsearchService: Main service class inheriting from BaseDatabaseService
    - Supports HTTPS connections for serverless (port 443) and local (port 9200)
    - Implements automatic SSL detection based on host and port
    - Provides index listing, document retrieval, and schema information
    - Comprehensive error handling for Elasticsearch-specific errors
"""

import logging
import os
import ssl
import time
import warnings
from typing import Dict, Any, Optional, Tuple, List

import httpx
import requests
from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.registry import register_driver
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType,
)
from app.core.constants import (
    ERROR_SSL_CONNECTION_CLOUD,
    ERROR_SSL_CERTIFICATE_ERROR,
    ERROR_HOST_UNREACHABLE,
    ERROR_CONNECTION_ERROR,
    ERROR_ELASTICSEARCH_INDEX_NOT_FOUND,
    ERROR_ELASTICSEARCH_SEARCH_FAILED,
    ERROR_ELASTICSEARCH_INSERT_FAILED,
    ERROR_CONNECTION_REFUSED,
    ERROR_CONNECTION_TIMEOUT,
    SUCCESS_CONNECTED_ELASTICSEARCH,
    SUCCESS_CONNECTED_ELASTICSEARCH_CLOUD,
    ERROR_FAILED_TO_UPDATE_DOCUMENTS,
    ERROR_FAILED_TO_UPDATE_DOCUMENT,
    ERROR_FAILED_TO_INSERT_DOCUMENT,
    ERROR_FAILED_TO_INSERT_DOCUMENT_BOTH,
    ERROR_ELASTICSEARCH_UPDATE_FAILED,
    ERROR_UNEXPECTED_ERROR,
    ERROR_AUTHENTICATION_FAILED,
    ERROR_FAILED_TO_FETCH_INDICES,
    ERROR_FAILED_TO_FETCH_DATA_FROM_INDEX,
    ERROR_FAILED_TO_FETCH_MAPPING_FROM_INDEX,
    ERROR_FAILED_TO_FETCH_TABLE_DATA_USING_REQUESTS,
    ERROR_ELASTICSEARCH_ERROR,
    CONTENT_TYPE_JSON,
    ACCEPT_JSON,
    CONTENT_TYPE_HEADER,
    ERROR_NOT_SUPPORTED,
    ERROR_CLOSING_ELASTICSEARCH_CONNECTION,
    WARNING_CERTIFICATE_FILE_NOT_FOUND,
    WARNING_FAILED_CREATE_CLIENT_COMPATIBILITY,
    WARNING_FAILED_GET_CLUSTER_INFO,
    ERROR_PING_ALSO_FAILED,
    ERROR_FETCHING_INDICES_ELASTICSEARCH,
    WARNING_ES_COMPATIBILITY_ISSUE_COUNT,
    WARNING_ES_COMPATIBILITY_ISSUE_SEARCH,
    ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX,
    ERROR_FETCHING_MAPPING_ELASTICSEARCH_INDEX,
    WARNING_ES_CLIENT_COMPATIBILITY_ISSUE,
    ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED_GENERIC,
    ERROR_EXTRACTING_AGGREGATION_RESULTS,
    ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX_NAME,
    ERROR_INDIVIDUAL_DOCUMENT_UPDATE_FAILED,
    WARNING_ES_CLIENT_UPDATE_BY_QUERY_FAILED,
    ERROR_REQUESTS_FALLBACK_FAILED,
    ERROR_ELASTICSEARCH_API_ERROR_INSERT,
    WARNING_ERROR_CLOSING_ELASTICSEARCH_CLIENT,
    WARNING_NO_AGGREGATIONS_FOUND,
    WARNING_UNKNOWN_AGGREGATION_FORMAT,
    WARNING_BONSAI_FREE_TIER_LIMITATION_DETECTED,
    WARNING_BONSAI_FREE_TIER_DETECTED_FALLBACK,
    WARNING_BONSAI_FREE_TIER_LIMITATION_REQUESTS,
    WARNING_BONSAI_FREE_TIER_LIMITATION_RESPONSE_TEXT,
    ERROR_FAILED_TO_UPDATE_DOCUMENT,
    WARNING_FAILED_CREATE_CLIENT_COMPATIBILITY,
    WARNING_CERTIFICATE_FILE_NOT_FOUND,
    ERROR_ELASTICSEARCH_UPDATE_EXECUTION_FAILED_MESSAGE,
    ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI
)
from app.core.connection_pool import get_connection_pool_manager
from app.core.exceptions import DatabaseConnectionException
import elastic_transport
from elasticsearch import Elasticsearch, exceptions as es_exceptions
from requests.auth import HTTPBasicAuth


class BonsaiFreeTierLimitation(Exception):
    """Raised when Bonsai free tier forbids update_by_query operations.
    
    Bonsai's free tier does not support the _update_by_query API endpoint.
    This exception is raised when such an operation is attempted, allowing
    the code to fall back to individual document updates.
    """
    pass


@register_driver(DatabaseType.ELASTICSEARCH)
class ElasticsearchService(BaseDatabaseService):
    """Elasticsearch database connection service.
    
    Provides comprehensive Elasticsearch connection testing with support for:
    - Serverless Elasticsearch services (Bonsai, Elastic Cloud)
    - Local Elasticsearch installations with or without SSL
    - AWS OpenSearch Service
    - SSL/TLS connections with certificate verification
    - Connection pooling and timeout handling
    - Detailed error reporting
    - Compatibility handling for Elasticsearch 7.x and 8.x
    """

    def __init__(self, default_timeout: int = 5):
        """Initialize Elasticsearch service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds.
                Used when no timeout is specified in connection requests.
                Defaults to 5 seconds.
        """
        super().__init__(default_timeout)
        self.logger = logging.getLogger(__name__)

    def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
        """
        Test Elasticsearch connection with comprehensive error handling.
        
        This method attempts to establish a connection to an Elasticsearch cluster,
        performs a ping test, and retrieves cluster information to verify connectivity.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request parameters:
                - host (str): Elasticsearch host address
                - port (int): Elasticsearch port (443 for serverless, 9200 for local)
                - username (str): Elasticsearch username
                - password (str): Elasticsearch password
                - ssl (bool, optional): Whether to use SSL (auto-detected if not specified)
            
        Returns:
            DatabaseConnectionResponse: Connection test result with detailed information
                - success: Whether connection was successful
                - status: Connection status (SUCCESS/FAILED)
                - message: Human-readable message
                - connection_info: Connection details
                - response_time_ms: Time taken for connection
            
        Raises:
            DatabaseConnectionException: If connection fails
        """
        start_time = time.time()

        try:
            # Validate request and setup
            self._validate_request(request)
            self._log_connection_attempt(request)
            self._validate_certificate_for_local_installation(request)

            # Determine if SSL should be used and create client
            ssl_enabled = self._determine_ssl_usage(request)
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Test connection and get cluster info
            cluster_info = self._test_elasticsearch_connection(es_client, request)

            # Log successful connection and return response
            response_time_ms = self._measure_connection_time(start_time)
            message = self._create_success_message(request.host, cluster_info)
            self._log_connection_result(True, message, response_time_ms)

            return self._create_success_response(request, message, response_time_ms, ssl_enabled)

        except es_exceptions.AuthenticationException as e:
            return self._handle_authentication_error(e, request, start_time)
        except es_exceptions.ConnectionError as e:
            return self._handle_connection_error(e, request, start_time)
        except es_exceptions.ConnectionTimeout as e:
            return self._handle_timeout_error(e, request, start_time)
        except DatabaseConnectionException as e:
            return self._handle_database_connection_error(e, request, start_time)
        except (es_exceptions.TransportError, es_exceptions.ApiError) as e:
            return self._handle_elasticsearch_error(e, request, start_time)
        except Exception as e:
            return self._handle_unexpected_error(e, request, start_time)
        finally:
            # Client is cached/shared via connection pool, DO NOT close it here
            pass

    def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
        """Create Elasticsearch connection string.
        
        Generates an Elasticsearch connection URL with masked password for
        logging purposes. Uses https:// for SSL connections, http:// otherwise.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, and SSL settings.
        
        Returns:
            str: Elasticsearch connection URL in the format
                "{scheme}://{username}:***@{host}:{port}" with password masked.
        """
        ssl_enabled = self._determine_ssl_usage(request)
        scheme = "https" if ssl_enabled else "http"

        # Build connection string
        conn_str = f"{scheme}://{request.username}:***@{request.host}:{request.port}"

        return conn_str

    def is_serverless_database(self, host: str) -> bool:
        """Check if the Elasticsearch instance is serverless/cloud-based.
        
        Detects cloud-based Elasticsearch services by checking the host address
        for known cloud provider indicators such as bonsaisearch.net,
        elastic-cloud.com, AWS OpenSearch, etc.
        
        First checks if the host is local/private, then checks for specific
        cloud provider indicators. This prevents false positives from generic
        keywords and ensures local databases are correctly identified.
        
        Args:
            host (str): Elasticsearch host address to check for cloud indicators.
        
        Returns:
            bool: True if the host appears to be a serverless/cloud Elasticsearch
                instance, False for traditional installations or local databases.
        """
        # First check if it's a local/private database
        if self.is_local_database(host):
            return False

        # Then check for specific cloud provider indicators
        # Removed generic keywords like 'cloud', 'serverless', 'azure.com', 'gcp.com'
        # to prevent false positives
        serverless_indicators = [
            'bonsaisearch.net',
            'elastic-cloud.com',
            'es.amazonaws.com',
            'opensearch',
            'cloud.elastic.co',
            'found.io',
            'elasticcloud',
            '.amazonaws.com',  # AWS OpenSearch Service
            '.elastic.co'  # Elastic Cloud
        ]

        host_lower = host.lower()
        return any(indicator in host_lower for indicator in serverless_indicators)

    def _determine_ssl_usage(self, request: DatabaseConnectionRequest) -> bool:
        """Determine if SSL should be used for the connection.
        
        Auto-detects SSL requirements based on host address and port number.
        Uses intelligent detection that doesn't assume SSL for local databases.
        
        SSL is automatically enabled for:
        - Serverless/cloud instances (Bonsai, Elastic Cloud, etc.)
        - Port 443 (standard HTTPS port)
        
        SSL is NOT forced for local databases, allowing HTTP connections
        for local development setups.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                with host, port, and optional explicit SSL setting.
        
        Returns:
            bool: True if SSL should be used, False otherwise. Returns the
                explicit SSL setting if provided, otherwise auto-detects based
                on host and port.
        """
        # If explicitly specified, use that value
        if request.ssl is not None:
            return request.ssl

        # Cloud/serverless instances require SSL
        if self.is_serverless_database(request.host):
            return True

        # Port 443 always uses SSL (standard HTTPS port)
        if int(request.port) == 443:
            return True

        # For local databases, default to no SSL (allows HTTP connections)
        # This fixes the issue where local Elasticsearch on port 9200 was
        # incorrectly forced to use SSL, causing connection failures
        if self.is_local_database(request.host):
            return False

        # Default to non-SSL for other cases (unknown setups)
        # User can explicitly set SSL if needed
        return False

    def _create_elasticsearch_client(
            self,
            request: DatabaseConnectionRequest,
            ssl_enabled: bool
    ) -> Elasticsearch:
        """Create Elasticsearch client with appropriate configuration.
        
        Creates an Elasticsearch client with compatibility settings for
        Elasticsearch 7.x and 8.x. Handles SSL configuration, certificate
        verification, and forces 7.x compatibility mode for cloud providers.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, timeout,
                and certificate_path.
            ssl_enabled (bool): Whether SSL/TLS should be enabled for the
                connection. Affects scheme and SSL context configuration.
        
        Returns:
            Elasticsearch: Configured Elasticsearch client with compatibility
                settings. The client is patched to skip product checks for
                better compatibility with cloud providers.
        """
        # Build connection URL
        scheme = "https" if ssl_enabled else "http"
        host_url = f"{scheme}://{request.host}:{request.port}"

        # Log SSL detection for debugging
        self.logger.info(
            f"Elasticsearch SSL configuration: ssl_enabled={ssl_enabled}, "
            f"scheme={scheme}, port={request.port}, host={request.host}"
        )
        self.logger.info(
            f"SSL determination details: explicit_ssl={request.ssl}, "
            f"is_serverless={self.is_serverless_database(request.host)}, "
            f"port_443={int(request.port) == 443}, port_9200={int(request.port) == 9200}"
        )

        # For elasticsearch-py 8.x, use dictionary format for hosts
        # The 'scheme' parameter (https/http) determines SSL, no need for 'use_ssl'
        hosts = [{
            'host': request.host,
            'port': int(request.port),
            'scheme': scheme
        }]

        # Base configuration
        config = {
            "hosts": hosts,
            "basic_auth": (request.username, request.password),  # NOSONAR
            "request_timeout": request.timeout or self.default_timeout,
            "max_retries": 3,
            "retry_on_timeout": True,
            "http_compress": False,
            # Force Elasticsearch 7.x compatibility (remove v8 headers)
            "api_key": None,  # Prevent v8 header injection
            "headers": {
                "Content-Type": CONTENT_TYPE_JSON,
                "Accept": ACCEPT_JSON
            },  # Override v8 default headers
        }

        self.logger.debug(f"Creating Elasticsearch client with URL: {host_url}")

        # Create client without strict product check for compatibility with cloud providers
        # This allows connection to Elasticsearch 7.x clusters from 8.x client
        try:
            # Try with product check disabled for better compatibility
            warnings.filterwarnings('ignore', message='.*verify_certs.*')
            warnings.filterwarnings('ignore', message='.*Elasticsearch.*')
            warnings.filterwarnings('ignore', message='.*SSL.*')
            warnings.filterwarnings('ignore', message='.*Content-Type.*')

            # SSL/TLS configuration: Use ssl_context when SSL is enabled
            # NOTE: ssl_context cannot be combined with other TLS options (verify_certs, ca_certs, etc.)
            if ssl_enabled:
                # Load custom certificate if provided (for local/self-signed certificates)
                if request.certificate_path and os.path.exists(request.certificate_path):
                    # For self-signed certificates, create a context that ONLY trusts the provided certificate
                    # This prevents "self-signed certificate in certificate chain" errors
                    # by not loading system CA bundle which would try to verify the full chain
                    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    # Load ONLY the provided certificate (don't use system CA bundle)
                    ssl_context.load_verify_locations(cafile=request.certificate_path)
                    # Disable hostname checking (self-signed certs don't match hostname)
                    ssl_context.check_hostname = False
                    # Require certificate verification but only against the provided CA cert
                    ssl_context.verify_mode = ssl.CERT_REQUIRED
                    self.logger.debug(
                        f"Using custom certificate (self-signed): {request.certificate_path} (hostname check disabled)")
                else:
                    # For cloud/standard certificates, use default context with strict verification
                    ssl_context = ssl.create_default_context()
                    ssl_context.check_hostname = True
                    ssl_context.verify_mode = ssl.CERT_REQUIRED
                    if request.certificate_path and not os.path.exists(request.certificate_path):
                        self.logger.warning(
                            WARNING_CERTIFICATE_FILE_NOT_FOUND.format(cert_path=request.certificate_path))

                # Set ssl_context (this is the ONLY SSL option we set - no verify_certs, ca_certs, etc.)
                config["ssl_context"] = ssl_context

            # Use connection pool to get cached client
            pool_manager = get_connection_pool_manager()
            # The "get_pool" method for elasticsearch returns the client instance directly
            client = pool_manager.get_pool("elasticsearch", config)
            
            # Patch the client to skip product check and force 7.x compatibility
            # Applying this multiple times to a cached client is safe (idempotent)
            client._verified_elasticsearch = True
            client._product_check_disabled = True

            return client
        except Exception as e:
            self.logger.warning(WARNING_FAILED_CREATE_CLIENT_COMPATIBILITY.format(error=e))
            # Fallback to standard client creation if pool fails
            return Elasticsearch(**config)

    def _parse_connection_error(
            self,
            error: es_exceptions.ConnectionError,
            host: str,
            port: int
    ) -> Dict[str, Any]:
        """Parse Elasticsearch connection error and provide meaningful information.
        
        Analyzes Elasticsearch connection errors and categorizes them into
        specific types: connection refused, SSL/TLS errors, host unreachable,
        or generic connection errors. Provides helpful suggestions for each type.
        
        Args:
            error (es_exceptions.ConnectionError): Elasticsearch connection error
                exception object.
            host (str): Elasticsearch host address where the error occurred.
            port (int): Elasticsearch port number where the error occurred.
        
        Returns:
            Dict[str, Any]: Dictionary containing parsed error information:
                - message (str): Human-readable error message
                - error_code (str): Machine-readable error code
                - details (Dict): Additional error details including error_type,
                    host, port, suggestion, and original_error
        """
        error_str = str(error).lower()

        # Connection refused
        if 'connection refused' in error_str or 'refused' in error_str:
            return {
                "message": ERROR_CONNECTION_REFUSED,
                "error_code": "CONNECTION_REFUSED",
                "details": {
                    "error_type": "connection_refused",
                    "host": host,
                    "port": port,
                    "suggestion": "Check if Elasticsearch is running and accessible",
                    "original_error": str(error)
                }
            }

        # SSL/TLS errors
        if 'ssl' in error_str or 'certificate' in error_str or 'tls' in error_str:
            if self.is_serverless_database(host):
                return {
                    "message": ERROR_SSL_CONNECTION_CLOUD,
                    "error_code": "SSL_ERROR_CLOUD",
                    "details": {
                        "error_type": "ssl_error",
                        "host": host,
                        "port": port,
                        "cloud_database": True,
                        "suggestion": "Verify SSL settings and credentials",
                        "original_error": str(error)
                    }
                }
            else:
                return {
                    "message": ERROR_SSL_CERTIFICATE_ERROR,
                    "error_code": "SSL_CERTIFICATE_ERROR",
                    "details": {
                        "error_type": "ssl_certificate_error",
                        "host": host,
                        "port": port,
                        "suggestion": "Check certificate path and validity",
                        "original_error": str(error)
                    }
                }

        # Hostname resolution errors
        if 'resolve' in error_str or 'getaddrinfo' in error_str or 'name or service not known' in error_str:
            return {
                "message": ERROR_HOST_UNREACHABLE,
                "error_code": "HOST_UNREACHABLE",
                "details": {
                    "error_type": "host_unreachable",
                    "host": host,
                    "port": port,
                    "suggestion": "Check hostname and network connectivity",
                    "original_error": str(error)
                }
            }

        # Generic connection error
        return {
            "message": ERROR_CONNECTION_ERROR.format(error=str(error)),
            "error_code": "CONNECTION_ERROR",
            "details": {
                "error_type": "connection_error",
                "host": host,
                "port": port,
                "original_error": str(error)
            }
        }

    def _validate_certificate_for_local_installation(self, request: DatabaseConnectionRequest) -> None:
        """Validate certificate path for local Elasticsearch installations.
        
        Intelligently handles certificate requirements based on installation type.
        For serverless/cloud Elasticsearch, no certificate is needed. For local
        installations, if a certificate path is provided, it must exist.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                with optional certificate_path field.
    
        Returns:
            None: Validates certificate path if provided, otherwise does nothing.
    
        Raises:
            DatabaseConnectionException: If certificate file path is provided
                but the file doesn't exist. Error code: "CERTIFICATE_FILE_NOT_FOUND".
        """
        # Only validate certificate file existence if a path is provided
        # Don't require certificate for local installations - driver will handle it gracefully
        if request.certificate_path:
            if not os.path.exists(request.certificate_path):
                raise DatabaseConnectionException(
                    f"Certificate file not found at {request.certificate_path}",
                    "CERTIFICATE_FILE_NOT_FOUND",
                    {
                        "host": request.host,
                        "port": request.port,
                        "certificate_path": request.certificate_path,
                        "suggestion": (
                            "Verify the certificate file path is correct or "
                            "provide None to use default certificate handling"
                        )
                    }
                )

    def _test_elasticsearch_connection(self, es_client: Elasticsearch, request: DatabaseConnectionRequest) -> Optional[
        Dict]:
        """Test Elasticsearch connection and retrieve cluster information.
        
        Tests the Elasticsearch connection by attempting to retrieve cluster
        information. Falls back to ping() if info() fails. More reliable than
        ping() for cloud providers.
        
        Args:
            es_client (Elasticsearch): Elasticsearch client to test connection with.
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
        
        Returns:
            Optional[Dict]: Cluster information dictionary containing cluster_name,
                version, etc. Returns minimal cluster_info if only ping succeeds,
                or None if both info() and ping() fail.
        
        Raises:
            DatabaseConnectionException: If both info() and ping() fail, indicating
                the cluster is not responding. Error code: "CLUSTER_UNREACHABLE".
        """
        self.logger.debug(f"Testing Elasticsearch connection to {request.host}:{request.port}")

        # Try to get cluster info (more reliable than ping for cloud providers)
        cluster_info = None
        try:
            cluster_info = es_client.info()
            cluster_name = cluster_info.get('cluster_name', 'unknown')
            self.logger.debug(f"Successfully retrieved cluster info: {cluster_name}")
        except Exception as info_error:
            self.logger.warning(
                WARNING_FAILED_GET_CLUSTER_INFO.format(error_type=type(info_error).__name__, error=str(info_error)))
            # If info() fails, try ping as fallback
            try:
                ping_result = es_client.ping()
                self.logger.debug(f"Ping result: {ping_result}")
                if not ping_result:
                    raise DatabaseConnectionException(
                        "Elasticsearch cluster is not responding",
                        "CLUSTER_UNREACHABLE",
                        {
                            "host": request.host,
                            "port": request.port,
                            "info_error": str(info_error)
                        }
                    )
            except Exception as ping_error:
                self.logger.error(
                    ERROR_PING_ALSO_FAILED.format(error_type=type(ping_error).__name__, error=str(ping_error)))
                raise DatabaseConnectionException(
                    "Elasticsearch cluster is not responding",
                    "CLUSTER_UNREACHABLE",
                    {
                        "host": request.host,
                        "port": request.port,
                        "info_error": str(info_error),
                        "ping_error": str(ping_error)
                    }
                )
            # If ping succeeds, create minimal cluster_info
            cluster_info = {"cluster_name": "unknown", "version": {"number": "unknown"}}

        # Log successful connection details
        if cluster_info:
            version = cluster_info.get('version', {}).get('number', 'unknown')
            cluster_name = cluster_info.get('cluster_name', 'unknown')
            self.logger.debug(
                f"Connected to Elasticsearch cluster '{cluster_name}' version {version}"
            )

        return cluster_info

    def _handle_authentication_error(self, e: es_exceptions.AuthenticationException, request: DatabaseConnectionRequest,
                                     start_time: float) -> DatabaseConnectionResponse:
        """Handle authentication errors.
        
        Creates an error response for Elasticsearch authentication failures
        with appropriate error code and details.
        
        Args:
            e (es_exceptions.AuthenticationException): Elasticsearch authentication
                exception object.
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response containing:
                - success (bool): False
                - status (ConnectionStatus): FAILED
                - message (str): Authentication failure message
                - error_code (str): "AUTHENTICATION_FAILED"
                - error_details (Dict): Error details including error_type, host,
                    port, and original_error
                - response_time_ms (float): Connection attempt duration
        """
        response_time_ms = self._measure_connection_time(start_time)
        error_info = {
            "message": ERROR_AUTHENTICATION_FAILED,
            "error_code": "AUTHENTICATION_FAILED",
            "details": {
                "error_type": "authentication",
                "host": request.host,
                "port": request.port,
                "original_error": str(e)
            }
        }

        self._log_connection_result(False, error_info["message"], response_time_ms)

        return self._create_error_response(
            error_info["message"],
            error_info["error_code"],
            response_time_ms,
            error_info["details"]
        )

    def _handle_connection_error(self, e: es_exceptions.ConnectionError, request: DatabaseConnectionRequest,
                                 start_time: float) -> DatabaseConnectionResponse:
        """Handle connection errors.
        
        Parses Elasticsearch connection errors and creates an appropriate error
        response with detailed information about the connection failure.
        
        Args:
            e (es_exceptions.ConnectionError): Elasticsearch connection error
                exception object.
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response with parsed connection
                error information including error code, message, and details.
        """
        response_time_ms = self._measure_connection_time(start_time)
        error_info = self._parse_connection_error(e, request.host, request.port)

        self._log_connection_result(False, error_info["message"], response_time_ms)

        return self._create_error_response(
            error_info["message"],
            error_info["error_code"],
            response_time_ms,
            error_info["details"]
        )

    def _handle_timeout_error(self, e: es_exceptions.ConnectionTimeout, request: DatabaseConnectionRequest,
                              start_time: float) -> DatabaseConnectionResponse:
        """Handle timeout errors.
        
        Creates an error response for Elasticsearch connection timeout failures
        with timeout information and suggestions.
        
        Args:
            e (es_exceptions.ConnectionTimeout): Elasticsearch connection timeout
                exception object.
            request (DatabaseConnectionRequest): Database connection request
                (used for timeout value and error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response containing:
                - success (bool): False
                - status (ConnectionStatus): FAILED
                - message (str): Connection timeout message
                - error_code (str): "CONNECTION_TIMEOUT"
                - error_details (Dict): Error details including error_type, host,
                    port, timeout value, and original_error
                - response_time_ms (float): Connection attempt duration
        """
        response_time_ms = self._measure_connection_time(start_time)
        error_info = {
            "message": ERROR_CONNECTION_TIMEOUT,
            "error_code": "CONNECTION_TIMEOUT",
            "details": {
                "error_type": "timeout",
                "host": request.host,
                "port": request.port,
                "timeout": request.timeout or self.default_timeout,
                "original_error": str(e)
            }
        }

        self._log_connection_result(False, error_info["message"], response_time_ms)

        return self._create_error_response(
            error_info["message"],
            error_info["error_code"],
            response_time_ms,
            error_info["details"]
        )

    def _handle_database_connection_error(self, e: DatabaseConnectionException, request: DatabaseConnectionRequest,
                                          start_time: float) -> DatabaseConnectionResponse:
        """Handle database connection errors.
        
        Creates an error response from a DatabaseConnectionException, preserving
        the original error message, code, and details.
        
        Args:
            e (DatabaseConnectionException): Database connection exception object
                with message, error_code, and details.
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response with the exception's message,
                error_code, and details preserved.
        """
        response_time_ms = self._measure_connection_time(start_time)
        error_info = {
            "message": e.message,
            "error_code": e.error_code,
            "details": e.details
        }

        self._log_connection_result(False, error_info["message"], response_time_ms)

        return self._create_error_response(
            error_info["message"],
            error_info["error_code"],
            response_time_ms,
            error_info["details"]
        )

    def _handle_elasticsearch_error(self, e: Exception, request: DatabaseConnectionRequest,
                                    start_time: float) -> DatabaseConnectionResponse:
        """Handle Elasticsearch-specific errors.
        
        Creates an error response for Elasticsearch-specific errors (TransportError,
        ApiError, etc.) with error type information.
        
        Args:
            e (Exception): Elasticsearch error exception object (TransportError,
                ApiError, or other Elasticsearch-specific exceptions).
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response containing:
                - success (bool): False
                - status (ConnectionStatus): FAILED
                - message (str): Elasticsearch error message
                - error_code (str): "ELASTICSEARCH_ERROR"
                - error_details (Dict): Error details including error_type, host,
                    port, and original_error
                - response_time_ms (float): Connection attempt duration
        """
        response_time_ms = self._measure_connection_time(start_time)
        error_info = {
            "message": ERROR_ELASTICSEARCH_ERROR.format(error=str(e)),
            "error_code": "ELASTICSEARCH_ERROR",
            "details": {
                "error_type": type(e).__name__,
                "host": request.host,
                "port": request.port,
                "original_error": str(e)
            }
        }

        self._log_connection_result(False, error_info["message"], response_time_ms)

        return self._create_error_response(
            error_info["message"],
            error_info["error_code"],
            response_time_ms,
            error_info["details"]
        )

    def _handle_unexpected_error(self, e: Exception, request: DatabaseConnectionRequest,
                                 start_time: float) -> DatabaseConnectionResponse:
        """Handle unexpected errors.
        
        Creates an error response for unexpected exceptions that don't match
        any specific error category. Acts as a catch-all error handler.
        
        Args:
            e (Exception): Unexpected exception object of any type.
            request (DatabaseConnectionRequest): Database connection request
                (used for error context).
            start_time (float): Start time timestamp for calculating response time
                in milliseconds.
        
        Returns:
            DatabaseConnectionResponse: Error response containing:
                - success (bool): False
                - status (ConnectionStatus): FAILED
                - message (str): Unexpected error message with error details
                - error_code (str): "UNEXPECTED_ERROR"
                - error_details (Dict): Error details including error_type and
                    error_message
                - response_time_ms (float): Connection attempt duration
        """
        response_time_ms = self._measure_connection_time(start_time)
        message = ERROR_UNEXPECTED_ERROR.format(error=str(e))

        self._log_connection_result(False, message, response_time_ms)

        return self._create_error_response(
            message,
            "UNEXPECTED_ERROR",
            response_time_ms,
            {"error_type": type(e).__name__, "error_message": str(e)}
        )

    def _create_success_message(self, host: str, cluster_info: Optional[Dict]) -> str:
        """Create a success message based on connection details.
        
        Generates a human-readable success message for Elasticsearch connection
        attempts, with different messages for cloud vs. local instances.
        
        Args:
            host (str): Elasticsearch host address that was successfully
                connected to.
            cluster_info (Optional[Dict]): Cluster information dictionary from
                Elasticsearch containing cluster_name and version. Can be None
                if cluster info retrieval failed.
        
        Returns:
            str: Success message formatted with cluster name and host information.
                Different messages for cloud vs. local Elasticsearch instances.
        """
        if self.is_serverless_database(host):
            cluster_name = cluster_info.get('cluster_name', 'cloud cluster') if cluster_info else 'cloud cluster'
            return SUCCESS_CONNECTED_ELASTICSEARCH_CLOUD.format(cluster_name=cluster_name, host=host)
        else:
            cluster_name = cluster_info.get('cluster_name', 'local cluster') if cluster_info else 'local cluster'
            return SUCCESS_CONNECTED_ELASTICSEARCH.format(cluster_name=cluster_name, host=host)

    def get_tables(self, request: DatabaseConnectionRequest) -> list:
        """Get list of indices from Elasticsearch cluster.
        
        In Elasticsearch, 'tables' are represented as indices. This method
        retrieves all user indices (excluding system indices starting with '.')
        with metadata including document count, size, health, and status.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
        
        Returns:
            list: List of index dictionaries, each containing:
                - name (str): Index name
                - type (str): Always "index"
                - estimated_rows (int): Number of documents in the index
                - size (str): Index size (human-readable)
                - health (str): Index health status
                - status (str): Index status
                - icon (str): Icon identifier ("index")
        
        Raises:
            DatabaseConnectionException: If connection fails or query execution
                fails. Error code: "INDEX_FETCH_ERROR".
        """
        es_client = None
        try:
            # Create Elasticsearch client
            ssl_enabled = self._determine_ssl_usage(request)
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Get all indices
            indices_response = es_client.cat.indices(format='json', h='index,docs.count,store.size,health,status')

            # Format results
            indices = []
            for index_info in indices_response:
                # Skip system indices (starting with .)
                index_name = index_info.get('index', '')
                if index_name.startswith('.'):
                    continue

                indices.append({
                    "name": index_name,
                    "type": "index",
                    "estimated_rows": int(index_info.get('docs.count', 0) or 0),
                    "size": index_info.get('store.size', '0b'),
                    "health": index_info.get('health', 'unknown'),
                    "status": index_info.get('status', 'unknown'),
                    "icon": "index"
                })

            return indices

        except Exception as e:
            self.logger.error(ERROR_FETCHING_INDICES_ELASTICSEARCH.format(error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_INDICES.format(error=str(e)),
                error_code="INDEX_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e)}
            )
        finally:
            # Client is cached/shared via connection pool, DO NOT close it here
            pass

    def _is_compatibility_error(self, error: Exception) -> bool:
        """Check if error is due to Elasticsearch compatibility issues.
        
        Detects compatibility errors between Elasticsearch 8.x client and
        7.x servers (common with Bonsai and other cloud providers). Checks
        for Content-Type header and "not supported" error messages.
        
        Args:
            error (Exception): Exception object to check for compatibility
                error patterns.
        
        Returns:
            bool: True if the error appears to be a compatibility issue
                (Content-Type header error and "not supported" message),
                False otherwise.
        """
        error_str = str(error)
        return (CONTENT_TYPE_HEADER in error_str and
                ERROR_NOT_SUPPORTED in error_str)

    def _format_document_for_response(self, doc: Dict) -> Dict:
        """Format a single Elasticsearch document for response.
        
        Extracts the document source and adds Elasticsearch metadata fields
        (_id, _index, _score) to the document for API responses.
        
        Args:
            doc (Dict): Document dictionary from Elasticsearch response
                containing _source, _id, _index, and _score fields.
        
        Returns:
            Dict: Formatted document dictionary with all source fields plus
                _id, _index, and _score metadata fields merged into the source.
        """
        source = doc.get('_source', {})
        source['_id'] = doc.get('_id')
        source['_index'] = doc.get('_index')
        source['_score'] = doc.get('_score')
        return source

    def _build_search_body(
            self,
            query_body: Dict,
            limit: int,
            from_param: int,
            is_aggregation: bool
    ) -> Dict:
        """Build search body with pagination.
        
        Adds pagination parameters (size and from) to the Elasticsearch query
        body. Aggregation queries don't use pagination as they return aggregated
        results rather than documents.
        
        Args:
            query_body (Dict): Original Elasticsearch query body dictionary.
            limit (int): Maximum number of results to return (size parameter).
            from_param (int): Number of results to skip (from parameter for
                pagination offset).
            is_aggregation (bool): Whether this is an aggregation query. If True,
                pagination parameters are not added.
        
        Returns:
            Dict: Search body dictionary with pagination parameters added (if not
                an aggregation query). Returns a copy of query_body for aggregations.
        """
        if is_aggregation:
            return query_body.copy()
            
        # Determine size to use
        # If query has explicit size (e.g. "top 5"), use it
        # Otherwise use the requested limit (pagination size)
        final_size = query_body.get("size", limit)
        
        return {
            **query_body,
            "size": final_size,
            "from": from_param
        }

    def _process_aggregation_bucket(self, bucket: Dict) -> Dict:
        """Process a single aggregation bucket into a row.
        
        Converts an Elasticsearch aggregation bucket into a dictionary format
        suitable for API responses. Extracts key, doc_count, and sub-aggregations.
        
        Args:
            bucket (Dict): Aggregation bucket dictionary from Elasticsearch
                containing key, doc_count, and optional sub-aggregations.
        
        Returns:
            Dict: Dictionary representing a row with:
                - key: Bucket key value
                - doc_count: Number of documents in the bucket
                - Additional fields from sub-aggregations (metric aggregations
                    with 'value' or nested aggregations with 'buckets')
        """
        row = {
            'key': bucket.get('key'),
            'doc_count': bucket.get('doc_count', 0)
        }

        # Extract sub-aggregations
        for key, value in bucket.items():
            if key not in ['key', 'doc_count'] and isinstance(value, dict):
                if 'value' in value:
                    row[key] = value['value']
                elif 'buckets' in value:
                    row[f'{key}_count'] = len(value['buckets'])

        return row

    async def get_table_data(
        self,
        request: DatabaseConnectionRequest,
        table_name: str,
        limit: int = 10,
        offset: int = 0
    ) -> Tuple[list, int]:
        """Get actual data from a specific Elasticsearch index with pagination support.
        
        Retrieves paginated documents from an Elasticsearch index with fallback
        mechanism for compatibility issues between Elasticsearch 8.x client and
        7.x servers (common with Bonsai and other cloud providers).
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
            table_name (str): Name of the Elasticsearch index to fetch data from.
            limit (int): Maximum number of documents to return. Defaults to 10.
            offset (int): Number of documents to skip for pagination. Defaults to 0.
        
        Returns:
            Tuple[list, int]: Tuple containing:
                - list: List of document dictionaries, each containing all source
                    fields plus _id, _index, and _score metadata
                - int: Total number of documents in the index
        
        Raises:
            DatabaseConnectionException: If connection fails, index doesn't exist,
                or query execution fails. Falls back to requests library if client
                compatibility issues occur.
        """
        es_client = None
        try:
            # Create Elasticsearch client
            ssl_enabled = self._determine_ssl_usage(request)
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Try to get total count
            try:
                count_response = es_client.count(index=table_name)
                total_count = count_response.get('count', 0)
            except Exception as count_error:
                # If count fails due to compatibility, use requests fallback
                if self._is_compatibility_error(count_error):
                    self.logger.warning(WARNING_ES_COMPATIBILITY_ISSUE_COUNT.format(error=count_error))
                    return await self._get_table_data_with_requests(request, table_name, limit, offset, ssl_enabled)
                raise

            # Fetch documents with pagination
            try:
                search_response = es_client.search(
                    index=table_name,
                    size=limit,
                    from_=offset,
                    query={"match_all": {}}
                )
            except Exception as search_error:
                # If search fails due to compatibility, use requests fallback
                if self._is_compatibility_error(search_error):
                    self.logger.warning(WARNING_ES_COMPATIBILITY_ISSUE_SEARCH.format(error=search_error))
                    return await self._get_table_data_with_requests(request, table_name, limit, offset, ssl_enabled)
                raise

            # Extract documents
            hits = search_response.get('hits', {}).get('hits', [])
            documents = []

            for hit in hits:
                doc = {
                    "_id": hit.get('_id', ''),
                    "_index": hit.get('_index', ''),
                    "_score": hit.get('_score', 0),
                }
                # Merge source fields
                source = hit.get('_source', {})
                doc.update(source)
                documents.append(doc)

            return documents, total_count

        except es_exceptions.NotFoundError:
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_INDEX_NOT_FOUND.format(index_name=table_name),
                error_code="INDEX_NOT_FOUND",
                details={"index_name": table_name}
            )
        except Exception as e:
            self.logger.error(ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_DATA_FROM_INDEX.format(index_name=table_name, error=str(e)),
                error_code="INDEX_DATA_FETCH_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": table_name
                }
            )
        finally:
            # Client is cached/shared via connection pool, DO NOT close it here
            pass

    def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """Get index mapping (schema) information for an Elasticsearch index.
        
        Retrieves field mappings from an Elasticsearch index. In Elasticsearch,
        the schema is represented by index mappings which define field types.
        Returns minimal schema with only field name and type for simplicity.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
            table_name (str): Name of the Elasticsearch index to fetch mapping from.
        
        Returns:
            list: List of field mapping dictionaries, each containing:
                - field_name (str): Name of the field
                - field_type (str): Elasticsearch field type (text, keyword, long, etc.)
        
        Raises:
            DatabaseConnectionException: If connection fails, index doesn't exist,
                or mapping retrieval fails. Error code: "INDEX_NOT_FOUND" or
                "INDEX_MAPPING_FETCH_ERROR".
        """
        es_client = None
        try:
            # Create Elasticsearch client
            ssl_enabled = self._determine_ssl_usage(request)
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Get index mapping
            mapping_response = es_client.indices.get_mapping(index=table_name)

            # Extract mapping for the index
            index_mapping = mapping_response.get(table_name, {}).get('mappings', {})
            properties = index_mapping.get('properties', {})

            # Convert to minimal Elasticsearch schema format - only essential information
            schema_data = []

            for field_name, field_info in properties.items():
                field_type = field_info.get('type', 'unknown')

                # Minimal schema for Elasticsearch - only field name and type
                schema_data.append({
                    "field_name": field_name,
                    "field_type": field_type
                })

            return schema_data

        except es_exceptions.NotFoundError:
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_INDEX_NOT_FOUND.format(index_name=table_name),
                error_code="INDEX_NOT_FOUND",
                details={"index_name": table_name}
            )
        except Exception as e:
            self.logger.error(ERROR_FETCHING_MAPPING_ELASTICSEARCH_INDEX.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_MAPPING_FROM_INDEX.format(index_name=table_name, error=str(e)),
                error_code="INDEX_MAPPING_FETCH_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": table_name
                }
            )
        finally:
            # Client is cached/shared via connection pool, DO NOT close it here
            pass

    def execute_elasticsearch_query(self, request: DatabaseConnectionRequest, index_name: str,
                                    query_body: Dict[str, Any], page: int = 1, limit: int = 10):
        """Execute an Elasticsearch DSL query and return results.
        
        Executes an Elasticsearch query DSL and returns paginated results.
        Handles both document queries and aggregation queries, with fallback
        to requests library for compatibility issues.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
            index_name (str): Name of the Elasticsearch index to query.
            query_body (Dict[str, Any]): Elasticsearch DSL query body containing
                query, aggregations, etc.
            page (int): Page number for pagination (1-based). Defaults to 1.
            limit (int): Number of documents per page. Defaults to 10.
        
        Returns:
            Tuple[List[Dict[str, Any]], int]: Tuple containing:
                - data_list: List of documents or aggregation buckets, formatted
                    for API response
                - total_count: Total number of documents matching the query, or
                    number of aggregation buckets
        
        Raises:
            DatabaseConnectionException: If query execution fails. Falls back
                to requests library if client compatibility issues occur.
        """
        try:
            # Determine SSL usage
            ssl_enabled = self._determine_ssl_usage(request)

            # Create Elasticsearch client
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Calculate from parameter for pagination
            from_param = (page - 1) * limit

            # Check if this is an aggregation query
            has_aggs = "aggs" in query_body or "aggregations" in query_body
            is_aggregation_query = has_aggs and query_body.get("size") == 0

            # Build search body with pagination
            search_body = self._build_search_body(query_body, limit, from_param, is_aggregation_query)

            query_type = "aggregation" if is_aggregation_query else "document"
            self.logger.info(f"Executing {query_type} query on index '{index_name}'")

            # Execute search
            try:
                response = es_client.search(
                    index=index_name,
                    body=search_body
                )
            except Exception as e:
                # If Elasticsearch client fails due to compatibility issues, try with requests
                if CONTENT_TYPE_HEADER in str(e) and ERROR_NOT_SUPPORTED in str(e):
                    self.logger.warning(WARNING_ES_CLIENT_COMPATIBILITY_ISSUE.format(error=e))
                    response = self._search_with_requests(request, index_name, search_body, ssl_enabled)
                else:
                    raise e

            # Check if response contains aggregations
            if is_aggregation_query and 'aggregations' in response:
                # Extract aggregation results and convert to row format
                data_list, total_count = self._extract_aggregation_results(response, query_body)
                self.logger.info(f"Retrieved {len(data_list)} aggregation buckets from index '{index_name}'")
                return data_list, total_count

            # Extract document data from response (normal document query)
            hits = response.get('hits', {})
            total_count = hits.get('total', {}).get('value', 0)
            documents = hits.get('hits', [])

            # Format data for frontend
            data_list = [self._format_document_for_response(doc) for doc in documents]

            self.logger.info(
                f"Retrieved {len(data_list)} documents from index '{index_name}' "
                f"(page {page}, limit {limit})"
            )
            return data_list, total_count

        except Exception as e:
            self.logger.error(ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED_GENERIC.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED_GENERIC.format(error=str(e)),
                "ELASTICSEARCH_QUERY_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )

    def _extract_aggregation_results(self, response: Dict[str, Any], query_body: Dict[str, Any]) -> Tuple[
        List[Dict[str, Any]], int]:
        """Extract aggregation results from Elasticsearch response and convert to row format.
        
        Extracts aggregation results from an Elasticsearch response and converts
        them to a row-based format. Handles terms aggregations (with buckets) and
        metric aggregations (with single values).
        
        Args:
            response (Dict[str, Any]): Elasticsearch search response dictionary
                containing an 'aggregations' key with aggregation results.
            query_body (Dict[str, Any]): Original query body (currently unused
                but kept for potential future use in determining aggregation structure).
        
        Returns:
            Tuple[List[Dict[str, Any]], int]: Tuple containing:
                - data_list: List of aggregation bucket dictionaries, each
                    representing a row with key, doc_count, and metric values
                - total_count: Number of aggregation buckets (or 1 for metric
                    aggregations, 0 if no aggregations found)
        """
        try:
            aggregations = response.get('aggregations', {})

            # Find the first aggregation (usually the main one)
            agg_name = list(aggregations.keys())[0] if aggregations else None

            if not agg_name:
                self.logger.warning(WARNING_NO_AGGREGATIONS_FOUND)
                return [], 0

            agg_data = aggregations[agg_name]

            # Check if this is a terms aggregation with buckets
            if 'buckets' in agg_data:
                buckets = agg_data['buckets']
                data_list = [self._process_aggregation_bucket(bucket) for bucket in buckets]
                return data_list, len(data_list)

            # Handle other aggregation types (metric aggregations like sum, avg)
            elif 'value' in agg_data:
                # Single value aggregation
                data_list = [{
                    agg_name: agg_data['value']
                }]
                return data_list, 1

            else:
                # Unknown aggregation format
                self.logger.warning(WARNING_UNKNOWN_AGGREGATION_FORMAT.format(agg_data=agg_data))
                return [], 0

        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_AGGREGATION_RESULTS.format(error=str(e)))
            return [], 0

    def get_elasticsearch_data(self, request: DatabaseConnectionRequest, index_name: str, page: int = 1,
                               limit: int = 10):
        """Get data from an Elasticsearch index with pagination.
        
        Retrieves paginated documents from an Elasticsearch index using a simple
        match_all query. Includes fallback to requests library for compatibility
        issues between Elasticsearch client versions.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
            index_name (str): Name of the Elasticsearch index to fetch data from.
            page (int): Page number for pagination (1-based). Defaults to 1.
            limit (int): Number of documents per page. Defaults to 10.
        
        Returns:
            Tuple[List[Dict[str, Any]], int]: Tuple containing:
                - data_list: List of document dictionaries, each containing all
                    source fields plus _id, _index, and _score metadata
                - total_count: Total number of documents in the index
        
        Raises:
            DatabaseConnectionException: If connection fails, index doesn't exist,
                or query execution fails. Falls back to requests library if client
                compatibility issues occur.
        """
        try:
            # Determine SSL usage
            ssl_enabled = self._determine_ssl_usage(request)

            # Create Elasticsearch client
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            # Calculate from parameter for pagination
            from_param = (page - 1) * limit

            # Search query to get all documents with pagination
            search_body = {
                "query": {"match_all": {}},
                "size": limit,
                "from": from_param
                # Remove sort by _id as it's not allowed in newer Elasticsearch versions
            }

            # Execute search
            try:
                response = es_client.search(
                    index=index_name,
                    body=search_body
                )
            except Exception as e:
                # If Elasticsearch client fails due to compatibility issues, try with requests
                if CONTENT_TYPE_HEADER in str(e) and ERROR_NOT_SUPPORTED in str(e):
                    self.logger.warning(WARNING_ES_CLIENT_COMPATIBILITY_ISSUE.format(error=e))
                    response = self._search_with_requests(request, index_name, search_body, ssl_enabled)
                else:
                    raise e

            # Extract data from response
            hits = response.get('hits', {})
            total_count = hits.get('total', {}).get('value', 0)
            documents = hits.get('hits', [])

            # Format data for frontend
            data_list = []
            for doc in documents:
                # Get the source document
                source = doc.get('_source', {})

                # Add metadata fields
                source['_id'] = doc.get('_id')
                source['_index'] = doc.get('_index')
                source['_score'] = doc.get('_score')

                data_list.append(source)

            self.logger.info(
                f"Retrieved {len(data_list)} documents from index '{index_name}' "
                f"(page {page}, limit {limit})"
            )

            return data_list, total_count

        except es_exceptions.NotFoundError:
            self.logger.error(f"Index '{index_name}' not found in Elasticsearch")
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_INDEX_NOT_FOUND.format(index_name=index_name),
                error_code="INDEX_NOT_FOUND",
                details={"index_name": index_name}
            )
        except Exception as e:
            self.logger.error(ERROR_FETCHING_DATA_ELASTICSEARCH_INDEX_NAME.format(index_name=index_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_DATA_FROM_INDEX.format(index_name=index_name, error=str(e)),
                error_code="INDEX_DATA_FETCH_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": index_name,
                    "page": page,
                    "limit": limit
                }
            )
        finally:
            # Client is cached/shared via connection pool, DO NOT close it here
            pass

    def _search_with_requests(self, request: DatabaseConnectionRequest, index_name: str, search_body: dict,
                              ssl_enabled: bool):
        """Fallback method to search Elasticsearch using requests library.
        
        Fallback method used when the Elasticsearch Python client encounters
        version compatibility issues (e.g., Elasticsearch 8.x client with 7.x server).
        Uses direct HTTP requests to the Elasticsearch REST API.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and timeout.
            index_name (str): Name of the Elasticsearch index to search.
            search_body (dict): Elasticsearch DSL query body to execute.
            ssl_enabled (bool): Whether SSL should be enabled for the HTTP request.
        
        Returns:
            dict: Elasticsearch search response dictionary in the same format
                as the official client would return.
        
        Raises:
            DatabaseConnectionException: If the HTTP request fails. Error code:
                "ELASTICSEARCH_REQUESTS_ERROR".
        """
        # Build connection URL
        scheme = "https" if ssl_enabled else "http"
        url = f"{scheme}://{request.host}:{request.port}/{index_name}/_search"

        # Prepare headers
        headers = {
            "Content-Type": CONTENT_TYPE_JSON,
            "Accept": ACCEPT_JSON
        }

        # Prepare authentication
        auth = HTTPBasicAuth(request.username, request.password)

        # SSL verification: use provided CA bundle or system store
        verify = True
        if ssl_enabled and request.certificate_path and os.path.exists(request.certificate_path):
            verify = request.certificate_path

        try:

            # Use json parameter instead of data to properly serialize JSON
            # This will automatically set Content-Type to application/json
            response = requests.post(
                url,
                json=search_body,
                headers=headers,
                auth=auth,
                verify=verify,
                timeout=request.timeout or self.default_timeout
            )

            # Log the response details for debugging
            self.logger.info(
                f"Elasticsearch search response: status={response.status_code}, "
                f"text={response.text[:200]}"
            )

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Requests-based Elasticsearch search failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:500]}")
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_SEARCH_FAILED.format(error=str(e)),
                error_code="ELASTICSEARCH_REQUESTS_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": index_name,
                    "url": url,
                    "search_body": search_body
                }
            )

    async def _get_table_data_with_requests(
            self,
            request: DatabaseConnectionRequest,
            table_name: str,
            limit: int,
            offset: int,
            ssl_enabled: bool
    ) -> Tuple[list, int]:
        """Fallback method to get table data using requests library.
        
        Fallback method used when the Elasticsearch Python client encounters
        version compatibility issues. Uses direct HTTP requests to the Elasticsearch
        REST API for both count and search operations.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and timeout.
            table_name (str): Name of the Elasticsearch index to fetch data from.
            limit (int): Maximum number of documents to return.
            offset (int): Number of documents to skip for pagination.
            ssl_enabled (bool): Whether SSL should be enabled for the HTTP requests.
        
        Returns:
            Tuple[list, int]: Tuple containing:
                - list: List of document dictionaries with source fields and metadata
                - int: Total number of documents in the index
        
        Raises:
            DatabaseConnectionException: If the HTTP requests fail. Error code:
                "ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR".
        """
        # Build connection URL
        scheme = "https" if ssl_enabled else "http"

        # Get count first
        count_url = f"{scheme}://{request.host}:{request.port}/{table_name}/_count"
        search_url = f"{scheme}://{request.host}:{request.port}/{table_name}/_search"

        # Prepare headers for Elasticsearch 7.x compatibility
        headers = {
            "Content-Type": CONTENT_TYPE_JSON,
            "Accept": ACCEPT_JSON
        }

        # Prepare authentication
        auth = HTTPBasicAuth(request.username, request.password)

        # SSL verification: use provided CA bundle or system store
        verify = True
        if ssl_enabled and request.certificate_path and os.path.exists(request.certificate_path):
            verify = request.certificate_path

        try:
            # Use async HTTP client
            async with httpx.AsyncClient(verify=verify if verify != True else True) as client:
                # Get total count
                count_response = await client.get(
                    count_url,
                    headers=headers,
                    auth=(request.username, request.password),
                    timeout=request.timeout or self.default_timeout
                )
                count_response.raise_for_status()
                count_data = count_response.json()
                total_count = count_data.get('count', 0)

                # Search for documents
                search_body = {
                    "query": {"match_all": {}},
                    "size": limit,
                    "from": offset
                }

                search_response = await client.post(
                    search_url,
                    json=search_body,
                    headers=headers,
                    auth=(request.username, request.password),
                    timeout=request.timeout or self.default_timeout
                )

                # Log the response details for debugging
                self.logger.info(f"Elasticsearch table data response: status={search_response.status_code}")

                search_response.raise_for_status()
                search_data = search_response.json()

                # Extract documents
                hits = search_data.get('hits', {}).get('hits', [])
                documents = []

                for hit in hits:
                    doc = {
                        "_id": hit.get('_id', ''),
                        "_index": hit.get('_index', ''),
                        "_score": hit.get('_score', 0),
                    }
                    # Merge source fields
                    source = hit.get('_source', {})
                    doc.update(source)
                    documents.append(doc)

                self.logger.info(f"Retrieved {len(documents)} documents from index '{table_name}' using requests fallback")

                return documents, total_count

        except httpx.HTTPError as e:
            self.logger.error(f"Requests-based Elasticsearch table data fetch failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:500]}")
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_DATA_USING_REQUESTS.format(error=str(e)),
                error_code="ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": table_name,
                    "limit": limit,
                    "offset": offset
                }
            )

    def execute_elasticsearch_update(self, request: DatabaseConnectionRequest, index_name: str, script: dict,
                                     query: dict):
        """Execute an Elasticsearch update_by_query operation.
        
        Updates documents matching a query using an update script. Handles
        Bonsai free tier limitations by falling back to individual document
        updates when update_by_query is not available.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and SSL settings.
            index_name (str): Name of the Elasticsearch index to update documents in.
            script (dict): Update script dictionary with keys:
                - source (str): Painless script source code
                - lang (str): Script language (typically "painless")
            query (dict): Elasticsearch query to match documents to update
                (e.g., {"term": {"product_id": "PROD003"}}).
        
        Returns:
            Dict[str, Any]: Update result dictionary containing:
                - updated (int): Number of documents updated
                - total (int): Total number of documents matched
        
        Raises:
            DatabaseConnectionException: If update fails. For Bonsai free tier,
                falls back to individual document updates automatically.
        """
        try:
            ssl_enabled = self._determine_ssl_usage(request)
            es_client = self._create_elasticsearch_client(request, ssl_enabled)
            update_body = {"script": script, "query": query}
            return self._perform_update_by_query(es_client, index_name, update_body, request, ssl_enabled, script,
                                                 query)
        except BonsaiFreeTierLimitation:
            # Bonsai limitation: update documents individually
            self.logger.warning(WARNING_BONSAI_FREE_TIER_LIMITATION_DETECTED)
            try:
                try:
                    client = es_client  # reuse if exists
                except NameError:
                    client = self._create_elasticsearch_client(request, self._determine_ssl_usage(request))
                return self._update_documents_individually(client, index_name, script, query, request)
            except Exception as individual_error:
                self.logger.error(ERROR_INDIVIDUAL_DOCUMENT_UPDATE_FAILED.format(error=str(individual_error)))
                raise DatabaseConnectionException(
                    ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI.format(error=str(individual_error)),
                    "ELASTICSEARCH_UPDATE_ERROR",
                    {"index": index_name, "script": script, "query": query, "error": str(individual_error),
                     "bonsai_limit": True}
                )
        except Exception as e:
            error_msg = ERROR_ELASTICSEARCH_UPDATE_EXECUTION_FAILED_MESSAGE.format(error=str(e))
            self.logger.error(error_msg)
            raise DatabaseConnectionException(
                error_msg,
                "ELASTICSEARCH_UPDATE_ERROR",
                {"index": index_name, "script": script, "query": query, "error": str(e)}
            )

    def _perform_update_by_query(
            self,
            es_client: Elasticsearch,
            index_name: str,
            update_body: dict,
            request: DatabaseConnectionRequest,
            ssl_enabled: bool,
            script: dict,
            query: dict,
    ) -> Dict[str, Any]:
        """Try client update_by_query; on error fallback to requests or raise for Bonsai limitation.
        
        Attempts to execute update_by_query using the Elasticsearch client.
        Falls back to requests library on client errors, or raises
        BonsaiFreeTierLimitation if Bonsai free tier restriction is detected.
        
        Args:
            es_client (Elasticsearch): Elasticsearch client instance.
            index_name (str): Name of the Elasticsearch index to update.
            update_body (dict): Update body dictionary with script and query.
            request (DatabaseConnectionRequest): Database connection request
                (used for fallback requests).
            ssl_enabled (bool): Whether SSL is enabled (used for fallback requests).
            script (dict): Update script dictionary (used for individual updates fallback).
            query (dict): Query dictionary to match documents (used for individual updates fallback).
        
        Returns:
            Dict[str, Any]: Update result dictionary with updated and total counts.
        
        Raises:
            BonsaiFreeTierLimitation: If Bonsai free tier limitation is detected,
                allowing caller to fall back to individual document updates.
        """
        try:
            response = es_client.update_by_query(index=index_name, body=update_body)
            updated_count = response.get('updated', 0)
            self.logger.info(f"Elasticsearch update succeeded with client: {updated_count} documents updated")
            return {"updated": updated_count, "total": response.get('total', updated_count)}
        except Exception as client_error:
            error_str = str(client_error).lower()
            if self._is_bonsai_free_tier_error(error_str):
                raise BonsaiFreeTierLimitation()
            self.logger.warning(WARNING_ES_CLIENT_UPDATE_BY_QUERY_FAILED.format(error=client_error))
            return self._update_by_query_with_fallback(request, index_name, update_body, ssl_enabled, es_client, script,
                                                       query)

    def _is_bonsai_free_tier_error(self, error_str: str) -> bool:
        """Detect Bonsai free tier limitation error from error string.
        
        Checks if an error message indicates a Bonsai free tier limitation.
        Bonsai free tier does not support update_by_query operations and
        returns specific error messages when this is attempted.
        
        Args:
            error_str (str): Error message string (typically lowercase) to check
                for Bonsai free tier error patterns.
        
        Returns:
            bool: True if the error string contains Bonsai free tier limitation
                indicators ("business+" or "update by query is for business"),
                False otherwise.
        """
        return ("business+" in error_str) or ("update by query is for business" in error_str)

    def _update_by_query_with_fallback(
            self,
            request: DatabaseConnectionRequest,
            index_name: str,
            update_body: dict,
            ssl_enabled: bool,
            es_client: Elasticsearch,
            script: dict,
            query: dict,
    ):
        """Try update via requests; if Bonsai limitation, fallback to individual updates.
        
        Attempts to execute update_by_query using the requests library as a
        fallback when the client fails. If Bonsai free tier limitation is
        detected, falls back to individual document updates.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters for HTTP requests.
            index_name (str): Name of the Elasticsearch index to update.
            update_body (dict): Update body dictionary with script and query.
            ssl_enabled (bool): Whether SSL is enabled for HTTP requests.
            es_client (Elasticsearch): Elasticsearch client (used for individual
                updates fallback).
            script (dict): Update script dictionary (used for individual updates).
            query (dict): Query dictionary to match documents (used for individual updates).
        
        Returns:
            Dict[str, Any]: Update result dictionary with updated and total counts.
        
        Raises:
            BonsaiFreeTierLimitation: If Bonsai free tier limitation is detected
                in the requests response, allowing caller to fall back to
                individual document updates.
        """
        try:
            response = self._update_by_query_with_requests(request, index_name, update_body, ssl_enabled)
            updated_count = response.get('updated', 0)
            self.logger.info(
                f"Elasticsearch update succeeded with requests fallback: "
                f"{updated_count} documents updated"
            )
            return {"updated": updated_count, "total": response.get('total', updated_count)}
        except Exception as fallback_error:
            is_bonsai_error = (
                    isinstance(fallback_error, BonsaiFreeTierLimitation) or
                    self._is_bonsai_free_tier_error(str(fallback_error).lower())
            )
            if is_bonsai_error:
                self.logger.warning(WARNING_BONSAI_FREE_TIER_DETECTED_FALLBACK)
                return self._update_documents_individually(es_client, index_name, script, query, request)
            raise

    def _update_documents_individually(self, es_client, index_name: str, script: dict, query: dict,
                                       request: DatabaseConnectionRequest):
        """Update documents individually as a workaround for Bonsai free tier limitation.
        
        Workaround for Bonsai free tier which doesn't support update_by_query.
        Searches for documents matching the query (up to 100), then updates
        each document individually using the update API.
        
        This method:
        1. Searches for documents matching the query (limited to 100)
        2. Updates each document individually using the update API
        
        Args:
            es_client (Elasticsearch): Elasticsearch client for executing search
                and update operations.
            index_name (str): Name of the Elasticsearch index to update.
            script (dict): Update script dictionary with source and lang keys.
            query (dict): Elasticsearch query to match documents to update.
            request (DatabaseConnectionRequest): Database connection request
                (currently unused but kept for interface consistency).
        
        Returns:
            Dict[str, Any]: Update result dictionary containing:
                - updated (int): Number of documents successfully updated
                - total (int): Total number of documents found matching the query
                Returns {"updated": 0, "total": 0} if no documents found.
        
        Raises:
            DatabaseConnectionException: If search or update operations fail.
                Error code: "ELASTICSEARCH_INDIVIDUAL_UPDATE_ERROR".
        """
        self.logger.info("Starting individual document updates for Bonsai free tier workaround")

        # First, find all documents matching the query
        try:
            search_body = {"query": query, "size": 100}  # Get up to 100 documents
            search_response = es_client.search(index=index_name, body=search_body)
            hits = search_response.get('hits', {}).get('hits', [])

            if not hits:
                self.logger.info("No documents found matching the query")
                return {"updated": 0, "total": 0}

            self.logger.info(f"Found {len(hits)} documents to update")

            # Extract script source and params
            script_source = script.get('source', '')
            script_lang = script.get('lang', 'painless')

            # Update each document individually
            updated_count = 0
            for hit in hits:
                doc_id = hit.get('_id')

                # Execute the script on the document source
                try:
                    # Update the document using the update API
                    es_client.update(
                        index=index_name,
                        id=doc_id,
                        body={
                            "script": {
                                "source": script_source,
                                "lang": script_lang
                            }
                        }
                    )
                    updated_count += 1
                except Exception as update_error:
                    self.logger.error(ERROR_FAILED_TO_UPDATE_DOCUMENT.format(doc_id=doc_id, error=str(update_error)))

            self.logger.info(f"Successfully updated {updated_count} documents individually")
            return {"updated": updated_count, "total": len(hits)}

        except Exception as e:
            self.logger.error(f"Individual document update failed: {str(e)}")
            raise DatabaseConnectionException(
                ERROR_FAILED_TO_UPDATE_DOCUMENTS.format(error=str(e)),
                "ELASTICSEARCH_INDIVIDUAL_UPDATE_ERROR",
                {"index": index_name, "script": script, "query": query, "error": str(e)}
            )

    def _insert_with_requests(self, request: DatabaseConnectionRequest, index_name: str, document: dict,
                              document_id: str = None, ssl_enabled: bool = True):
        """Fallback method to insert document using requests library.
        
        Fallback method used when the Elasticsearch Python client encounters
        version compatibility issues. Uses direct HTTP POST/PUT requests to
        the Elasticsearch REST API.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and timeout.
            index_name (str): Name of the Elasticsearch index to insert into.
            document (dict): Document data dictionary to insert.
            document_id (Optional[str]): Optional document ID. If provided,
                uses PUT to create/update a specific document. If None, uses
                POST to let Elasticsearch generate an ID.
            ssl_enabled (bool): Whether SSL should be enabled for the HTTP request.
                Defaults to True.
        
        Returns:
            Dict[str, Any]: Elasticsearch insert response dictionary containing:
                - document_id: Document ID (generated or provided)
                - index: Index name
                - result: Operation result ("created" or "updated")
                - shards: Shard information with total, successful, and failed counts
        
        Raises:
            DatabaseConnectionException: If the HTTP request fails. Error code:
                "ELASTICSEARCH_INSERT_REQUESTS_ERROR".
        """
        # Build connection URL
        scheme = "https" if ssl_enabled else "http"
        if document_id:
            url = f"{scheme}://{request.host}:{request.port}/{index_name}/_doc/{document_id}"
            method = "PUT"
        else:
            url = f"{scheme}://{request.host}:{request.port}/{index_name}/_doc"
            method = "POST"

        # Prepare headers - use 7.x compatible headers
        headers = {
            "Content-Type": CONTENT_TYPE_JSON,
            "Accept": ACCEPT_JSON
        }

        # Prepare authentication
        auth = HTTPBasicAuth(request.username, request.password)

        # SSL verification: use provided CA bundle or system store
        verify = True
        if ssl_enabled and request.certificate_path and os.path.exists(request.certificate_path):
            verify = request.certificate_path

        try:

            # Use json parameter instead of data to properly serialize JSON
            response = requests.request(
                method,
                url,
                json=document,
                headers=headers,
                auth=auth,
                verify=verify,
                timeout=request.timeout or self.default_timeout
            )

            # Log the response details for debugging
            self.logger.info(f"Elasticsearch insert response: status={response.status_code}")

            response.raise_for_status()
            result = response.json()

            # Convert to expected format
            return {
                "document_id": result.get('_id'),
                "index": result.get('_index'),
                "result": result.get('result'),
                "shards": {
                    "total": result.get('_shards', {}).get('total', 0),
                    "successful": result.get('_shards', {}).get('successful', 0),
                    "failed": result.get('_shards', {}).get('failed', 0)
                }
            }

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Requests-based Elasticsearch insert failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:500]}")
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_INSERT_FAILED.format(error=str(e)),
                error_code="ELASTICSEARCH_INSERT_REQUESTS_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": index_name,
                    "url": url,
                    "document": document
                }
            )

    def _update_by_query_with_requests(self, request: DatabaseConnectionRequest, index_name: str, update_body: dict,
                                       ssl_enabled: bool):
        """Execute update_by_query using requests with cert handling and Bonsai check.
        
        Executes update_by_query using direct HTTP POST requests to the
        Elasticsearch REST API. Handles SSL certificate verification and
        detects Bonsai free tier limitations from HTTP responses.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, timeout, and
                certificate_path.
            index_name (str): Name of the Elasticsearch index to update.
            update_body (dict): Update body dictionary with script and query.
            ssl_enabled (bool): Whether SSL is enabled for the HTTP request.
        
        Returns:
            Dict[str, Any]: Update response dictionary from Elasticsearch containing
                updated count and other operation details.
        
        Raises:
            BonsaiFreeTierLimitation: If Bonsai free tier limitation is detected
                in the HTTP response (403 status with specific error message).
            DatabaseConnectionException: If the HTTP request fails. Error code:
                "ELASTICSEARCH_UPDATE_REQUESTS_ERROR".
        """
        # Build connection URL
        scheme = "https" if ssl_enabled else "http"
        url = f"{scheme}://{request.host}:{request.port}/{index_name}/_update_by_query"

        # Prepare headers - Accept header only since json= will set Content-Type
        headers = {
            "Accept": ACCEPT_JSON
        }

        # Prepare authentication
        auth = HTTPBasicAuth(request.username, request.password)

        # SSL verification
        verify = True
        if ssl_enabled and request.certificate_path and os.path.exists(request.certificate_path):
            verify = request.certificate_path

        try:

            # Use json parameter instead of data to properly serialize JSON
            # This will automatically set Content-Type to application/json
            response = requests.post(
                url,
                json=update_body,
                headers=headers,
                auth=auth,
                verify=verify,
                timeout=request.timeout or self.default_timeout
            )
            self.logger.info(f"Elasticsearch update response: status={response.status_code}")
            self._raise_if_bonsai_limit(response)

            response.raise_for_status()
            return response.json()

        except BonsaiFreeTierLimitation:
            # propagate to caller
            raise
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Requests-based Elasticsearch update failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:500]}")
            raise DatabaseConnectionException(
                message=ERROR_ELASTICSEARCH_UPDATE_FAILED.format(error=str(e)),
                error_code="ELASTICSEARCH_UPDATE_REQUESTS_ERROR",
                details={
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "index_name": index_name,
                    "url": url,
                    "update_body": update_body
                }
            )

    def _raise_if_bonsai_limit(self, response) -> None:
        """Raise BonsaiFreeTierLimitation if the HTTP response indicates free tier block.
        
        Checks HTTP response status code and error message to detect Bonsai
        free tier limitations. Bonsai free tier returns 403 status with
        specific error messages when update_by_query is attempted.
        
        Args:
            response (requests.Response): HTTP response object from requests library
                with status_code and text/json() methods.
    
        Returns:
            None: Raises exception if Bonsai limit detected, otherwise returns
                nothing.
    
        Raises:
            BonsaiFreeTierLimitation: If HTTP response status is 403 and the
                error message indicates Bonsai free tier limitation (checked
                in response JSON or text).
        """
        if response.status_code != 403:
            return
        try:
            error_json = response.json()
            error_reason = error_json.get('error', {}).get('reason', '')
            if self._is_bonsai_free_tier_error(error_reason.lower()):
                self.logger.warning(WARNING_BONSAI_FREE_TIER_LIMITATION_REQUESTS)
                raise BonsaiFreeTierLimitation()
        except ValueError:
            if self._is_bonsai_free_tier_error(response.text.lower()):
                self.logger.warning(WARNING_BONSAI_FREE_TIER_LIMITATION_RESPONSE_TEXT)
                raise BonsaiFreeTierLimitation()

    def execute_elasticsearch_insert(
            self,
            request: DatabaseConnectionRequest,
            index_name: str,
            document: Dict[str, Any],
            document_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Insert a single document into an Elasticsearch index.
        
        Inserts a single document into an Elasticsearch index. Supports both
        auto-generated IDs (POST) and specified IDs (PUT). Includes fallback
        to requests library for compatibility issues.
        
        This method supports inserting only one document at a time for safety
        and simplicity. For bulk inserts, use Elasticsearch's bulk API directly.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                with Elasticsearch credentials including host, port, username,
                password, and SSL settings.
            index_name (str): Name of the Elasticsearch index to insert into.
            document (Dict[str, Any]): Document data dictionary to insert.
            document_id (Optional[str]): Optional document ID. If provided,
                uses PUT to create/update a specific document. If None, uses
                POST to let Elasticsearch generate an ID automatically.
        
        Returns:
            Dict[str, Any]: Insert result dictionary containing:
                - document_id: Document ID (generated or provided)
                - index: Index name where document was inserted
                - result: Operation result ("created" or "updated")
                - shards: Shard information with total, successful, and failed counts
        
        Raises:
            DatabaseConnectionException: If insertion fails. Falls back to
                requests library if client compatibility issues occur. Error codes:
                "ELASTICSEARCH_INSERT_ERROR" or "ELASTICSEARCH_INSERT_API_ERROR".
        """
        try:
            # Determine SSL usage
            ssl_enabled = self._determine_ssl_usage(request)

            # Create Elasticsearch client
            es_client = self._create_elasticsearch_client(request, ssl_enabled)

            try:
                # Insert document using elasticsearch-py client
                result = es_client.index(
                    index=index_name,
                    document=document,
                    id=document_id,
                    refresh=True  # Wait for the index to be refreshed
                )

                self.logger.info(f"Document inserted into index '{index_name}' with ID '{result['_id']}'")

                return {
                    "document_id": result['_id'],
                    "index": result['_index'],
                    "result": result['result'],
                    "shards": {
                        "total": result['_shards']['total'],
                        "successful": result['_shards']['successful'],
                        "failed": result['_shards']['failed']
                    }
                }

            except es_exceptions.ApiError as e:
                # Check if this is a header compatibility issue
                error_str = str(e)
                if "Content-Type header" in error_str and "not supported" in error_str:
                    self.logger.warning(WARNING_ES_CLIENT_COMPATIBILITY_ISSUE.format(error=e))
                    try:
                        result = self._insert_with_requests(request, index_name, document, document_id, ssl_enabled)
                        return result
                    except Exception as fallback_error:
                        self.logger.error(ERROR_REQUESTS_FALLBACK_FAILED.format(error=str(fallback_error)))
                        raise DatabaseConnectionException(
                            ERROR_FAILED_TO_INSERT_DOCUMENT_BOTH.format(client_error=str(e),
                                                                        fallback_error=str(fallback_error)),
                            "ELASTICSEARCH_INSERT_ERROR",
                            {"index": index_name, "error": str(e), "fallback_error": str(fallback_error)}
                        )
                else:
                    self.logger.error(ERROR_ELASTICSEARCH_API_ERROR_INSERT.format(error=str(e)))
                    raise DatabaseConnectionException(
                        ERROR_FAILED_TO_INSERT_DOCUMENT.format(error=str(e)),
                        "ELASTICSEARCH_INSERT_API_ERROR",
                        {"index": index_name, "error": str(e), "error_type": type(e).__name__}
                    )
            finally:
                # Client is cached/shared via connection pool, DO NOT close it here
                pass

        except DatabaseConnectionException:
            raise
        except Exception as e:
            self.logger.error(f"Elasticsearch insert failed: {str(e)}")
            raise DatabaseConnectionException(
                ERROR_FAILED_TO_INSERT_DOCUMENT.format(error=str(e)),
                "ELASTICSEARCH_INSERT_ERROR",
                {
                    "index": index_name,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
