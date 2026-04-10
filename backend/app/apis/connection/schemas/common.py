"""
Common Enums and Response Models

This module contains shared enums and generic response models used across
the connection API.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Dict, Any

from app.core.constants import (
    EXAMPLE_TIMESTAMP_ISO,
    ERROR_INVALID_INPUT_PARAMETERS,
    ERROR_OPERATION_FAILED,
)
from pydantic import BaseModel, Field


class DatabaseType(str, Enum):
    """Supported database types."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    NEO4J = "neo4j"
    ELASTICSEARCH = "elasticsearch"


class ConnectionStatus(str, Enum):
    """Connection status values."""
    SUCCESS = "success"
    FAILED = "failed"
    CONNECTING = "connecting"
    IDLE = "idle"


class ApiResponse(BaseModel):
    """Generic API response model.
    
    Provides a consistent structure for API responses across all endpoints.
    Supports both successful and error responses with optional data payloads
    and error information.
    
    Attributes:
        success (bool): Whether the request was successful.
        message (str): Human-readable message describing the operation result.
        data (Optional[Any]): Response data payload if the operation was successful.
            Can be any JSON-serializable type.
        error (Optional[str]): Human-readable error message if the operation failed.
        error_code (Optional[str]): Machine-readable error code identifier for
            programmatic error handling.
        timestamp (datetime): UTC timestamp of when the response was generated.
    """

    success: bool = Field(..., description="Whether the request was successful")
    message: str = Field(..., description="Human-readable message")
    data: Optional[Any] = Field(default=None, description="Response data if successful")
    error: Optional[str] = Field(default=None, description="Error message if unsuccessful")
    error_code: Optional[str] = Field(default=None, description="Machine-readable error code")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Operation",
                    "description": "A successful API operation response",
                    "value": {
                        "success": True,
                        "message": "Operation completed successfully",
                        "data": {"result": "example"},
                        "error": None,
                        "error_code": None,
                        "timestamp": EXAMPLE_TIMESTAMP_ISO
                    }
                },
                {
                    "summary": "Error Operation",
                    "description": "A failed API operation response",
                    "value": {
                        "success": False,
                        "message": ERROR_OPERATION_FAILED,
                        "data": None,
                        "error": ERROR_INVALID_INPUT_PARAMETERS,
                        "error_code": "VALIDATION_ERROR",
                        "timestamp": EXAMPLE_TIMESTAMP_ISO
                    }
                }
            ]
        }
    }


class HealthCheckResponse(BaseModel):
    """Health check response model.
    
    Provides health status information about the API service, including
    version, environment, uptime, and external dependency status.
    
    Attributes:
        status (str): Health status indicator, typically "healthy" or "unhealthy".
        version (str): API version string.
        environment (str): Environment name (e.g., "development", "production").
        timestamp (float): Unix timestamp of the health check.
        uptime (Optional[float]): Application uptime in seconds since startup.
        dependencies (Optional[Dict[str, str]]): Status of external dependencies
            (e.g., database, Redis) as a dictionary mapping dependency names to
            status strings.
    """

    status: str = Field(..., description="Health status")
    version: str = Field(..., description="API version")
    environment: str = Field(..., description="Environment")
    timestamp: float = Field(..., description="Unix timestamp")
    uptime: Optional[float] = Field(default=None, description="Application uptime in seconds")
    dependencies: Optional[Dict[str, str]] = Field(
        default=None,
        description="Status of external dependencies"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "environment": "development",
                "timestamp": 1704110400.0,
                "uptime": 3600.0,
                "dependencies": {
                    "database": "connected",
                    "redis": "connected"
                }
            }
        }
    }
