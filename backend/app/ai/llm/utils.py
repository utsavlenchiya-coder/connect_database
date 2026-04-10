"""
NLP Utilities

This module provides utility functions for NLP services,
including token counting, response formatting, and common operations.
"""

import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from app.core.constants import (
    CHARACTERS_PER_TOKEN,
    SQL_MAJOR_KEYWORDS,
    SQL_INDENT_DECREASE_KEYWORDS,
    SQL_INDENT_INCREASE_KEYWORDS,
    FORBIDDEN_SQL_OPERATIONS,
    DEFAULT_INDENT_SPACES,
    WARNING_SELECT_ALL,
    WARNING_NO_LIMIT,
    ERROR_NO_SCHEMA,
    SCHEMA_SEPARATOR,
    SCHEMA_HEADER,
    COLUMNS_HEADER,
    CONSTRAINTS_HEADER,
    NULLABLE_TEXT,
    NOT_NULLABLE_TEXT,
    TABLE_PREFIX,
    ERROR_FORBIDDEN_OPERATION,
    ERROR_QUERY_MUST_START_WITH_SELECT_OR_WITH,
    ERROR_UNBALANCED_PARENTHESES,
    ERROR_UNBALANCED_SINGLE_QUOTES,
    ERROR_UNBALANCED_DOUBLE_QUOTES,
)


def count_tokens(text: str) -> int:
    """
    Estimate token count for text.
    
    Args:
        text (str): Text to count tokens for
        
    Returns:
        int: Estimated token count
    """
    # Simple token estimation (characters per token on average)
    # This is a rough estimate and may not be accurate for all models
    return len(text) // CHARACTERS_PER_TOKEN


def format_sql_query(sql: str) -> str:
    """
    Format SQL query for better readability.
    
    Args:
        sql (str): Raw SQL query
        
    Returns:
        str: Formatted SQL query
    """
    # Basic SQL formatting
    sql = sql.strip()

    # Add newlines after major keywords
    for keyword in SQL_MAJOR_KEYWORDS:
        pattern = rf'\b{re.escape(keyword)}\b'
        sql = re.sub(pattern, f'\n{keyword}', sql, flags=re.IGNORECASE)

    # Clean up multiple newlines
    sql = re.sub(r'\n\s*\n', '\n', sql)

    # Add proper indentation
    lines = sql.split('\n')
    formatted_lines = []
    indent_level = 0

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Decrease indent for certain keywords
        if any(keyword in line.upper() for keyword in SQL_INDENT_DECREASE_KEYWORDS):
            indent_level = max(0, indent_level - 1)

        # Add indentation
        formatted_lines.append(' ' * (DEFAULT_INDENT_SPACES * indent_level) + line)

        # Increase indent for certain keywords
        if any(keyword in line.upper() for keyword in SQL_INDENT_INCREASE_KEYWORDS):
            indent_level += 1

    return '\n'.join(formatted_lines)


def extract_sql_from_text(text: str) -> Optional[str]:
    """
    Extract SQL query from text that may contain explanations.
    
    Args:
        text (str): Text that may contain SQL query
        
    Returns:
        Optional[str]: Extracted SQL query or None if not found
    """
    # Look for SQL code blocks (non-greedy match)
    sql_pattern = r'```(?:sql)?\s*(.+?)\s*```'
    match = re.search(sql_pattern, text, re.DOTALL | re.IGNORECASE)

    if match:
        return match.group(1).strip()

    # Look for SELECT statements until double newline or end of string
    select_pattern = r'(SELECT(?:(?!\n\n).)+)'
    match = re.search(select_pattern, text, re.DOTALL | re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return None


def validate_sql_syntax(sql: str) -> Dict[str, Any]:
    """
    Basic SQL syntax validation.
    
    Args:
        sql (str): SQL query to validate
        
    Returns:
        Dict[str, Any]: Validation result with 'valid', 'issues', and 'suggestions' keys
    """
    result = {
        "valid": True,
        "issues": [],
        "suggestions": []
    }

    sql_upper = sql.upper().strip()

    # Check for forbidden operations
    for op in FORBIDDEN_SQL_OPERATIONS:
        if op in sql_upper:
            result["valid"] = False
            result["issues"].append(ERROR_FORBIDDEN_OPERATION.format(operation=op))

    # Check for basic SELECT structure
    if not sql_upper.startswith('SELECT') and not sql_upper.startswith('WITH'):
        result["valid"] = False
        result["issues"].append(ERROR_QUERY_MUST_START_WITH_SELECT_OR_WITH)

    # Check for balanced parentheses
    if sql.count('(') != sql.count(')'):
        result["valid"] = False
        result["issues"].append(ERROR_UNBALANCED_PARENTHESES)

    # Check for balanced quotes
    single_quotes = sql.count("'")
    double_quotes = sql.count('"')

    if single_quotes % 2 != 0:
        result["valid"] = False
        result["issues"].append(ERROR_UNBALANCED_SINGLE_QUOTES)

    if double_quotes % 2 != 0:
        result["valid"] = False
        result["issues"].append(ERROR_UNBALANCED_DOUBLE_QUOTES)

    # Add suggestions for common issues
    if 'SELECT *' in sql_upper:
        result["suggestions"].append(WARNING_SELECT_ALL)

    if 'LIMIT' not in sql_upper and 'SELECT' in sql_upper:
        result["suggestions"].append(WARNING_NO_LIMIT)

    return result


def _format_table_columns(table_info: Dict[str, Any]) -> str:
    """
    Format columns section of table schema.
    
    Args:
        table_info (Dict[str, Any]): Table information dictionary with columns
        
    Returns:
        str: Formatted columns section string
    """
    if 'columns' not in table_info:
        return ""

    result = f"{COLUMNS_HEADER}\n"
    for column_name, column_info in table_info['columns'].items():
        data_type = column_info.get('data_type', 'unknown')
        nullable = NULLABLE_TEXT if column_info.get('is_nullable', True) else NOT_NULLABLE_TEXT
        result += f"  • {column_name}: {data_type} ({nullable})\n"
    return result


def _format_table_constraints(table_info: Dict[str, Any]) -> str:
    """
    Format constraints section of table schema.
    
    Args:
        table_info (Dict[str, Any]): Table information dictionary with constraints
        
    Returns:
        str: Formatted constraints section string
    """
    if 'constraints' not in table_info:
        return ""

    result = f"{CONSTRAINTS_HEADER}\n"
    for constraint in table_info['constraints']:
        result += f"  • {constraint}\n"
    return result


def _format_single_table(table_name: str, table_info: Dict[str, Any]) -> str:
    """
    Format a single table's schema information.
    
    Args:
        table_name (str): Name of the table
        table_info (Dict[str, Any]): Table information dictionary
        
    Returns:
        str: Formatted table schema string
    """
    result = f"{TABLE_PREFIX}{table_name}\n"
    result += "-" * (len(table_name) + len(TABLE_PREFIX)) + "\n"
    result += _format_table_columns(table_info)
    result += _format_table_constraints(table_info)
    result += "\n"
    return result


def format_schema_for_display(schema: Dict[str, Any]) -> str:
    """
    Format database schema for display purposes.
    
    Args:
        schema (Dict[str, Any]): Database schema dictionary
        
    Returns:
        str: Formatted schema string
    """
    if not schema or 'tables' not in schema:
        return ERROR_NO_SCHEMA

    formatted = f"{SCHEMA_HEADER}\n"
    formatted += f"{SCHEMA_SEPARATOR}\n\n"

    for table_name, table_info in schema['tables'].items():
        formatted += _format_single_table(table_name, table_info)

    return formatted


def create_query_summary(sql: str, result_count: int, execution_time: float) -> Dict[str, Any]:
    """
    Create a summary of query execution.
    
    Args:
        sql (str): SQL query that was executed
        result_count (int): Number of rows returned
        execution_time (float): Time taken to execute query
        
    Returns:
        Dict[str, Any]: Query summary
    """
    return {
        "query": sql,
        "result_count": result_count,
        "execution_time_ms": round(execution_time * 1000, 2),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "formatted_query": format_sql_query(sql)
    }


def sanitize_sql_input(sql: str) -> str:
    """
    Sanitize SQL input to prevent basic injection attempts.
    
    Args:
        sql (str): SQL query to sanitize
        
    Returns:
        str: Sanitized SQL query
    """
    # Remove comments
    sql = re.sub(r'--.*$', '', sql, flags=re.MULTILINE)
    sql = re.sub(r'/\*.*?\*/', '', sql, flags=re.DOTALL)

    # Remove extra whitespace
    sql = re.sub(r'\s+', ' ', sql)

    return sql.strip()


def extract_table_names(sql: str) -> List[str]:
    """
    Extract table names from SQL query.
    
    Args:
        sql (str): SQL query
        
    Returns:
        List[str]: List of table names found in query
    """
    # Simple regex to find table names after FROM and JOIN
    # Table names start with letter or underscore, followed by word characters
    pattern = r'(?:FROM|JOIN)\s+([a-z_]\w*)'
    matches = re.findall(pattern, sql, re.IGNORECASE)

    return list(set(matches))  # Remove duplicates


def extract_column_names(sql: str) -> List[str]:
    """
    Extract column names from SQL query.
    
    Args:
        sql (str): SQL query
        
    Returns:
        List[str]: List of column names found in query
    """
    # Simple regex to find column names in SELECT clause
    select_pattern = r'SELECT\s+(.*?)\s+FROM'
    match = re.search(select_pattern, sql, re.IGNORECASE | re.DOTALL)

    if not match:
        return []

    select_clause = match.group(1)

    # Remove functions and extract column names
    # Column names start with letter or underscore, followed by word characters
    column_pattern = r'([a-z_]\w*)'
    matches = re.findall(column_pattern, select_clause)

    return list(set(matches))  # Remove duplicates


def create_error_response(error: Exception, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Create standardized error response.
    
    Args:
        error (Exception): Exception that occurred
        context (Optional[Dict[str, Any]]): Additional context information
        
    Returns:
        Dict[str, Any]: Standardized error response
    """
    response = {
        "success": False,
        "error": str(error),
        "error_type": type(error).__name__,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    if context:
        response["context"] = context

    return response


def create_success_response(data: Any, message: str = "Success") -> Dict[str, Any]:
    """
    Create standardized success response.
    
    Args:
        data (Any): Response data
        message (str): Success message
        
    Returns:
        Dict[str, Any]: Standardized success response
    """
    return {
        "success": True,
        "message": message,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
