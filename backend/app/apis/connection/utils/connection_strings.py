"""
Connection String Utilities

Handles building database connection strings for all supported database types.
Encodes credentials and formats connection strings according to database-specific requirements.
"""

from typing import Tuple
from urllib.parse import quote_plus

from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


def _encode_credentials(username: str, password: str, mask_password: bool) -> Tuple[str, str]:
    """
    Encode username and password for connection strings.
    
    Args:
        username (str): Username to encode.
        password (str): Password to encode.
        mask_password (bool): Whether to mask the password.
    
    Returns:
        Tuple[str, str]: Tuple of (encoded_username, encoded_password).
    """
    masked_pass = "****" if mask_password else password
    encoded_user = quote_plus(username) if not mask_password else username
    encoded_password = quote_plus(masked_pass) if not mask_password else masked_pass
    return encoded_user, encoded_password


def _build_postgresql_string(request: DatabaseConnectionRequest, mask_password: bool) -> str:
    """
    Build PostgreSQL connection string.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request.
        mask_password (bool): Whether to mask the password in the string.
    
    Returns:
        str: PostgreSQL connection string.
    """
    encoded_user, encoded_password = _encode_credentials(request.username, request.password, mask_password)
    conn_str = f"postgresql://{encoded_user}:{encoded_password}@{request.host}:{request.port}/{request.database}"  # NOSONAR
    return f"{conn_str}?sslmode=require" if request.ssl else conn_str


def _build_mysql_string(request: DatabaseConnectionRequest, mask_password: bool) -> str:
    """
    Build MySQL connection string.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request.
        mask_password (bool): Whether to mask the password in the string.
    
    Returns:
        str: MySQL connection string.
    """
    encoded_user, encoded_password = _encode_credentials(request.username, request.password, mask_password)
    conn_str = f"mysql://{encoded_user}:{encoded_password}@{request.host}:{request.port}/{request.database}"
    return f"{conn_str}?ssl=true" if request.ssl else conn_str


def _build_neo4j_string(request: DatabaseConnectionRequest, mask_password: bool) -> str:
    """
    Build Neo4j connection string.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request.
        mask_password (bool): Whether to mask the password in the string.
    
    Returns:
        str: Neo4j connection string.
    """
    encoded_user, encoded_password = _encode_credentials(request.username, request.password, mask_password)
    return f"bolt://{encoded_user}:{encoded_password}@{request.host}:{request.port}"


def _build_elasticsearch_string(request: DatabaseConnectionRequest, mask_password: bool) -> str:
    """
    Build Elasticsearch connection string.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request.
        mask_password (bool): Whether to mask the password in the string.
    
    Returns:
        str: Elasticsearch connection string.
    """
    protocol = "https" if request.ssl else "http"
    encoded_user, encoded_password = _encode_credentials(request.username, request.password, mask_password)
    return f"{protocol}://{encoded_user}:{encoded_password}@{request.host}:{request.port}"


def build_connection_string(
    request: DatabaseConnectionRequest,
    mask_password: bool = False
) -> str:
    """
    Build a connection string for the given database configuration.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request with credentials.
        mask_password (bool): Whether to mask the password in the string.
        
    Returns:
        str: Connection string formatted for the specific database type.
        
    Raises:
        ValueError: If the database type is unsupported
        
    Example:
        >>> request = DatabaseConnectionRequest(
        ...     database_type="postgresql",
        ...     host="localhost",
        ...     port=5432,
        ...     username="user",
        ...     password="pass",
        ...     database="mydb"
        ... )
        >>> build_connection_string(request)
        'postgresql://user:pass@localhost:5432/mydb'
    """
    builders = {
        DatabaseType.POSTGRESQL: _build_postgresql_string,
        DatabaseType.MYSQL: _build_mysql_string,
        DatabaseType.NEO4J: _build_neo4j_string,
        DatabaseType.ELASTICSEARCH: _build_elasticsearch_string,
        DatabaseType.SQLITE: lambda r, m: f"sqlite:///{r.host}",
    }
    
    builder = builders.get(request.database_type)
    if not builder:
        raise ValueError(f"Unsupported database type: {request.database_type}")
    
    return builder(request, mask_password)

