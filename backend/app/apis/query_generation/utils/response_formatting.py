"""
Formatting Utilities

Text manipulation helpers - pure functions for formatting and truncation.
"""

from typing import Optional, Dict, Any


def truncate_text(text: Optional[str], max_length: int) -> Optional[str]:
    """
    Truncate text to maximum length.
    
    Args:
        text (Optional[str]): Text to truncate
        max_length (int): Maximum length
        
    Returns:
        Optional[str]: Truncated text or None
        
    Example:
        >>> truncate_text("Hello, World!", 5)
        'Hello'
    """
    if not text:
        return None
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length]


def format_nlp_response(
    sql_query: Optional[str] = None,
    explanation: Optional[str] = None,
    confidence: Optional[float] = None,
    tables_used: Optional[list] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """Format NLP response for API output.
    
    Formats NLP processing results into a standardized response dictionary
    for API output.
    
    Args:
        sql_query (Optional[str]): Optional generated SQL query string.
        explanation (Optional[str]): Optional query explanation text.
        confidence (Optional[float]): Optional confidence score (0.0-1.0).
        tables_used (Optional[List[str]]): Optional list of table names used in query.
        success (bool): Whether the operation succeeded (default: True).
        error_message (Optional[str]): Optional error message if operation failed.
        **kwargs: Additional metadata to include in response.
        
    Returns:
        Dict[str, Any]: Dictionary containing:
            - success: Boolean indicating operation success
            - sql_query: Generated SQL query (if provided)
            - explanation: Query explanation (if provided)
            - confidence: Confidence score (if provided)
            - tables_used: List of tables used (if provided)
            - error: Error message (if failed and provided)
            - Additional keys from **kwargs
    """
    response = {
        "success": success,
        "sql_query": sql_query,
        "explanation": explanation,
        "confidence": confidence,
        "tables_used": tables_used or []
    }
    
    if not success and error_message:
        response["error"] = error_message
    
    # Add any additional metadata
    response.update(kwargs)
    
    return response

