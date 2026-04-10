"""
Helper Utilities

This module provides common helper functions and utilities used throughout
the application, including HTTP exception helpers, validation utilities,
and common response builders.

Usage:
    from app.helper import raise_http_exception, success_response
"""

from fastapi import HTTPException
from typing import Any, Optional, Dict
from datetime import datetime, timezone
import re

from app.core.constants import (
    REGEX_EMAIL,
    ERROR_PASSWORD_TOO_SHORT,
    ERROR_PASSWORD_MISSING_UPPERCASE,
    ERROR_PASSWORD_MISSING_LOWERCASE,
    ERROR_PASSWORD_MISSING_DIGIT,
    ERROR_PASSWORD_MISSING_SPECIAL
)


def raise_http_exception(
    status_code: int,
    detail: str,
    headers: Optional[Dict[str, str]] = None
) -> None:
    """Raise an HTTP exception with the given status code and detail.
    
    Args:
        status_code (int): HTTP status code to return.
        detail (str): Error message detail to include in the response.
        headers (Optional[Dict[str, str]]): Optional HTTP headers to include
            in the response. Defaults to None.
    
    Returns:
        None: This function raises an exception and never returns normally
        
    Raises:
        HTTPException: FastAPI HTTP exception with the specified status code
            and detail message.
        
    Example:
        >>> raise_http_exception(HTTP_NOT_FOUND, ERROR_USER_NOT_FOUND)
    """
    raise HTTPException(
        status_code=status_code,
        detail=detail,
        headers=headers
    )


def success_response(
    message: str,
    data: Optional[Any] = None
) -> Dict[str, Any]:
    """Create a standardized success response dictionary.
    
    Args:
        message (str): Success message to include in the response.
        data (Optional[Any]): Optional response data to include. If None,
            the 'data' key will be omitted from the response. Defaults to None.
        
    Returns:
        Dict[str, Any]: Dictionary containing:
            - success (bool): Always True for success responses.
            - message (str): The success message.
            - timestamp (str): ISO format timestamp of when the response
                was created.
            - data (Any, optional): The response data if provided.
        
    Example:
        >>> response = success_response("User created", data=user_dict)
        >>> print(response["success"])
        True
    """
    response = {
        "success": True,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if data is not None:
        response["data"] = data
    return response


def error_response(
    message: str,
    error_code: Optional[str] = None,
    details: Optional[Any] = None
) -> Dict[str, Any]:
    """Create a standardized error response dictionary.
    
    Args:
        message (str): Error message to include in the response.
        error_code (Optional[str]): Optional error code identifier. If None,
            the 'error_code' key will be omitted. Defaults to None.
        details (Optional[Any]): Optional additional error details. If None,
            the 'details' key will be omitted. Defaults to None.
        
    Returns:
        Dict[str, Any]: Dictionary containing:
            - success (bool): Always False for error responses.
            - message (str): The error message.
            - timestamp (str): ISO format timestamp of when the response
                was created.
            - error_code (str, optional): The error code if provided.
            - details (Any, optional): Additional error details if provided.
        
    Example:
        >>> response = error_response(ERROR_INVALID_CREDENTIALS, "AUTH_001")
        >>> print(response["success"])
        False
    """
    response = {
        "success": False,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if error_code:
        response["error_code"] = error_code
    if details:
        response["details"] = details
    return response


def validate_email(email: str) -> bool:
    """Validate email format using regex pattern.
    
    Args:
        email (str): Email address string to validate.
        
    Returns:
        bool: True if the email format is valid according to the regex
            pattern, False otherwise.
        
    Example:
        >>> if not validate_email(user_email):
        ...     raise ValueError(ERROR_INVALID_EMAIL_FORMAT)
    """
    return re.match(REGEX_EMAIL, email) is not None


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password strength against security requirements.
    
    Checks if the password meets the following requirements:
    - At least 8 characters long
    - Contains at least one uppercase letter
    - Contains at least one lowercase letter
    - Contains at least one digit
    - Contains at least one special character
    
    Args:
        password (str): Password string to validate.
        
    Returns:
        tuple[bool, str]: A tuple containing:
            - bool: True if password meets all requirements, False otherwise.
            - str: Error message describing which requirement failed, or
                "Password is valid" if all requirements are met.
        
    Example:
        >>> valid, msg = validate_password_strength(password)
        >>> if not valid:
        ...     raise ValueError(msg)
    """
    if len(password) < 8:
        return False, ERROR_PASSWORD_TOO_SHORT
    
    if not re.search(r'[A-Z]', password):
        return False, ERROR_PASSWORD_MISSING_UPPERCASE
    
    if not re.search(r'[a-z]', password):
        return False, ERROR_PASSWORD_MISSING_LOWERCASE
    
    if not re.search(r'\d', password):
        return False, ERROR_PASSWORD_MISSING_DIGIT
    
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, ERROR_PASSWORD_MISSING_SPECIAL
    
    return True, "Password is valid"


def sanitize_string(text: str, max_length: int = 255) -> str:
    """Sanitize and trim a string to a maximum length.
    
    Removes leading and trailing whitespace and truncates the string if it
    exceeds the maximum length.
    
    Args:
        text (str): String to sanitize.
        max_length (int): Maximum allowed length for the string. If the
            string exceeds this length, it will be truncated. Defaults to 255.
        
    Returns:
        str: Sanitized string with whitespace removed and length limited
            to max_length.
        
    Example:
        >>> clean_name = sanitize_string(user_input)
        >>> len(clean_name) <= 255
        True
    """
    # Remove leading/trailing whitespace
    text = text.strip()
    
    # Limit length
    if len(text) > max_length:
        text = text[:max_length]
    
    return text


def paginate_query(
    query: Any,
    page: int = 1,
    limit: int = 10
) -> Dict[str, Any]:
    """Paginate a SQLAlchemy query and return results with metadata.
    
    Args:
        query (Any): SQLAlchemy query object to paginate.
        page (int): Page number (1-based indexing). Defaults to 1.
        limit (int): Maximum number of items per page. Defaults to 10.
        
    Returns:
        Dict[str, Any]: Dictionary containing:
            - items (list): List of items for the current page.
            - total (int): Total number of items across all pages.
            - page (int): Current page number.
            - limit (int): Items per page.
            - total_pages (int): Total number of pages.
            - has_next (bool): True if there is a next page.
            - has_previous (bool): True if there is a previous page.
        
    Example:
        >>> result = paginate_query(db.query(User), page=1, limit=20)
        >>> print(result["total_pages"])
    """
    # Calculate offset
    offset = (page - 1) * limit
    
    # Get total count
    total = query.count()
    
    # Get paginated items
    items = query.offset(offset).limit(limit).all()
    
    # Calculate total pages
    total_pages = (total + limit - 1) // limit
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_previous": page > 1,
    }

