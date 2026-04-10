"""
Database Connection Request and Response Models

This module contains all models related to database connection requests,
responses, and connection information.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any

from app.apis.connection.schemas.common import DatabaseType, ConnectionStatus
from app.core.constants import (
    ERROR_PORT_RANGE,
    EXAMPLE_TIMESTAMP_ISO,
    ERROR_HOST_CANNOT_BE_EMPTY_OR_WHITESPACE,
    ERROR_DATABASE_FILE_PATH_REQUIRED,
    ERROR_USERNAME_REQUIRED_ELASTICSEARCH,
    ERROR_PASSWORD_REQUIRED_ELASTICSEARCH,
    ERROR_USERNAME_REQUIRED_NON_SQLITE,
    ERROR_PASSWORD_REQUIRED_NON_SQLITE,
    ERROR_DATABASE_NAME_REQUIRED_NON_SQLITE,
    ERROR_DATABASE_FILE_PATH_CANNOT_BE_EMPTY,
)
from pydantic import BaseModel, Field, field_validator, model_validator


class DatabaseConnectionRequest(BaseModel):
    """
    Request model for database connection validation.
    
    Validates all required fields for database connection attempts.
    """

    database_type: DatabaseType = Field(
        ...,
        description="Type of database (postgresql, mysql, sqlite, or neo4j)",
        example="postgresql"
    )
    host: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Database server host address",
        example="localhost"
    )
    port: int = Field(
        default=0,
        ge=0,
        le=65535,
        description="Database server port (0 for SQLite)",
        example=5432
    )
    username: str = Field(
        default="",
        max_length=255,
        description="Database username (not required for SQLite)",
        example="myuser"
    )
    password: str = Field(  # NOSONAR - Schema field definition, not credential
        default="",
        description="Database password (not required for SQLite)"
    )
    database: str = Field(
        default="",
        max_length=255,
        description="Database name (not required for SQLite)",
        example="mydatabase"
    )
    ssl: Optional[bool] = Field(
        default=None,
        description="Whether to use SSL connection (auto-detected if not specified)"
    )
    timeout: Optional[int] = Field(
        default=None,
        ge=1,
        le=60,  # Increased to 60s to allow schema prefetch to complete (typically takes 5-10s)
        description="Connection timeout in seconds (default: 5, max: 60 for prefetch operations)"
    )
    certificate_path: Optional[str] = Field(
        default=None,
        description="Path to SSL certificate file (for Elasticsearch)"
    )

    @field_validator("host")
    @classmethod
    def validate_host(cls, v):
        """
        Validate host format.
        
        Args:
            cls (type): The class this validator belongs to.
            v (str): Host value to validate.
    
        Returns:
            str: Validated and stripped host value.
            
        Raises:
            ValueError: If host is empty or contains only whitespace.
        """
        if not v.strip():
            raise ValueError(ERROR_HOST_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("username")
    @classmethod
    def validate_username(cls, v):
        """
        Validate username format.
        
        Args:
            cls (type): The class this validator belongs to.
            v (str): Username value to validate.
    
        Returns:
            str: Validated and stripped username value (empty string if None).
        """
        # Allow empty username for SQLite
        return v.strip() if v else ""

    @field_validator("database")
    @classmethod
    def validate_database(cls, v):
        """
        Validate database name format.
        
        Args:
            cls (type): The class this validator belongs to.
            v (str): Database name value to validate.
    
        Returns:
            str: Validated and stripped database name value (empty string if None).
        """
        # Allow empty database name for SQLite
        return v.strip() if v else ""

    @field_validator("port")
    @classmethod
    def validate_port(cls, v):
        """
        Validate port number.
        
        Args:
            cls (type): The class this validator belongs to.
            v (int): Port number to validate.
    
        Returns:
            int: Validated port number.
        
        Raises:
            ValueError: If port is out of valid range (0-65535).
        """
        if v < 0 or v > 65535:
            raise ValueError(ERROR_PORT_RANGE)
        return v

    @model_validator(mode='after')
    def validate_database_type_port(self):
        """
        Validate port against database type.
        
        Returns:
            DatabaseConnectionRequest: Self instance after validation.
        """
        database_type = self.database_type
        port = self.port

        # Define standard ports for each database type
        standard_ports = {
            DatabaseType.POSTGRESQL: [5432, 5433, 5434],
            DatabaseType.MYSQL: [3306, 3307, 4080],  # 4080 for SkySQL serverless
            DatabaseType.NEO4J: [7687, 7474],
        }

        # Validate port is within expected range for database types that use it
        # SQLite doesn't use ports, and we allow custom ports for all database types
        # This is primarily for validation, not enforcement
        if database_type in standard_ports and port not in standard_ports[database_type]:
            # Allow custom ports but this could be logged as non-standard if needed
            pass

        return self

    def _validate_sqlite_fields(self):
        """Validate SQLite-specific fields.
        
        For SQLite databases, validates that the host field (which contains
        the database file path) is not empty.
        
        Raises:
            ValueError: If the database file path (host field) is empty or
                contains only whitespace.
        """
        if not self.host.strip():
            raise ValueError(ERROR_DATABASE_FILE_PATH_REQUIRED)

    def _validate_elasticsearch_fields(self):
        """Validate Elasticsearch-specific fields.
        
        For Elasticsearch databases, validates that username and password
        are provided, as they are required for Elasticsearch connections.
        
        Raises:
            ValueError: If username is empty or contains only whitespace.
            ValueError: If password is empty or contains only whitespace.
        
        Note:
            Certificate path validation is handled at the driver level for
            better flexibility. The driver will handle certificate requirements
            intelligently based on connection type.
        """
        if not self.username.strip():
            raise ValueError(ERROR_USERNAME_REQUIRED_ELASTICSEARCH)
        if not self.password.strip():
            raise ValueError(ERROR_PASSWORD_REQUIRED_ELASTICSEARCH)
        # Note: Certificate path validation moved to driver level for better flexibility
        # The driver will handle certificate requirements intelligently based on connection type

    def _is_serverless_host(self, host: str) -> bool:
        """Check if the host is a serverless/cloud Elasticsearch instance.
        
        Detects cloud-based Elasticsearch services by checking the host address
        for known cloud provider indicators. Used internally for validation
        purposes.
        
        Args:
            host (str): Host name or URL to check for cloud provider indicators.
                Case-insensitive matching is performed.
    
        Returns:
            bool: True if host appears to be a serverless/cloud Elasticsearch
                instance (contains any of the known cloud provider indicators),
                False otherwise.
        """
        serverless_indicators = [
            'bonsaisearch.net',
            'elastic-cloud.com',
            'es.amazonaws.com',
            'opensearch',
            'cloud.elastic.co',
            'found.io',
            'elasticcloud',
            'azure.com',
            'gcp.com'
        ]

        host_lower = host.lower()
        return any(indicator in host_lower for indicator in serverless_indicators)

    def _validate_standard_database_fields(self):
        """Validate fields for standard databases (PostgreSQL, MySQL, Neo4j).
        
        Validates that username, password, and database name are provided
        for standard relational databases. Neo4j is exempt from database
        name requirement as it uses a default database.
        
        Raises:
            ValueError: If username is empty or contains only whitespace.
            ValueError: If password is empty or contains only whitespace.
            ValueError: If database name is empty (except for Neo4j).
        """
        if not self.username.strip():
            raise ValueError(ERROR_USERNAME_REQUIRED_NON_SQLITE)
        if not self.password.strip():
            raise ValueError(ERROR_PASSWORD_REQUIRED_NON_SQLITE)
        if not self.database.strip() and self.database_type != DatabaseType.NEO4J:
            raise ValueError(ERROR_DATABASE_NAME_REQUIRED_NON_SQLITE)

    @model_validator(mode='after')
    def validate_database_specific_fields(self):
        """Validate database-specific field requirements.
        
        Pydantic model validator that runs after field validation. Routes to
        the appropriate database-specific validator based on database_type.
        SQLite and Elasticsearch have custom validators, while other databases
        use the standard validator.
        
        Returns:
            DatabaseConnectionRequest: Returns self after validation passes.
        
        Raises:
            ValueError: If validation fails for any database-specific field
                requirements. Error messages are specific to the database type.
        """
        validators = {
            DatabaseType.SQLITE: self._validate_sqlite_fields,
            DatabaseType.ELASTICSEARCH: self._validate_elasticsearch_fields,
        }

        validator = validators.get(self.database_type, self._validate_standard_database_fields)
        validator()

        return self

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "example_user",
                "password": "example_password_redacted",
                "database": "mydatabase",
                "ssl": True,
                "timeout": 5
            }
        }
    }


class DatabaseConnectionInfo(BaseModel):
    """Information about a database connection.
    
    Contains connection parameters that were used for a database connection
    attempt. This information is included in connection responses to provide
    transparency about the connection configuration.
    
    Attributes:
        host (str): Database host address that was connected to.
        port (int): Database port number that was used.
        database (str): Database name that was connected to.
        username (str): Database username that was used (password is excluded
            for security).
        ssl_enabled (bool): Whether SSL/TLS was enabled for the connection.
        timeout (int): Connection timeout value in seconds that was used.
    """

    host: str = Field(..., description="Database host")
    port: int = Field(..., description="Database port")
    database: str = Field(..., description="Database name")
    username: str = Field(..., description="Database username")
    ssl_enabled: bool = Field(..., description="Whether SSL is enabled")
    timeout: int = Field(..., description="Connection timeout")

    model_config = {
        "json_schema_extra": {
            "example": {
                "host": "localhost",
                "port": 5432,
                "database": "mydatabase",
                "username": "myuser",
                "ssl_enabled": True,
                "timeout": 5
            }
        }
    }


class DatabaseConnectionResponse(BaseModel):
    """
    Response model for database connection validation results.
    
    Provides comprehensive information about connection attempts.
    """

    success: bool = Field(
        ...,
        description="Whether the connection was successful"
    )
    status: ConnectionStatus = Field(
        ...,
        description="Connection status"
    )
    message: str = Field(
        ...,
        description="Human-readable message about the connection result"
    )
    connection_info: Optional[DatabaseConnectionInfo] = Field(
        default=None,
        description="Information about the connection parameters used"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code if connection failed"
    )
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional error details if connection failed"
    )
    response_time_ms: Optional[float] = Field(
        default=None,
        description="Connection response time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the connection attempt"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "status": "success",
                "message": "Successfully connected to PostgreSQL database",
                "connection_info": {
                    "host": "localhost",
                    "port": 5432,
                    "database": "mydatabase",
                    "username": "myuser",
                    "ssl_enabled": True,
                    "timeout": 5
                },
                "response_time_ms": 150.5,
                "timestamp": EXAMPLE_TIMESTAMP_ISO
            }
        }
    }


class ConnectionTestRequest(BaseModel):
    """Simplified request model for quick connection tests.
    
    A simplified version of DatabaseConnectionRequest for quick connection
    testing. Contains only the essential connection parameters without
    optional fields like SSL settings or timeout.
    
    Attributes:
        database_type (DatabaseType): Type of database to connect to.
        host (str): Database host address.
        port (int): Database port number.
        username (str): Database username.
        password (str): Database password.
        database (str): Database name.
    """

    database_type: DatabaseType = Field(..., description="Database type")
    host: str = Field(..., description="Database host")
    port: int = Field(..., description="Database port")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")  # NOSONAR
    database: str = Field(..., description="Database name")

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "example_user",
                "password": "***",  # NOSONAR - Example documentation only
                "database": "testdb"
            }
        }
    }


class SQLiteConnectionRequest(BaseModel):
    """Request model for SQLite database connection validation.
    
    Simplified request model specifically for SQLite database connections.
    SQLite uses file-based connections, so it only requires the database file
    path rather than host, port, username, and password.
    
    Attributes:
        database_type (DatabaseType): Always set to DatabaseType.SQLITE.
        database_file_path (str): Path to the SQLite database file. Must be
            a non-empty string.
        timeout (Optional[int]): Connection timeout in seconds. Defaults to
            None (uses service default). Range: 1-60 seconds (increased to
            allow schema prefetch operations which typically take 5-10 seconds).
    """

    database_type: DatabaseType = Field(
        default=DatabaseType.SQLITE,
        description="Database type (always sqlite for this request)",
        example="sqlite"
    )
    database_file_path: str = Field(
        ...,
        min_length=1,
        description="Path to the SQLite database file",
        example="/path/to/database.db"
    )
    timeout: Optional[int] = Field(
        default=None,
        ge=1,
        le=60,  # Increased to 60s to allow schema prefetch to complete (typically takes 5-10s)
        description="Connection timeout in seconds (default: 5, max: 60 for prefetch operations)"
    )

    @field_validator("database_file_path")
    @classmethod
    def validate_database_file_path(cls, v):
        """Validate database file path.
        
        Pydantic field validator that ensures the database file path is not
        empty or whitespace-only. Strips leading and trailing whitespace.
        
        Args:
            cls (type): The class this validator belongs to.
            v (str): Database file path to validate.
    
        Returns:
            str: Validated and stripped file path with leading/trailing
                whitespace removed.
        
        Raises:
            ValueError: If file path is empty or contains only whitespace after
                stripping. Error message: ERROR_DATABASE_FILE_PATH_CANNOT_BE_EMPTY.
        """
        if not v.strip():
            raise ValueError(ERROR_DATABASE_FILE_PATH_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "database_type": "sqlite",
                "database_file_path": "/path/to/database.db",
                "timeout": 5
            }
        }
    }
