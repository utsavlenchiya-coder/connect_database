"""
Database Error Parsing Utilities

Provides database-specific error parsing and human-readable error messages.
Maps raw database errors to user-friendly suggestions.
"""

from typing import Dict, Any

from app.core.constants import (
    ERROR_DEFAULT_MESSAGE,
    ERROR_INVALID_USERNAME_OR_PASSWORD,
    ERROR_INVALID_NEO4J_CREDENTIALS,
    ERROR_INVALID_ELASTICSEARCH_CREDENTIALS,
)


def _parse_postgresql_error(error_str: str) -> str:
    """
    Parse PostgreSQL-specific error and return suggestion.
    
    Args:
        error_str (str): Error message string.
    
    Returns:
        str: Human-readable error suggestion.
    """
    if "connection refused" in error_str.lower():
        return "PostgreSQL server is not running or not accepting connections"
    elif "authentication failed" in error_str.lower():
        return ERROR_INVALID_USERNAME_OR_PASSWORD
    elif "database" in error_str.lower() and "does not exist" in error_str.lower():
        return "Database does not exist. Check the database name"
    elif "role" in error_str.lower() and "does not exist" in error_str.lower():
        return "User role does not exist. Check the username"
    return ERROR_DEFAULT_MESSAGE


def _parse_mysql_error(error_str: str) -> str:
    """
    Parse MySQL-specific error and return suggestion.
    
    Args:
        error_str (str): Error message string.
    
    Returns:
        str: Human-readable error suggestion.
    """
    if "access denied" in error_str.lower():
        return ERROR_INVALID_USERNAME_OR_PASSWORD
    elif "unknown database" in error_str.lower():
        return "Database does not exist. Check the database name"
    elif "can't connect" in error_str.lower():
        return "MySQL server is not running or not accessible"
    return ERROR_DEFAULT_MESSAGE


def _parse_sqlite_error(error_str: str) -> str:
    """
    Parse SQLite-specific error and return suggestion.
    
    Args:
        error_str (str): Error message string.
    
    Returns:
        str: Human-readable error suggestion.
    """
    if "unable to open database" in error_str.lower():
        return "Database file does not exist or is not accessible"
    elif "locked" in error_str.lower():
        return "Database is locked by another process"
    return ERROR_DEFAULT_MESSAGE


def _parse_neo4j_error(error_str: str) -> str:
    """
    Parse Neo4j-specific error and return suggestion.
    
    Args:
        error_str (str): Error message string.
    
    Returns:
        str: Human-readable error suggestion.
    """
    if "authentication" in error_str.lower():
        return ERROR_INVALID_NEO4J_CREDENTIALS
    elif "service unavailable" in error_str.lower():
        return "Neo4j server is not running or not accessible"
    return ERROR_DEFAULT_MESSAGE


def _parse_elasticsearch_error(error_str: str) -> str:
    """
    Parse Elasticsearch-specific error and return suggestion.
    
    Args:
        error_str (str): Error message string.
    
    Returns:
        str: Human-readable error suggestion.
    """
    if "unauthorized" in error_str.lower() or "401" in error_str:
        return ERROR_INVALID_ELASTICSEARCH_CREDENTIALS
    elif "connection refused" in error_str.lower():
        return "Elasticsearch server is not running or not accessible"
    return ERROR_DEFAULT_MESSAGE


def parse_database_error(error: Exception, database_type: str) -> Dict[str, Any]:
    """
    Parse database-specific errors into a standardized format.
    
    Args:
        error (Exception): Exception raised by database operation.
        database_type (str): Type of database.
        
    Returns:
        Dict[str, Any]: Parsed error information.
    """
    error_str = str(error)
    
    error_parsers = {
        "postgresql": _parse_postgresql_error,
        "mysql": _parse_mysql_error,
        "sqlite": _parse_sqlite_error,
        "neo4j": _parse_neo4j_error,
        "elasticsearch": _parse_elasticsearch_error,
    }
    
    parser = error_parsers.get(database_type)
    suggestion = parser(error_str) if parser else ERROR_DEFAULT_MESSAGE
    
    return {
        "error_type": type(error).__name__,
        "message": error_str,
        "database_type": database_type,
        "suggestion": suggestion
    }

