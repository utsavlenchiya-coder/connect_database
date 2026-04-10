"""
Core Pydantic Schemas

This module defines core Pydantic schemas used throughout the application
for standardized API responses and common data structures.

Usage:
    from app.core.schemas import MessageResponse, PaginatedResponse
"""

import base64
from pydantic import BaseModel, Field, field_serializer
from typing import Any, Optional, List, Generic, TypeVar, Union
from datetime import datetime, timezone

from app.core.constants import (
    EXAMPLE_TIMESTAMP_ISO_MS,
    ERROR_HOST_CANNOT_BE_EMPTY,
    ERROR_CONNECTION_REFUSED_INVALID_CREDENTIALS
)


class MessageResponse(BaseModel):
    """
    Standard message response schema.
    
    Used for simple success/error messages without additional data.
    
    Example:
        {"success": true, "message": "Operation completed successfully"}
    """
    
    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Human-readable message")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "message": "Operation completed successfully"
            }
        }
    }


class DetailedResponse(BaseModel):
    """
    Detailed response schema with optional data and error information.
    
    Used for responses that need to include additional data or error details.
    
    Example:
        {
            "success": true,
            "message": "User created",
            "data": {"id": 1, "email": "user@example.com"},
            "timestamp": "2024-01-01T12:00:00Z"
        }
    """
    
    success: bool = Field(..., description="Whether the operation was successful")
    message: str = Field(..., description="Human-readable message")
    data: Optional[Any] = Field(default=None, description="Response data")
    error_code: Optional[str] = Field(default=None, description="Error code if unsuccessful")
    details: Optional[Any] = Field(default=None, description="Additional details")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Response timestamp")
    
    @field_serializer('data', 'details')
    def serialize_data(self, value: Any) -> Any:
        """
        Recursively serialize data field to handle Neo4j types and other special objects.
        
        Args:
            value (Any): The value to serialize
            
        Returns:
            Any: Serialized value
        """
        if value is None:
            return None
        return self._serialize_value_recursive(value)
    
    @staticmethod
    def _serialize_value_recursive(value: Any) -> Any:
        """
        Recursively serialize a value, handling Neo4j types, lists, and dictionaries.
        
        Args:
            value (Any): Value to serialize recursively
            
        Returns:
            Any: Serialized value
        """
        if value is None:
            return None
        
        # Handle Neo4j temporal types
        if DetailedResponse._is_neo4j_temporal(value):
            return DetailedResponse._serialize_neo4j_temporal(value)
        
        # Handle lists and tuples
        if isinstance(value, (list, tuple)):
            return [DetailedResponse._serialize_value_recursive(item) for item in value]
        
        # Handle dictionaries
        if isinstance(value, dict):
            return {k: DetailedResponse._serialize_value_recursive(v) for k, v in value.items()}
        
        # Handle bytes
        if isinstance(value, (bytes, bytearray)):
            return base64.b64encode(value).decode('utf-8')
        
        # Handle datetime-like objects (Python datetime, etc.)
        if hasattr(value, 'isoformat') and callable(getattr(value, 'isoformat', None)):
            try:
                return value.isoformat()
            except Exception:
                pass
        
        # Handle other special types by string conversion
        if hasattr(value, '__class__'):
            class_name = str(value.__class__)
            module_name = getattr(value.__class__, '__module__', '')
            if 'neo4j' in module_name.lower() or 'neo4j' in class_name.lower():
                return str(value)
        
        return value
    
    @staticmethod
    def _is_neo4j_temporal(value: Any) -> bool:
        """
        Check if value is a Neo4j temporal type.
        
        Args:
            value (Any): Value to check
            
        Returns:
            bool: True if value is a Neo4j temporal type, False otherwise
        """
        if not hasattr(value, '__class__'):
            return False
        
        # Try direct import check
        try:
            from neo4j.time import DateTime, Date, Time, Duration, LocalDateTime, LocalTime
            if isinstance(value, (DateTime, Date, Time, Duration, LocalDateTime, LocalTime)):
                return True
        except (ImportError, AttributeError):
            pass
        
        # Fallback: check by module name
        module_name = getattr(value.__class__, '__module__', '')
        class_name = str(value.__class__)
        if 'neo4j.time' in module_name or ('DateTime' in class_name and 'neo4j' in module_name.lower()):
            return True
        
        return False
    
    @staticmethod
    def _serialize_neo4j_temporal(value: Any) -> str:
        """
        Serialize Neo4j temporal types to ISO string.
        
        Args:
            value (Any): Neo4j temporal value to serialize
            
        Returns:
            str: ISO format string representation of the temporal value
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
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Response",
                    "description": "A successful database connection response",
                    "value": {
                        "success": True,
                        "message": "Successfully connected to PostgreSQL database at localhost",
                        "data": {
                            "status": "success",
                            "connection_info": {
                                "host": "localhost",
                                "port": 5432,
                                "database": "mydatabase",
                                "username": "myuser",
                                "ssl_enabled": False,
                                "timeout": 5
                            },
                        "response_time_ms": 15.2,
                        "timestamp": EXAMPLE_TIMESTAMP_ISO_MS
                        },
                    "error_code": None,
                    "details": None,
                    "timestamp": EXAMPLE_TIMESTAMP_ISO_MS
                    }
                },
                {
                    "summary": "Error Response",
                    "description": "A failed database connection response",
                    "value": {
                        "success": False,
                        "message": "Failed to connect to database",
                        "data": None,
                        "error_code": "CONNECTION_FAILED",
                        "details": {
                            "error": ERROR_CONNECTION_REFUSED_INVALID_CREDENTIALS,
                            "host": "localhost",
                            "port": 5432
                        },
                        "timestamp": EXAMPLE_TIMESTAMP_ISO_MS
                    }
                }
            ]
        }
    }


T = TypeVar('T')


class APIResponse(BaseModel, Generic[T]):
    """
    Standard API response format for all endpoints.
    
    This is the recommended response format that should be used consistently
    across all API endpoints for better consistency and maintainability.
    
    Example:
        {
            "success": True,
            "data": {...},
            "message": "Operation completed successfully",
            "error_code": None,
            "timestamp": "2024-01-01T12:00:00Z",
            "request_id": "550e8400-e29b-41d4-a716-446655440000"
        }
    """
    
    success: bool = Field(..., description="Whether the operation was successful")
    data: Optional[T] = Field(default=None, description="Response data payload")
    message: Optional[str] = Field(default=None, description="Human-readable message")
    error_code: Optional[str] = Field(default=None, description="Error code if unsuccessful")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Response timestamp in UTC")
    request_id: Optional[str] = Field(default=None, description="Unique request identifier for tracking")
    
    @field_serializer('data')
    def serialize_data(self, value: Any) -> Any:
        """
        Recursively serialize data field to handle Neo4j types and other special objects.
        
        Args:
            value (Any): The value to serialize
            
        Returns:
            Any: Serialized value
        """
        if value is None:
            return None
        return DetailedResponse._serialize_value_recursive(value)
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Response",
                    "description": "A successful API response with data",
                    "value": {
                        "success": True,
                        "data": {"id": 1, "name": "Example"},
                        "message": "Operation completed successfully",
                        "error_code": None,
                        "timestamp": EXAMPLE_TIMESTAMP_ISO_MS,
                        "request_id": "550e8400-e29b-41d4-a716-446655440000"
                    }
                },
                {
                    "summary": "Error Response",
                    "description": "An error response",
                    "value": {
                        "success": False,
                        "data": None,
                        "message": "Operation failed",
                        "error_code": "OPERATION_FAILED",
                        "timestamp": EXAMPLE_TIMESTAMP_ISO_MS,
                        "request_id": "550e8400-e29b-41d4-a716-446655440000"
                    }
                }
            ]
        }
    }


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Paginated response schema.
    
    Used for endpoints that return paginated lists of items.
    
    Example:
        {
            "items": [...],
            "total": 100,
            "page": 1,
            "limit": 10,
            "total_pages": 10,
            "has_next": true,
            "has_previous": false
        }
    """
    
    items: List[T] = Field(..., description="List of items in current page")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number (1-based)")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there is a next page")
    has_previous: bool = Field(..., description="Whether there is a previous page")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "limit": 10,
                "total_pages": 10,
                "has_next": True,
                "has_previous": False
            }
        }
    }


class PaginationParams(BaseModel):
    """
    Pagination parameters schema.
    
    Used as a dependency in route handlers to parse pagination parameters.
    
    Example:
        def get_users(pagination: PaginationParams = Depends()):
            return paginate_users(pagination.page, pagination.limit)
    """
    
    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    limit: int = Field(default=10, ge=1, le=100, description="Items per page (max 100)")
    
    @property
    def offset(self) -> int:
        """
        Calculate offset from page number.
        
        Returns:
            int: Calculated offset value
        """
        return (self.page - 1) * self.limit
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "page": 1,
                "limit": 10
            }
        }
    }


class HealthCheckResponse(BaseModel):
    """
    Health check response schema.
    
    Used for health check endpoints to report service status.
    
    Example:
        {
            "status": "healthy",
            "version": "1.0.0",
            "timestamp": 1704110400.0,
            "database": "connected",
            "cache": "connected"
        }
    """
    
    status: str = Field(..., description="Overall health status")
    version: str = Field(..., description="Application version")
    timestamp: float = Field(..., description="Current timestamp")
    database: Optional[str] = Field(default=None, description="Database connection status")
    cache: Optional[str] = Field(default=None, description="Cache connection status")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": 1704110400.0,
                "database": "connected",
                "cache": "connected"
            }
        }
    }


class ValidationErrorDetail(BaseModel):
    """
    Validation error detail schema (FastAPI standard format).
    
    Used to provide detailed information about validation errors.
    
    Example:
        {
            "loc": ["body", "email"],
            "msg": "Invalid email format",
            "type": "value_error"
        }
    """
    
    loc: List[Union[str, int]] = Field(..., description="Location of the error in the request")
    msg: str = Field(..., description="Error message")
    type: str = Field(..., description="Error type")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Field Validation Error",
                    "description": "A validation error for a specific field",
                    "value": {
                        "loc": ["body", "email"],
                        "msg": "Invalid email format",
                        "type": "value_error"
                    }
                },
                {
                    "summary": "Array Index Error",
                    "description": "A validation error for an array element",
                    "value": {
                        "loc": ["body", "items", 0],
                        "msg": "Item must be a string",
                        "type": "type_error"
                    }
                }
            ]
        }
    }


class ValidationError(BaseModel):
    """
    Validation error schema (FastAPI standard format).
    
    Used for validation error responses.
    
    Example:
        {
            "detail": [
                {
                    "loc": ["body", "email"],
                    "msg": "Invalid email format",
                    "type": "value_error"
                }
            ]
        }
    """
    
    detail: List[ValidationErrorDetail] = Field(..., description="List of validation error details")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Single Validation Error",
                    "description": "A single validation error",
                    "value": {
                        "detail": [
                            {
                                "loc": ["body", "port"],
                                "msg": "Port must be between 1 and 65535",
                                "type": "value_error"
                            }
                        ]
                    }
                },
                {
                    "summary": "Multiple Validation Errors",
                    "description": "Multiple validation errors in the request",
                    "value": {
                        "detail": [
                            {
                                "loc": ["body", "host"],
                                "msg": ERROR_HOST_CANNOT_BE_EMPTY,
                                "type": "value_error"
                            },
                            {
                                "loc": ["body", "port"],
                                "msg": "Port must be between 1 and 65535",
                                "type": "value_error"
                            }
                        ]
                    }
                }
            ]
        }
    }


class ErrorDetail(BaseModel):
    """
    Generic error detail schema.
    
    Used to provide detailed information about processing errors (non-validation).
    
    Example:
        {
            "field": "email",
            "message": "Invalid email format",
            "value": "invalid-email"
        }
    """
    
    field: str = Field(..., description="Field that caused the error")
    message: str = Field(..., description="Error message")
    value: Optional[Any] = Field(default=None, description="Value that caused the error")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "field": "email",
                "message": "Invalid email format",
                "value": "invalid-email"
            }
        }
    }

