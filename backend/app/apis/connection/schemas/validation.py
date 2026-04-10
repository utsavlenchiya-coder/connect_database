"""
Validation Error Models

This module contains models for validation errors following FastAPI's
standard validation error format.
"""

from typing import List, Union

from app.core.constants import (
    ERROR_PORT_RANGE,
    ERROR_HOST_CANNOT_BE_EMPTY,
)
from pydantic import BaseModel, Field


class ValidationErrorDetail(BaseModel):
    """Model for individual validation error details.
    
    Represents a single validation error in FastAPI's standard validation
    error format. Used in ValidationError responses to provide detailed
    information about field-level validation failures.
    
    Attributes:
        loc (List[Union[str, int]]): Location of the error in the request,
            typically a path like ["body", "port"] or ["query", "limit"].
        msg (str): Human-readable error message describing the validation
            failure.
        type (str): Error type identifier, typically "value_error" or
            "type_error" following FastAPI conventions.
    """

    loc: List[Union[str, int]] = Field(..., description="Location of the error in the request")
    msg: str = Field(..., description="Error message")
    type: str = Field(..., description="Error type")

    model_config = {
        "json_schema_extra": {
            "example": {
                "loc": ["body", "port"],
                "msg": ERROR_PORT_RANGE,
                "type": "value_error"
            }
        }
    }


class ValidationError(BaseModel):
    """Model for validation errors (FastAPI standard format).
    
    Represents validation errors in FastAPI's standard format. Contains a
    list of ValidationErrorDetail objects, each describing a specific
    validation failure. Used for API error responses when request validation
    fails.
    
    Attributes:
        detail (List[ValidationErrorDetail]): List of validation error details,
            each describing a specific field or value validation failure.
            Can contain multiple errors for a single request.
    """

    detail: List[ValidationErrorDetail] = Field(..., description="List of validation error details")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Field Validation Error",
                    "description": "A validation error for a specific field",
                    "value": {
                        "detail": [
                            {
                                "loc": ["body", "port"],
                                "msg": ERROR_PORT_RANGE,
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
                                "msg": ERROR_PORT_RANGE,
                                "type": "value_error"
                            }
                        ]
                    }
                }
            ]
        }
    }
