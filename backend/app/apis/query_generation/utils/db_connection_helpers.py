"""
Connection Utilities

Helpers for building database connection requests.
"""

from typing import Dict, Any
import logging

from fastapi import HTTPException, status

from app.apis.connection.schemas import DatabaseConnectionRequest

logger = logging.getLogger(__name__)


def build_connection_request_from_dict(connection_data: Dict[str, Any]) -> DatabaseConnectionRequest:
    """
    Build DatabaseConnectionRequest from dictionary.
    
    Args:
        connection_data (Dict[str, Any]): Dictionary with connection parameters
        
    Returns:
        DatabaseConnectionRequest: DatabaseConnectionRequest object
        
    Example:
        >>> data = {"database_type": "postgresql", "host": "localhost", "port": 5432}
        >>> build_connection_request_from_dict(data)
    """
    # Log connection parameters for debugging cache key matching
    logger.info(f"🔧 [BUILD CONNECTION] Building request from dict:")
    logger.info(f"   database_type: {connection_data.get('database_type')}")
    logger.info(f"   host: {connection_data.get('host')}")
    logger.info(f"   port: {connection_data.get('port')} (type: {type(connection_data.get('port'))})")
    logger.info(f"   database: {connection_data.get('database')}")
    logger.info(f"   username: {connection_data.get('username')}")
    
    return DatabaseConnectionRequest(
        database_type=connection_data.get("database_type", "postgresql"),
        host=connection_data.get("host", "localhost"),
        port=int(connection_data.get("port", 5432)),
        username=connection_data.get("username", ""),
        password=connection_data.get("password", ""),
        database=connection_data.get("database", ""),
        ssl=connection_data.get("ssl"),
        timeout=connection_data.get("timeout")
    )


def create_connection_request(connection_data: Dict) -> DatabaseConnectionRequest:
    """Create DatabaseConnectionRequest from connection data dictionary.
    
    Convenience function to create a DatabaseConnectionRequest object from
    a dictionary of connection parameters.
    
    Args:
        connection_data (Dict[str, Any]): Dictionary containing connection parameters:
            - database_type: Type of database
            - host: Database host
            - port: Database port
            - username: Database username
            - password: Database password
            - database: Database name
            - ssl: Optional SSL flag
            - timeout: Optional timeout value
    
    Returns:
        DatabaseConnectionRequest: DatabaseConnectionRequest object with connection parameters.
    """
    
    return DatabaseConnectionRequest(
        database_type=connection_data.get("database_type", "postgresql"),
        host=connection_data.get("host", "localhost"),
        port=int(connection_data.get("port", 5432)),
        username=connection_data.get("username", ""),
        password=connection_data.get("password", ""),
        database=connection_data.get("database", ""),
        ssl=connection_data.get("ssl"),
        timeout=connection_data.get("timeout")
    )


def is_insert_query(query: str) -> bool:
    """
    Check if query is an INSERT query.
    
    Supports both SQL INSERT and Elasticsearch JSON insert format.
    
    Args:
        query (str): Query string (SQL or JSON)
        
    Returns:
        bool: True if INSERT query, False otherwise
        
    Example:
        >>> is_insert_query("INSERT INTO users VALUES (...)")
        True
        >>> is_insert_query('{"doc": {"name": "John"}}')
        True
    """
    upper = query.strip().upper()
    if upper.startswith("INSERT"):
        return True
    low = query.lower()
    return ('"doc"' in low) or ('"document"' in low)


def validate_database_type_for_insert(db_type: str) -> None:
    """
    Validate that database type supports INSERT operations.
    
    Args:
        db_type (str): Database type string
        
    Returns:
        None: This function validates and raises exception if invalid.
        
    Raises:
        HTTPException: If database type doesn't support INSERT
        
    Example:
        >>> validate_database_type_for_insert("postgresql")  # OK
        >>> validate_database_type_for_insert("mysql")  # OK
        >>> validate_database_type_for_insert("sqlite")  # Raises HTTPException
    """
    
    if db_type not in ["postgresql", "mysql", "elasticsearch"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"INSERT operations are only allowed for PostgreSQL, MySQL, and Elasticsearch databases. Current database type: {db_type}"
        )

