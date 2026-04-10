"""
Query Executor Utilities

Utility functions for query execution and result formatting.
"""

import base64
import json
from typing import Dict, Any, List

from app.core.constants import (
    WARNING_DELETE_PREVIEW_ONLY,
    WARNING_ELASTICSEARCH_DELETE_PREVIEW_BLOCKED
)


def detect_query_type(sql_query: str) -> str:
    """
    Detect the type of SQL query.
    
    Args:
        sql_query (str): SQL query string.
    
    Returns:
        str: Query type (SELECT, INSERT, UPDATE, DELETE, etc.).
    """
    sql_query_upper = sql_query.strip().upper()

    query_types = {
        "SELECT": "SELECT",
        "INSERT": "INSERT",
        "UPDATE": "UPDATE",
        "DELETE": "DELETE",
        "CREATE": "CREATE",
        "DROP": "DROP",
        "ALTER": "ALTER",
        "TRUNCATE": "TRUNCATE"
    }

    for key, value in query_types.items():
        if sql_query_upper.startswith(key):
            return value

    return "UNKNOWN"


def _format_neo4j_temporal(value) -> str:
    """
    Format Neo4j temporal types to string.
    
    Args:
        value (Any): Neo4j temporal value (DateTime, Date, Time, Duration, etc.).
    
    Returns:
        str: ISO format string representation of the temporal value.
    """
    # Try to convert to native Python datetime first (recommended approach)
    if hasattr(value, 'to_native'):
        try:
            native_dt = value.to_native()
            if hasattr(native_dt, 'isoformat'):
                return native_dt.isoformat()
            return str(native_dt)
        except Exception:
            pass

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


def _is_datetime_like(value: Any) -> bool:
    """
    Check if value is datetime-like (has isoformat method).
    
    Args:
        value (Any): Value to check.
    
    Returns:
        bool: True if value has isoformat method, False otherwise.
    """
    return hasattr(value, 'isoformat')


def _is_neo4j_temporal_type(value: Any) -> bool:
    """
    Check if value is a Neo4j temporal type.
    
    Args:
        value (Any): Value to check.
    
    Returns:
        bool: True if value is a Neo4j temporal type, False otherwise.
    """
    try:
        from neo4j.time import DateTime, Date, Time, Duration, LocalDateTime, LocalTime
        return isinstance(value, (DateTime, Date, Time, Duration, LocalDateTime, LocalTime))
    except (ImportError, AttributeError):
        try:
            import neo4j.time as neo4j_time
            return isinstance(value, neo4j_time.DateTime)
        except (ImportError, AttributeError):
            return False


def _is_neo4j_spatial_or_graph(value: Any) -> bool:
    """
    Check if value is a Neo4j spatial or graph type.
    
    Args:
        value (Any): Value to check.
    
    Returns:
        bool: True if value is a Neo4j spatial or graph type, False otherwise.
    """
    class_name = str(value.__class__)
    module_name = getattr(value.__class__, '__module__', '')
    if 'neo4j.spatial' in class_name or 'neo4j.spatial' in module_name:
        return True
    if 'neo4j.graph' in class_name:
        return True
    return False


def _is_neo4j_temporal_by_module(value: Any) -> bool:
    """
    Check if value is a Neo4j temporal type by examining module/class name.
    
    Args:
        value (Any): Value to check.
    
    Returns:
        bool: True if value appears to be a Neo4j temporal type, False otherwise.
    """
    class_name = str(value.__class__)
    module_name = getattr(value.__class__, '__module__', '')
    return ('neo4j.time' in module_name or 'neo4j.time' in class_name or (
            'DateTime' in class_name and ('neo4j' in module_name.lower() or 'neo4j' in class_name.lower())
    ))


def _format_special_object(value) -> Any:
    """
    Format special object types (Neo4j, datetime, etc.).
    
    Args:
        value (Any): Value to format.
    
    Returns:
        Any: Formatted value (string for temporal/spatial types, base64 for bytes, etc.).
    """
    if value is None:
        return None

    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(value).decode('utf-8')

    if _is_datetime_like(value):
        try:
            return value.isoformat()
        except Exception:
            return str(value)

    if not hasattr(value, '__class__'):
        return value

    if _is_neo4j_temporal_type(value) or _is_neo4j_temporal_by_module(value):
        return _format_neo4j_temporal(value)

    if _is_neo4j_spatial_or_graph(value):
        return str(value)

    return value


def _format_single_value(value: Any) -> Any:
    """
    Format a single value for JSON serialization.
    
    Args:
        value (Any): Value to format.
    
    Returns:
        Any: JSON-serializable formatted value.
    """
    if value is None:
        return None

    if isinstance(value, (bytes, bytearray)):
        return base64.b64encode(value).decode('utf-8')

    return _format_special_object(value)


def format_query_results(
        rows: List[Dict[str, Any]],
        columns: List[str]
) -> List[Dict[str, Any]]:
    """
    Format query results for API response.
    
    Args:
        rows (List[Dict[str, Any]]): List of row dictionaries.
        columns (List[str]): List of column names.
    
    Returns:
        List[Dict[str, Any]]: Formatted results with proper JSON serialization.
    """
    formatted_rows = []

    for row in rows:
        formatted_row = {col: _format_single_value(row.get(col)) for col in columns}
        formatted_rows.append(formatted_row)

    return formatted_rows


def detect_elasticsearch_delete_preview(sql_query: str) -> tuple[bool, list[str]]:
    """
    Detect if Elasticsearch query is a DELETE operation and return warnings.
    
    Args:
        sql_query (str): Elasticsearch JSON query string.
    
    Returns:
        tuple[bool, list[str]]: Tuple of (is_delete_query, warnings_list).
    """
    is_delete_query = False
    warnings = []
    try:
        query_dict = json.loads(sql_query)
        if "delete_by_query" in query_dict or "delete" in json.dumps(query_dict).lower():
            is_delete_query = True
            warnings.append(WARNING_DELETE_PREVIEW_ONLY)
            warnings.append(WARNING_ELASTICSEARCH_DELETE_PREVIEW_BLOCKED)
    except (ValueError, KeyError, TypeError):
        pass
    return is_delete_query, warnings


__all__ = [
    'detect_query_type',
    'format_query_results',
    'detect_elasticsearch_delete_preview',
]
