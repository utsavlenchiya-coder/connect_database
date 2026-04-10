"""
Response Helper Functions

This module provides helper functions for creating consistent API responses
across all endpoints using the standard APIResponse format.
"""

from fastapi import Request
from typing import Any, Optional, TypeVar

from app.core.schemas import APIResponse

T = TypeVar('T')


def get_request_id(request: Request) -> Optional[str]:
    """
    Get request ID from request state.
    
    Args:
        request: FastAPI Request object
        
    Returns:
        Optional[str]: Request ID if available, None otherwise
    """
    return getattr(request.state, 'request_id', None)


def success_response(
    data: Optional[T] = None,
    message: Optional[str] = None,
    request: Optional[Request] = None
) -> APIResponse[T]:
    """
    Create a standard success response.
    
    Args:
        data: Response data payload
        message: Optional success message
        request: FastAPI Request object (for request_id)
        
    Returns:
        APIResponse: Standardized success response
    """
    return APIResponse(
        success=True,
        data=data,
        message=message,
        error_code=None,
        request_id=get_request_id(request) if request else None
    )


def error_response(
    message: str,
    error_code: str,
    data: Optional[Any] = None,
    request: Optional[Request] = None
) -> APIResponse:
    """
    Create a standard error response.
    
    Args:
        message: Error message
        error_code: Error code identifier
        data: Optional error details
        request: FastAPI Request object (for request_id)
        
    Returns:
        APIResponse: Standardized error response
    """
    return APIResponse(
        success=False,
        data=data,
        message=message,
        error_code=error_code,
        request_id=get_request_id(request) if request else None
    )


