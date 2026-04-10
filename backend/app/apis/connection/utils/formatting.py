"""
Query Result Formatting Utilities

Handles formatting of database query results for API responses.
Converts special types (datetime, binary) to JSON-serializable formats.
"""

import base64
from typing import Dict, Any, List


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
        formatted_row = {}
        for col in columns:
            value = row.get(col)
            
            # Handle special types
            if value is None:
                formatted_row[col] = None
            elif isinstance(value, (bytes, bytearray)):
                # Convert binary data to base64 string
                formatted_row[col] = base64.b64encode(value).decode('utf-8')
            elif hasattr(value, 'isoformat'):
                # Convert datetime objects to ISO format strings
                formatted_row[col] = value.isoformat()
            else:
                formatted_row[col] = value
        
        formatted_rows.append(formatted_row)
    
    return formatted_rows

