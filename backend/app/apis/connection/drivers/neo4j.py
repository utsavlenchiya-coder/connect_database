"""
Neo4j Database Service

This module provides Neo4j-specific database connection functionality
with comprehensive error handling and support for various Neo4j deployments
including cloud providers like Neo4j AuraDB and traditional installations.
"""

import json
import logging
import re
import time
from typing import Dict, Any, Optional, Tuple

from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.registry import register_driver
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType,
)
from app.core.constants import (
    ERROR_AUTHENTICATION_FAILED,
    ERROR_FAILED_TO_FETCH_LABELS,
    ERROR_FAILED_TO_FETCH_DATA_FROM_LABEL,
    ERROR_FAILED_TO_FETCH_SCHEMA_FROM_LABEL,
    ERROR_CONNECTION_REFUSED,
    ERROR_CONNECTION_TIMEOUT,
    SUCCESS_CONNECTED_NEO4J,
    SUCCESS_CONNECTED_NEO4J_CLOUD,
    ERROR_SSL_CONNECTION_REQUIRED_NEO4J,
    WARNING_FAILED_CONVERT_NEO4J_TEMPORAL_NATIVE,
    WARNING_ERROR_CLOSING_NEO4J_DRIVER,
    ERROR_NEO4J_CONNECTION_FAILED,
    WARNING_FAILED_GET_PATTERN_RELATIONSHIP,
    ERROR_FETCHING_RELATIONSHIPS_NEO4J,
    ERROR_FETCHING_LABELS_NEO4J,
    ERROR_FETCHING_DATA_NEO4J_LABEL,
    ERROR_FETCHING_SCHEMA_NEO4J_LABEL,
    ERROR_SSL_CONNECTION_ERROR
)
from app.core.exceptions import DatabaseConnectionException
from neo4j import GraphDatabase
from neo4j.time import DateTime, Date, Time, Duration


@register_driver(DatabaseType.NEO4J)
class Neo4jService(BaseDatabaseService):
    """
    Neo4j database connection service.
    
    Provides comprehensive Neo4j connection testing with support for:
    - Traditional Neo4j installations
    - Cloud Neo4j services (Neo4j AuraDB, etc.)
    - SSL/TLS connections
    - Connection timeout handling
    - Detailed error reporting
    """

    def __init__(self, default_timeout: int = 5):
        """Initialize Neo4j service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds.
                Used when no timeout is specified in connection requests.
                Defaults to 5 seconds.
        """
        super().__init__(default_timeout)
        self.logger = logging.getLogger(__name__)

    def _serialize_neo4j_temporal(self, value: Any) -> str:
        """Serialize Neo4j temporal types to ISO string.
        
        Converts Neo4j temporal types (DateTime, Date, Time, Duration, etc.)
        to ISO format strings for JSON serialization. Uses multiple fallback
        strategies to handle different Neo4j driver versions.
        
        Args:
            value (Any): Neo4j temporal value (DateTime, Date, Time, Duration,
                etc.) to serialize.
            
        Returns:
            str: ISO format string representation of the temporal value.
                Falls back to string representation if all conversion methods fail.
        """
        # Try to convert to native Python datetime first (recommended approach)
        if hasattr(value, 'to_native'):
            try:
                native_dt = value.to_native()
                if hasattr(native_dt, 'isoformat'):
                    return native_dt.isoformat()
                return str(native_dt)
            except Exception as e:
                self.logger.warning(WARNING_FAILED_CONVERT_NEO4J_TEMPORAL_NATIVE.format(error=e))

        # Fallback to Neo4j-specific methods
        if hasattr(value, 'to_iso_string'):
            try:
                return value.to_iso_string()
            except Exception:
                pass
        if hasattr(value, 'iso_format'):
            try:
                return value.iso_format()
            except Exception:
                pass
        if hasattr(value, 'iso_string'):
            try:
                return value.iso_string()
            except Exception:
                pass

        # Final fallback
        return str(value)

    def _serialize_neo4j_value(self, value: Any) -> Any:
        """Serialize Neo4j values to JSON-compatible format.
        
        Recursively converts Neo4j-specific types to JSON-serializable Python
        types. Handles temporal types, nested structures, and other Neo4j
        special types.
        
        Recursively handles:
        - Neo4j temporal types (DateTime, Date, Time, Duration, etc.)
        - Lists and tuples (recursively serializes elements)
        - Dictionaries (recursively serializes values)
        - Other Neo4j special types
        
        Args:
            value (Any): Any value from Neo4j (property value, node property,
                relationship property, etc.) to serialize.
            
        Returns:
            Any: JSON-serializable representation of the value. Returns the
                original value if it's already JSON-serializable, or converts
                it to a string as a last resort.
        """
        # Handle None
        if value is None:
            return None

        # Check for Neo4j temporal types early
        try:
            if isinstance(value, (DateTime, Date, Time, Duration)):
                return self._serialize_neo4j_temporal(value)
        except (ImportError, AttributeError):
            pass

        # Check by module name as fallback
        module_name = getattr(value.__class__, '__module__', '')
        if 'neo4j.time' in module_name:
            return self._serialize_neo4j_temporal(value)

        # Handle lists and tuples
        if isinstance(value, (list, tuple)):
            return [self._serialize_neo4j_value(item) for item in value]

        # Handle dictionaries
        if isinstance(value, dict):
            return {k: self._serialize_neo4j_value(v) for k, v in value.items()}

        # Try to serialize as datetime if it has isoformat
        if hasattr(value, 'isoformat'):
            try:
                return value.isoformat()
            except Exception:
                pass

        # For other types, try JSON serialization
        try:
            json.dumps(value)
            return value
        except (TypeError, ValueError):
            return str(value)

    def _serialize_neo4j_node_properties(self, node) -> Dict[str, Any]:
        """Serialize Neo4j node properties to JSON-compatible dictionary.
        
        Extracts all properties from a Neo4j Node object and serializes them
        to JSON-compatible format. Properly handles Neo4j DateTime and other
        temporal types by converting them to ISO format strings.
        
        Args:
            node (Any): Neo4j Node object with properties to serialize.
            
        Returns:
            Dict[str, Any]: Dictionary mapping property names to serialized
                property values. All temporal types are converted to ISO format
                strings, and nested structures are recursively serialized.
        """
        serialized_properties = {}
        for key, prop_value in node.items():
            serialized_properties[key] = self._serialize_neo4j_value(prop_value)
        return serialized_properties

    def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
        """Test Neo4j connection with comprehensive error handling.
        
        Validates connection parameters, creates a Neo4j driver, and executes
        a simple query to verify connectivity. Handles various Neo4j errors
        and provides detailed error messages.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, username, password, and database.
            
        Returns:
            DatabaseConnectionResponse: Connection test result containing:
                - success (bool): Whether connection was successful
                - status (ConnectionStatus): Connection status
                - message (str): Human-readable message
                - connection_info (Optional[DatabaseConnectionInfo]): Connection details
                - response_time_ms (Optional[float]): Connection response time
            
        Raises:
            DatabaseConnectionException: If connection fails, authentication
                fails, or query execution fails.
        """
        start_time = time.time()

        try:
            # Validate request
            self._validate_request(request)
            self._log_connection_attempt(request)

            # Create connection URI
            connection_uri = self.create_connection_string(request)

            # Determine if SSL should be used
            ssl_enabled = self._determine_ssl_usage(request)

            # Test connection
            driver = None
            try:
                self.logger.debug(f"Connecting to Neo4j: {self._mask_password(connection_uri)}")

                # Create driver with connection timeout
                driver = GraphDatabase.driver(
                    connection_uri,
                    auth=(request.username, request.password),  # NOSONAR
                    max_connection_lifetime=30000,  # 30 seconds
                    max_connection_pool_size=50,  # Increased from 1 for production load
                    connection_timeout=request.timeout or self.default_timeout
                )

                # Test connection with simple query
                # Use default database if not specified
                database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
                # Clean database name - remove any spaces or special characters
                database_name = database_name.replace(' ', '_')
                with driver.session(database=database_name) as session:
                    result = session.run("RETURN 'Neo4j connection test' as message")
                    record = result.single()

                    if record:
                        message_text = record["message"]
                        self.logger.debug(f"Connected to Neo4j successfully: {message_text}")

                response_time_ms = self._measure_connection_time(start_time)
                message = self._create_success_message(request.host, database_name)

                self._log_connection_result(True, message, response_time_ms)

                return self._create_success_response(request, message, response_time_ms, ssl_enabled)

            finally:
                # Always close driver
                if driver:
                    try:
                        driver.close()
                    except Exception as e:
                        self.logger.warning(WARNING_ERROR_CLOSING_NEO4J_DRIVER.format(error=e))

        except Exception as e:
            response_time_ms = self._measure_connection_time(start_time)
            error_info = self._parse_neo4j_error(e, request.host)

            self._log_connection_result(False, error_info["message"], response_time_ms)

            return self._create_error_response(
                error_info["message"],
                error_info["error_code"],
                response_time_ms,
                error_info["details"]
            )

    def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
        """Create Neo4j connection URI with proper parameters.
        
        Generates a Neo4j connection URI in the format neo4j://host:port or
        neo4j+s://host:port (for SSL connections). The protocol is determined
        based on SSL requirements.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, and SSL settings.
            
        Returns:
            str: Neo4j connection URI in the format "{protocol}://{host}:{port}",
                where protocol is "neo4j+s" for SSL or "neo4j" for non-SSL.
        """
        # Determine protocol based on SSL usage
        ssl_enabled = self._determine_ssl_usage(request)
        protocol = "neo4j+s" if ssl_enabled else "neo4j"

        # Create connection URI
        connection_uri = f"{protocol}://{request.host}:{request.port}"

        return connection_uri

    def is_serverless_database(self, host: str) -> bool:
        """Check if the Neo4j instance is serverless/cloud-based.
        
        Detects cloud-based Neo4j services by checking the host address for
        known cloud provider indicators such as neo4j.io, aura.neo4j.io, etc.
        
        Args:
            host (str): Database host address to check for cloud indicators.
            
        Returns:
            bool: True if the host appears to be a serverless/cloud Neo4j
                instance, False for traditional installations.
        """
        serverless_indicators = [
            'neo4j.io',
            'aura.neo4j.io',
            'neo4j.com',
            'cloud',
            'serverless',
            'aura'
        ]

        host_lower = host.lower()
        return any(indicator in host_lower for indicator in serverless_indicators)

    def _determine_ssl_usage(self, request: DatabaseConnectionRequest) -> bool:
        """Determine if SSL should be used for the connection.
        
        Auto-detects SSL requirements based on the host address. Cloud Neo4j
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

        # Auto-detect based on host (cloud databases typically require SSL)
        return self.is_serverless_database(request.host)

    def _parse_neo4j_error(self, error: Exception, host: str) -> Dict[str, Any]:
        """Parse Neo4j error and provide meaningful error information.
        
        Analyzes Neo4j error messages and categorizes them into specific
        error types with helpful suggestions for resolution. Handles
        authentication, SSL, timeout, connection, and cloud-specific errors.
        
        Args:
            error (Exception): Neo4j error exception object.
            host (str): Database host address where the error occurred.
            
        Returns:
            Dict[str, Any]: Dictionary containing parsed error information:
                - message (str): Human-readable error message
                - error_code (str): Machine-readable error code
                - details (Dict): Additional error details including:
                    - error_type (str): Type of error
                    - host (str): Database host address
                    - original_error (str): Original error message
                    - Additional fields specific to error type
        """
        error_str = str(error).lower()
        host_lower = host.lower()
        neo4j_code_raw = getattr(error, "code", "") or ""
        neo4j_code = str(neo4j_code_raw).lower()

        # Authentication errors
        auth_code_markers = [
            "security.unauthorized",
            "security.authenticationfailed",
            "security.credentials",
        ]
        if any(marker in neo4j_code for marker in auth_code_markers) or \
                any(auth_error in error_str for auth_error in ['authentication', 'unauthorized', 'invalid credentials']):
            return {
                "message": ERROR_AUTHENTICATION_FAILED,
                "error_code": "AUTHENTICATION_FAILED",
                "details": {
                    "error_type": "authentication",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # SSL/TLS errors
        ssl_code_markers = [
            "security.ssl",
            "security.certificateverificationfailed",
        ]
        if any(marker in neo4j_code for marker in ssl_code_markers) or \
                any(ssl_error in error_str for ssl_error in ['ssl', 'tls', 'certificate', 'handshake']):
            if self.is_serverless_database(host):
                return {
                    "message": ERROR_SSL_CONNECTION_REQUIRED_NEO4J,
                    "error_code": "SSL_REQUIRED",
                    "details": {
                        "error_type": "ssl_required",
                        "host": host,
                        "cloud_database": True,
                        "neo4j_code": neo4j_code_raw or None,
                        "original_error": str(error)
                    }
                }
            else:
                return {
                    "message": ERROR_SSL_CONNECTION_ERROR,
                    "error_code": "SSL_ERROR",
                    "details": {
                        "error_type": "ssl_error",
                        "host": host,
                        "neo4j_code": neo4j_code_raw or None,
                        "original_error": str(error)
                    }
                }

        # Timeout errors
        if 'timeout' in error_str:
            return {
                "message": ERROR_CONNECTION_TIMEOUT,
                "error_code": "CONNECTION_TIMEOUT",
                "details": {
                    "error_type": "timeout",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # Connection refused
        if any(refused_error in error_str for refused_error in ['connection refused', 'connection reset']):
            return {
                "message": ERROR_CONNECTION_REFUSED,
                "error_code": "CONNECTION_REFUSED",
                "details": {
                    "error_type": "connection_refused",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # Database not found
        db_not_found_markers = [
            "database.databasenotfound",
            "databasenotfound",
        ]
        if any(marker in neo4j_code for marker in db_not_found_markers) or \
                any(db_error in error_str for db_error in [
                    'database not found',
                    'database does not exist',
                    'unknown database'
                ]):
            return {
                "message": "Database not found - Database may not exist or access denied",
                "error_code": "DATABASE_NOT_FOUND",
                "details": {
                    "error_type": "database_not_found",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # Host unreachable
        if any(host_error in error_str for host_error in ['host', 'not known', 'unreachable', 'name resolution']):
            return {
                "message": "Host unreachable - Check host address and network connectivity",
                "error_code": "HOST_UNREACHABLE",
                "details": {
                    "error_type": "host_unreachable",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # Neo4j AuraDB-specific errors
        if 'aura.neo4j.io' in host_lower and 'timeout' in error_str:
            return {
                "message": "Neo4j AuraDB connection timeout - Check credentials and database status",
                "error_code": "AURA_TIMEOUT",
                "details": {
                    "error_type": "aura_timeout",
                    "provider": "aura",
                    "host": host,
                    "neo4j_code": neo4j_code_raw or None,
                    "original_error": str(error)
                }
            }

        # Generic Neo4j error
        return {
            "message": ERROR_NEO4J_CONNECTION_FAILED.format(error=str(error)),
            "error_code": "NEO4J_ERROR",
            "details": {
                "error_type": "neo4j_error",
                "host": host,
                "neo4j_code": neo4j_code_raw or None,
                "original_error": str(error)
            }
        }

    def _classify_string_type(self, value: str) -> str:
        """Classify the type of a string value.
        
        Performs simple pattern matching to classify string values as URLs,
        email addresses, or generic strings. Used for Neo4j property type
        detection.
        
        Args:
            value (str): String value to classify.
            
        Returns:
            str: Type classification - "URL" if value starts with http://,
                https://, or ftp://; "Email" if value contains @ and .;
                "String" otherwise.
        """
        if value.startswith(('http://', 'https://', 'ftp://')):  # NOSONAR
            return "URL"
        if '@' in value and '.' in value:
            return "Email"
        return "String"

    def _get_value_type(self, value) -> Optional[str]:
        """Get the type of a single value.
        
        Determines the Python/Neo4j type of a value for schema detection.
        Handles basic Python types and classifies strings more specifically.
        
        Args:
            value (Any): Value to determine type for. Can be any Python type or
                Neo4j-specific type.
            
        Returns:
            Optional[str]: Type name as a string. Possible values:
                - "Boolean" for bool values
                - "Integer" for int values
                - "Float" for float values
                - "URL", "Email", or "String" for str values (via classification)
                - "List" for list/tuple values
                - "Map" for dict values
                - "Unknown" for unrecognized types
                - None for None values
        """
        if value is None:
            return None
        if isinstance(value, bool):
            return "Boolean"
        if isinstance(value, int):
            return "Integer"
        if isinstance(value, float):
            return "Float"
        if isinstance(value, str):
            return self._classify_string_type(value)
        if isinstance(value, list):
            return "List"
        if isinstance(value, dict):
            return "Map"
        return "Unknown"

    def _select_most_specific_type(self, types_found: set) -> str:
        """Select the most specific type from the set of found types.
        
        Chooses the most specific type from a set of types found in sample
        values, using a priority order. This helps determine the property
        type when multiple types are present in the data.
        
        Args:
            types_found (set): Set of type names found in sample values.
            
        Returns:
            str: Most specific type name from the set, based on priority:
                Boolean > Integer > Float > URL > Email > String > List > Map > Unknown
        """
        # Priority order for type selection
        type_priority = ["Boolean", "Integer", "Float", "URL", "Email", "String", "List", "Map"]

        for type_name in type_priority:
            if type_name in types_found:
                return type_name

        return "Unknown"

    def _determine_property_type(self, sample_values: list) -> str:
        """Determine the Neo4j property type from sample values.
        
        Analyzes a list of sample property values to determine the most
        appropriate type. Collects all types found and selects the most
        specific one.
        
        Args:
            sample_values (list): List of sample values from the property
                to analyze. Can be empty.
            
        Returns:
            str: Neo4j property type name. Returns "Unknown" if no sample
                values provided or if types cannot be determined.
        """
        if not sample_values:
            return "Unknown"

        # Check each sample value to determine type
        types_found = set()

        for value in sample_values:
            value_type = self._get_value_type(value)
            if value_type:
                types_found.add(value_type)

        # Return the most specific type found
        return self._select_most_specific_type(types_found)

    def _create_success_message(self, host: str, database: str) -> str:
        """Create a success message based on connection details.
        
        Generates a human-readable success message for Neo4j connection
        attempts, with different messages for cloud vs. local instances.
        
        Args:
            host (str): Database host address that was successfully connected to.
            database (str): Database name that was connected to.
            
        Returns:
            str: Success message formatted with database and host information.
                Different messages for cloud vs. local Neo4j instances.
        """
        if self.is_serverless_database(host):
            return SUCCESS_CONNECTED_NEO4J_CLOUD.format(database=database, host=host)
        else:
            return SUCCESS_CONNECTED_NEO4J.format(database=database, host=host)

    def _mask_password(self, connection_uri: str) -> str:
        """Mask password in connection URI for logging.
        
        Replaces password values in connection URIs with "***" for secure
        logging. Uses regex to find and replace password=... patterns.
        
        Args:
            connection_uri (str): Original connection URI that may contain
                a password parameter.
            
        Returns:
            str: Connection URI with password masked as "***" for security.
        """
        # Password masking function for secure logging
        return re.sub(r'password=[^\s]+', 'password=***', connection_uri)  # NOSONAR

    def get_relationships(self, request: DatabaseConnectionRequest) -> Dict[str, Any]:
        """Get comprehensive relationship information from Neo4j.
        
        Retrieves all relationship types from the Neo4j database and for each
        relationship type, determines the source and target node labels to
        create relationship patterns.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            
        Returns:
            Dict[str, Any]: Dictionary mapping relationship type names to
                relationship information dictionaries containing:
                - description (str): Human-readable relationship description
                - source_label (str): Source node label
                - target_label (str): Target node label
                - direction (str): Relationship direction ("OUTGOING")
                - pattern (str): Cypher pattern representation
                - type (str): Always "relationship"
                Returns empty dictionary on error.
        """
        driver = None
        try:
            # Create connection URI
            connection_uri = self.create_connection_string(request)

            # Connect to database
            driver = GraphDatabase.driver(
                connection_uri,
                auth=(request.username, request.password),  # NOSONAR
                connection_timeout=request.timeout or self.default_timeout
            )

            # Use default database if not specified
            database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
            database_name = database_name.replace(' ', '_')

            with driver.session(database=database_name) as session:
                # Get all relationship types
                rel_types_query = "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
                rel_types_result = session.run(rel_types_query)

                relationships = {}

                for record in rel_types_result:
                    rel_type = record["relationshipType"]

                    # Get relationship pattern (source and target nodes)
                    pattern_query = f"""
                        MATCH (source)-[r:`{rel_type}`]->(target)
                        WITH labels(source) as source_labels, 
                             labels(target) as target_labels
                        RETURN DISTINCT source_labels[0] as source,
                                        target_labels[0] as target
                        LIMIT 1
                    """

                    try:
                        pattern_result = session.run(pattern_query)
                        pattern_record = pattern_result.single()

                        if pattern_record:
                            source = pattern_record["source"]
                            target = pattern_record["target"]

                            # Create human-readable description
                            description = f"{source} {rel_type.lower().replace('_', ' ')} {target}"

                            relationships[rel_type] = {
                                "description": description,
                                "source_label": source,
                                "target_label": target,
                                "direction": "OUTGOING",
                                "pattern": f"({source})-[:{rel_type}]->({target})",
                                "type": "relationship"
                            }
                        else:
                            # Fallback to minimal format if no instances found
                            relationships[rel_type] = {
                                "description": f"Relationship type {rel_type}",
                                "type": "relationship"
                            }
                    except Exception as e:
                        self.logger.warning(
                            WARNING_FAILED_GET_PATTERN_RELATIONSHIP.format(rel_type=rel_type, error=str(e)))
                        # Fallback to minimal format
                        relationships[rel_type] = {
                            "description": f"Relationship type {rel_type}",
                            "type": "relationship"
                        }

                return relationships

        except Exception as e:
            self.logger.error(ERROR_FETCHING_RELATIONSHIPS_NEO4J.format(error=str(e)))
            # Return empty dict on error
            return {}
        finally:
            # Ensure driver is always closed
            if driver:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.warning(WARNING_ERROR_CLOSING_NEO4J_DRIVER.format(error=e))

    def get_tables(self, request: DatabaseConnectionRequest) -> list:
        """Get list of labels (equivalent to tables) from Neo4j database.
        
        In Neo4j, node labels are equivalent to tables in relational databases.
        This method retrieves all node labels and their node counts.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            
        Returns:
            list: List of label dictionaries, each containing:
                - name (str): Label name
                - type (str): Always "node_label"
                - estimated_rows (int): Number of nodes with this label
                - size (str): Human-readable size description
                - icon (str): Icon identifier for UI display ("node")
            
        Raises:
            DatabaseConnectionException: If connection fails or query execution
                fails.
        """
        driver = None
        try:
            # Create connection URI
            connection_uri = self.create_connection_string(request)

            # Connect to database
            driver = GraphDatabase.driver(
                connection_uri,
                auth=(request.username, request.password),  # NOSONAR
                connection_timeout=request.timeout or self.default_timeout
            )

            # Use default database if not specified
            database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
            # Clean database name - remove any spaces or special characters
            database_name = database_name.replace(' ', '_')
            with driver.session(database=database_name) as session:
                # First get all labels
                labels_query = "CALL db.labels() YIELD label RETURN label ORDER BY label"
                labels_result = session.run(labels_query)
                labels = []

                # For each label, get the count
                for record in labels_result:
                    label_name = record["label"]
                    # Use dynamic query to count nodes with this label
                    # Use string concatenation to avoid shell interpretation of backticks
                    count_query = "MATCH (n:`" + label_name + "`) RETURN count(n) as count"
                    count_result = session.run(count_query)
                    count_record = count_result.single()
                    count = count_record["count"] if count_record else 0

                    labels.append({
                        "name": label_name,
                        "type": "node_label",
                        "estimated_rows": count,
                        "size": f"{count} nodes",
                        "icon": "node"  # Neo4j-specific icon
                    })

                return labels

        except Exception as e:
            self.logger.error(ERROR_FETCHING_LABELS_NEO4J.format(error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_LABELS.format(error=str(e)),
                error_code="LABEL_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e)}
            )
        finally:
            # Ensure driver is always closed
            if driver:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.warning(WARNING_ERROR_CLOSING_NEO4J_DRIVER.format(error=e))

    def get_table_data(self, request: DatabaseConnectionRequest, table_name: str, limit: int = 10, offset: int = 0) -> \
    Tuple[list, int]:
        """Get actual data from a specific Neo4j label with pagination support.

        Retrieves paginated node data for a specific label (equivalent to table
        in relational databases). Includes node properties, ID, and labels.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the label (node label) to fetch data from.
            limit (int): Maximum number of nodes to return. Defaults to 10.
            offset (int): Number of nodes to skip for pagination. Defaults to 0.

        Returns:
            Tuple[list, int]: Tuple containing:
                - list: List of node dictionaries, each containing:
                    - All node properties (serialized)
                    - _id (int): Neo4j internal node ID
                    - _labels (list): List of labels on the node
                - int: Total number of nodes with this label

        Raises:
            DatabaseConnectionException: If connection fails, label doesn't exist,
                or query execution fails.
        """
        driver = None
        try:
            connection_uri = self.create_connection_string(request)
            driver = GraphDatabase.driver(
                connection_uri,
                auth=(request.username, request.password),
                connection_timeout=request.timeout or self.default_timeout
            )

            # Use default database if not specified
            database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
            # Clean database name - remove any spaces or special characters
            database_name = database_name.replace(' ', '_')
            with driver.session(database=database_name) as session:
                # First, get total count
                count_query = "MATCH (n:`" + table_name + "`) RETURN count(n) as total_count"
                count_result = session.run(count_query)
                total_count = count_result.single()["total_count"]

                # Fetch nodes with pagination
                data_query = """
                MATCH (n:`""" + table_name + """`)
                RETURN n
                SKIP """ + str(offset) + """
                LIMIT """ + str(limit)
                result = session.run(data_query)

                # Convert nodes to dictionaries with proper serialization
                node_data = []
                for record in result:
                    node = record["n"]
                    node_dict = self._serialize_neo4j_node_properties(node)
                    # Add node ID and labels for context
                    node_dict["_id"] = node.id
                    node_dict["_labels"] = list(node.labels)
                    node_data.append(node_dict)

                return node_data, total_count

        except Exception as e:
            self.logger.error(ERROR_FETCHING_DATA_NEO4J_LABEL.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_DATA_FROM_LABEL.format(label_name=table_name, error=str(e)),
                error_code="LABEL_DATA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "label_name": table_name}
            )
        finally:
            # Ensure driver is always closed
            if driver:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.warning(WARNING_ERROR_CLOSING_NEO4J_DRIVER.format(error=e))

    def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """Get schema information for a specific Neo4j label (equivalent to table schema).

        Retrieves property schema information for a Neo4j label by analyzing
        actual property values in nodes. Determines property types from sample
        values since Neo4j is schema-less.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters including host, port, credentials, and database name.
            table_name (str): Name of the label (node label) to fetch schema from.

        Returns:
            list: List of property schema dictionaries, each containing:
                - column_name (str): Property name (using "column_name" for
                    consistency with relational database terminology)
                - data_type (str): Detected property type (Boolean, Integer,
                    Float, URL, Email, String, List, Map, or Unknown)

        Raises:
            DatabaseConnectionException: If connection fails, label doesn't exist,
                or query execution fails.
        """
        driver = None
        try:
            connection_uri = self.create_connection_string(request)
            driver = GraphDatabase.driver(
                connection_uri,
                auth=(request.username, request.password),
                connection_timeout=request.timeout or self.default_timeout
            )

            # Use default database if not specified
            database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
            # Clean database name - remove any spaces or special characters
            database_name = database_name.replace(' ', '_')
            with driver.session(database=database_name) as session:
                # Get property schema for the label with actual data types
                schema_query = """
                CALL db.propertyKeys() YIELD propertyKey
                MATCH (n:`""" + table_name + """`)
                WHERE n[propertyKey] IS NOT NULL
                WITH propertyKey, collect(n[propertyKey]) as sample_values, 
                     count(n[propertyKey]) as non_null_count,
                     count(*) as total_count
                RETURN DISTINCT propertyKey, 
                       non_null_count,
                       total_count,
                       sample_values[0..5] as sample_values
                ORDER BY propertyKey
                """

                result = session.run(schema_query)

                # Convert to list of dictionaries
                schema_data = []

                for record in result:
                    property_key = record["propertyKey"]
                    _non_null_count = record["non_null_count"]
                    _total_count = record["total_count"]
                    sample_values = record["sample_values"]

                    # Determine actual data type from sample values
                    actual_type = self._determine_property_type(sample_values)

                    property_info = {
                        "column_name": property_key,
                        "data_type": actual_type
                    }
                    schema_data.append(property_info)

                return schema_data

        except Exception as e:
            self.logger.error(ERROR_FETCHING_SCHEMA_NEO4J_LABEL.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_SCHEMA_FROM_LABEL.format(label_name=table_name, error=str(e)),
                error_code="LABEL_SCHEMA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "label_name": table_name}
            )
        finally:
            # Ensure driver is always closed
            if driver:
                try:
                    driver.close()
                except Exception as e:
                    self.logger.warning(WARNING_ERROR_CLOSING_NEO4J_DRIVER.format(error=e))
