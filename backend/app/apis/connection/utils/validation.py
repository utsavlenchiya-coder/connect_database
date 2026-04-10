"""
SQL Validation Utilities

Provides SQL query validation, safety checks, and query type detection.
Includes pattern matching for dangerous SQL operations and injection attempts.
"""

import re
from typing import Dict, Any

from app.core.constants import (
    WARNING_DELETE_WITHOUT_WHERE,
    WARNING_UPDATE_WITHOUT_WHERE,
    WARNING_DROP_TABLE_DETECTED,
    WARNING_DROP_DATABASE_DETECTED,
    WARNING_TRUNCATE_DETECTED,
    WARNING_SQL_INJECTION_PATTERN,
    WARNING_SQL_COMMENT_DETECTED,
    WARNING_SQL_INJECTION_ATTEMPT,
    RECOMMENDATION_USE_TRANSACTION_DELETE,
    RECOMMENDATION_USE_TRANSACTION_UPDATE,
    RECOMMENDATION_SELECT_SPECIFIC_COLUMNS,
    RECOMMENDATION_ADD_LIMIT_CLAUSE_VALIDATION,
    RECOMMENDATION_QUERY_END_SEMICOLON,
)


def _check_dangerous_patterns(sql_query: str, result: Dict[str, Any]) -> None:
    """
    Check for dangerous SQL patterns and update result.
    
    Args:
        sql_query (str): SQL query to check.
        result (Dict[str, Any]): Result dictionary to update with warnings.
    
    Returns:
        None: Updates result dictionary in place.
    """
    dangerous_patterns = [
        (r"DROP\s+TABLE", WARNING_DROP_TABLE_DETECTED),
        (r"DROP\s+DATABASE", WARNING_DROP_DATABASE_DETECTED),
        (r"TRUNCATE", WARNING_TRUNCATE_DETECTED),
        (r"DELETE\s+FROM.*WHERE.*=.*OR.*=", WARNING_SQL_INJECTION_PATTERN),
        (r"--", WARNING_SQL_COMMENT_DETECTED),
        (r";\s*DROP", WARNING_SQL_INJECTION_ATTEMPT),
    ]
    
    for pattern, warning in dangerous_patterns:
        if re.search(pattern, sql_query, re.IGNORECASE):
            result["warnings"].append(warning)
            result["safety_level"] = "dangerous"


def _validate_delete_query(sql_query: str, result: Dict[str, Any]) -> None:
    """
    Validate DELETE query and add warnings/suggestions.
    
    Args:
        sql_query (str): SQL DELETE query to validate.
        result (Dict[str, Any]): Result dictionary to update with warnings.
    
    Returns:
        None: Updates result dictionary in place.
    """
    if "WHERE" not in sql_query.upper():
        result["warnings"].append(WARNING_DELETE_WITHOUT_WHERE)
        result["safety_level"] = "dangerous"
    result["suggestions"].append(RECOMMENDATION_USE_TRANSACTION_DELETE)


def _validate_update_query(sql_query: str, result: Dict[str, Any]) -> None:
    """
    Validate UPDATE query and add warnings/suggestions.
    
    Args:
        sql_query (str): SQL UPDATE query to validate.
        result (Dict[str, Any]): Result dictionary to update with warnings.
    
    Returns:
        None: Updates result dictionary in place.
    """
    if "WHERE" not in sql_query.upper():
        result["warnings"].append(WARNING_UPDATE_WITHOUT_WHERE)
        result["safety_level"] = "dangerous"
    result["suggestions"].append(RECOMMENDATION_USE_TRANSACTION_UPDATE)


def _validate_select_query(sql_query: str, database_type: str, result: Dict[str, Any]) -> None:
    """
    Validate SELECT query and add suggestions.
    
    Args:
        sql_query (str): SQL SELECT query to validate.
        database_type (str): Type of database.
        result (Dict[str, Any]): Result dictionary to update with suggestions.
    
    Returns:
        None: Updates result dictionary in place.
    """
    if "SELECT *" in sql_query.upper():
        result["suggestions"].append(RECOMMENDATION_SELECT_SPECIFIC_COLUMNS)
    
    if "LIMIT" not in sql_query.upper() and database_type != "neo4j":
        result["suggestions"].append(RECOMMENDATION_ADD_LIMIT_CLAUSE_VALIDATION)


def validate_sql_query(sql_query: str, database_type: str) -> Dict[str, Any]:
    """
    Validate a SQL query without executing it.
    
    Args:
        sql_query (str): SQL query to validate.
        database_type (str): Type of database.
        
    Returns:
        Dict[str, Any]: Validation result with warnings and suggestions.
    """
    sql_query_clean = sql_query.strip()
    query_type = detect_query_type(sql_query_clean)
    
    result = {
        "is_valid": True,
        "query_type": query_type,
        "warnings": [],
        "suggestions": [],
        "safety_level": "safe"
    }
    
    _check_dangerous_patterns(sql_query_clean, result)
    
    validators = {
        "DELETE": _validate_delete_query,
        "UPDATE": _validate_update_query,
        "SELECT": lambda q, r: _validate_select_query(q, database_type, r),
    }
    
    validator = validators.get(query_type)
    if validator:
        validator(sql_query_clean, result)
    
    if not sql_query_clean.endswith(';'):
        result["suggestions"].append(RECOMMENDATION_QUERY_END_SEMICOLON)
    
    return result


def detect_query_type(sql_query: str) -> str:
    """
    Detect the type of SQL query.
    
    Args:
        sql_query (str): SQL query string.
        
    Returns:
        str: Query type (SELECT, INSERT, UPDATE, DELETE, etc.).
    """
    sql_query_upper = sql_query.strip().upper()
    
    if sql_query_upper.startswith("SELECT"):
        return "SELECT"
    elif sql_query_upper.startswith("INSERT"):
        return "INSERT"
    elif sql_query_upper.startswith("UPDATE"):
        return "UPDATE"
    elif sql_query_upper.startswith("DELETE"):
        return "DELETE"
    elif sql_query_upper.startswith("CREATE"):
        return "CREATE"
    elif sql_query_upper.startswith("DROP"):
        return "DROP"
    elif sql_query_upper.startswith("ALTER"):
        return "ALTER"
    elif sql_query_upper.startswith("TRUNCATE"):
        return "TRUNCATE"
    elif sql_query_upper.startswith("MATCH") or sql_query_upper.startswith("MERGE"):
        return "CYPHER"  # Neo4j
    else:
        return "UNKNOWN"


def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize a table name to prevent SQL injection.
    
    Args:
        table_name (str): Table name to sanitize.
        
    Returns:
        str: Sanitized table name.
        
    Example:
        >>> sanitize_table_name("users; DROP TABLE users;")
        'users_DROP_TABLE_users'
    """
    # Remove dangerous characters
    sanitized = re.sub(r'[^\w]', '_', table_name)
    
    # Ensure it doesn't start with a number
    if sanitized and sanitized[0].isdigit():
        sanitized = '_' + sanitized
    
    return sanitized


def extract_tables_from_sql(sql: str) -> list:
    """
    Extract table names from SQL query.
    
    Args:
        sql (str): SQL query string.
    
    Returns:
        list: List of table names found in the query.
    """
    # Simple pattern matching for FROM and JOIN clauses
    pattern = r'(?:FROM|JOIN)\s+(\w+)'
    matches = re.findall(pattern, sql.upper())
    return list(set(matches))  # Remove duplicates


def estimate_query_cost(sql_query: str) -> Dict[str, Any]:
    """
    Estimate the cost/complexity of a SQL query.
    
    Args:
        sql_query (str): SQL query to analyze.
    
    Returns:
        Dict[str, Any]: Estimated cost information.
    """
    sql_upper = sql_query.upper()
    
    cost = {
        "complexity": "low",
        "estimated_time": "fast",
        "warnings": []
    }
    
    # Check for expensive operations
    if "JOIN" in sql_upper:
        join_count = sql_upper.count("JOIN")
        if join_count > 3:
            cost["complexity"] = "high"
            from app.core.constants import WARNING_QUERY_JOINS_SLOW
            cost["warnings"].append(WARNING_QUERY_JOINS_SLOW.format(join_count=join_count))
    
    if "CROSS JOIN" in sql_upper:
        from app.core.constants import WARNING_CROSS_JOIN_DETECTED
        cost["complexity"] = "very_high"
        cost["warnings"].append(WARNING_CROSS_JOIN_DETECTED)
    
    if any(op in sql_upper for op in ["GROUP BY", "ORDER BY", "DISTINCT"]):
        cost["complexity"] = "medium"
    
    if "LIKE '%%" in sql_query or "LIKE '%" in sql_query:
        from app.core.constants import WARNING_LIKE_LEADING_WILDCARD
        cost["warnings"].append(WARNING_LIKE_LEADING_WILDCARD)
    
    return cost

