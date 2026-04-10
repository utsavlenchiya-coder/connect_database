"""
Database Detection Utilities

Provides functions to detect database types from host strings and validate
connection parameters beyond Pydantic validation.
"""

from typing import Optional, Tuple, List

from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.constants import (
    ERROR_HOST_CANNOT_BE_EMPTY,
    ERROR_DATABASE_FILE_PATH_REQUIRED_SQLITE,
    ERROR_USERNAME_REQUIRED,
    ERROR_PASSWORD_REQUIRED,
    ERROR_DATABASE_NAME_REQUIRED,
)


def detect_database_from_host(host: str) -> Optional[str]:
    """
    Auto-detect database type from host string.
    
    Args:
        host (str): Host address or connection string.
        
    Returns:
        Optional[str]: Detected database type or None.
        
    Example:
        >>> detect_database_from_host("neon.tech")
        'postgresql'
        >>> detect_database_from_host("planetscale.com")
        'mysql'
    """
    host_lower = host.lower()
    
    # PostgreSQL providers
    if any(provider in host_lower for provider in ['neon.tech', 'supabase', 'render.com']):
        return 'postgresql'
    
    # MySQL providers
    if any(provider in host_lower for provider in ['planetscale', 'railway.app']):
        return 'mysql'
    
    # Neo4j providers
    if 'neo4j' in host_lower or 'aura' in host_lower:
        return 'neo4j'
    
    # Elasticsearch providers
    if 'elastic' in host_lower or 'opensearch' in host_lower:
        return 'elasticsearch'
    
    # SQLite file extensions
    if host_lower.endswith('.db') or host_lower.endswith('.sqlite') or host_lower.endswith('.sqlite3'):
        return 'sqlite'
    
    return None


def validate_connection_params(request: DatabaseConnectionRequest) -> Tuple[bool, List[str]]:
    """
    Validate connection parameters beyond Pydantic validation.
    
    Args:
        request (DatabaseConnectionRequest): Database connection request.
        
    Returns:
        Tuple[bool, List[str]]: Tuple of (is_valid, list_of_errors).
    """
    errors = []
    
    # Port validation
    if request.port < 0 or request.port > 65535:
        errors.append("Port must be between 0 and 65535")
    
    # Database-specific validation
    if request.database_type == DatabaseType.SQLITE:
        if not request.host:
            errors.append(ERROR_DATABASE_FILE_PATH_REQUIRED_SQLITE)
    else:
        if not request.username:
            errors.append(ERROR_USERNAME_REQUIRED.format(database_type=request.database_type))
        if not request.password:
            errors.append(ERROR_PASSWORD_REQUIRED.format(database_type=request.database_type))
        if not request.database and request.database_type != DatabaseType.NEO4J:
            errors.append(ERROR_DATABASE_NAME_REQUIRED.format(database_type=request.database_type))
    
    # Host validation
    if not request.host or not request.host.strip():
        errors.append(ERROR_HOST_CANNOT_BE_EMPTY)
    
    return not errors, errors


def get_default_port(database_type: str) -> int:
    """
    Get the default port for a database type.
    
    Args:
        database_type (str): Type of database.
        
    Returns:
        int: Default port number.
    """
    default_ports = {
        "postgresql": 5432,
        "mysql": 3306,
        "sqlite": 0,
        "neo4j": 7687,
        "elasticsearch": 9200
    }
    
    return default_ports.get(database_type.lower(), 0)

