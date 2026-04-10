"""
Unified Response Builder and Error Handler

Centralized utilities for building consistent API responses and handling errors
across the query generation module.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from app.core.schemas import DetailedResponse
from app.core.constants import (
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_LLM_API_KEY_NOT_CONFIGURED,
)
from app.apis.query_generation.utils.messages import get_user_friendly_error_message

logger = logging.getLogger(__name__)


class QueryGenerationError(Exception):
    """Base exception for query generation errors.
    
    Attributes:
        message: Error message string.
        error_code: Error code for API responses.
        details: Additional error details dictionary.
    """
    def __init__(
        self,
        message: str,
        error_code: str = "QUERY_GENERATION_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        """Initialize the query generation error.
        
        Args:
            message: Error message string.
            error_code: Error code for API responses (default: "QUERY_GENERATION_ERROR").
            details: Optional additional error details dictionary.
        """
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class SafetyViolationError(QueryGenerationError):
    """Exception for safety violations (dangerous queries)."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """Initialize the safety violation error.
        
        Args:
            message: Error message string.
            details: Optional additional error details dictionary.
        """
        super().__init__(message, "SAFETY_VIOLATION", details)


class SchemaFetchError(QueryGenerationError):
    """Exception for schema fetching failures."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """Initialize the schema fetch error.
        
        Args:
            message: Error message string.
            details: Optional additional error details dictionary.
        """
        super().__init__(message, "SCHEMA_FETCH_ERROR", details)


class QueryExecutionError(QueryGenerationError):
    """Exception for query execution failures."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """Initialize the query execution error.
        
        Args:
            message: Error message string.
            details: Optional additional error details dictionary.
        """
        super().__init__(message, "QUERY_EXECUTION_ERROR", details)


class APIKeyError(QueryGenerationError):
    """Exception for API key configuration issues."""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """Initialize the API key error.
        
        Args:
            message: Error message string.
            details: Optional additional error details dictionary.
        """
        super().__init__(message, "API_KEY_ERROR", details)


class ErrorHandler:
    """Unified error handler for query generation module.
    
    Provides consistent error response formatting and categorization
    across all endpoints and workflows.
    """
    
    @staticmethod
    def is_api_key_error(error: Exception) -> bool:
        """
        Detect if an error is related to API key configuration.
        
        Args:
            error: Exception to check
            
        Returns:
            True if error is API key related, False otherwise
        """
        error_message = str(error).lower()
        error_str = str(error)
        
        api_key_indicators = [
            "api key" in error_message and any(
                phrase in error_message
                for phrase in ["not found", "invalid", "missing", "not configured"]
            ),
            "model name format" in error_message,
            "GenerateContentRequest.model" in error_str,
            "authentication" in error_message and "api" in error_message,
            "unauthorized" in error_message and "api" in error_message,
        ]
        
        return any(api_key_indicators)
    
    @staticmethod
    def build_error_response(
        error: Exception,
        error_code: Optional[str] = None,
        request_id: Optional[str] = None,
        question: Optional[str] = None,
        schema: Optional[Dict[str, Any]] = None,
        start_time: Optional[datetime] = None,
        additional_details: Optional[Dict[str, Any]] = None
    ) -> DetailedResponse:
        """
        Build a standardized error response from an exception.
        
        Args:
            error: Exception that occurred
            error_code: Optional error code (auto-detected if not provided)
            request_id: Optional request ID for tracking
            question: Optional original question for context
            schema: Optional schema for user-friendly error messages
            start_time: Optional start time for calculating processing time
            additional_details: Optional additional details to include
            
        Returns:
            DetailedResponse with standardized error format
        """
        # Calculate processing time if start_time provided
        processing_time_ms = None
        if start_time:
            processing_time_ms = int(
                (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            )
        
        # Auto-detect error code if not provided
        if not error_code:
            if isinstance(error, QueryGenerationError):
                error_code = error.error_code
            elif ErrorHandler.is_api_key_error(error):
                error_code = "API_KEY_ERROR"
            else:
                error_code = "QUERY_GENERATION_ERROR"
        
        # Build user-friendly message
        if isinstance(error, QueryGenerationError):
            user_message = error.message
        elif ErrorHandler.is_api_key_error(error):
            user_message = ERROR_LLM_API_KEY_NOT_CONFIGURED
        elif schema:
            user_message = get_user_friendly_error_message(
                str(error), schema
            )
        else:
            user_message = ERROR_INTERNAL_SERVER_ERROR
            if request_id:
                user_message += f" Request ID: {request_id}."
        
        # Build details dictionary
        details = {
            "original_error": str(error),
        }
        
        if request_id:
            details["request_id"] = request_id
        
        if question:
            details["question"] = question
        
        if processing_time_ms is not None:
            details["processing_time_ms"] = processing_time_ms
        
        if additional_details:
            details.update(additional_details)
        
        # Merge with exception details if available
        if isinstance(error, QueryGenerationError) and error.details:
            details.update(error.details)
        
        return DetailedResponse(
            success=False,
            message=user_message,
            data=None,
            error_code=error_code,
            details=details,
            timestamp=datetime.now(timezone.utc)  # Use datetime object, not isoformat string
        )
    
    @staticmethod
    def handle_sql_generation_error(
        error: Exception,
        schema: Dict[str, Any],
        question: str,
        request_id: Optional[str] = None
    ) -> DetailedResponse:
        """
        Handle SQL generation errors specifically.
        
        Args:
            error: Exception that occurred during SQL generation
            schema: Database schema for context
            question: Original user question
            request_id: Optional request ID
            
        Returns:
            DetailedResponse with error information
        """
        logger.error(
            f"[{request_id or 'unknown'}] SQL generation error: {error}",
            exc_info=True
        )
        
        return ErrorHandler.build_error_response(
            error=error,
            request_id=request_id,
            question=question,
            schema=schema
        )
    
    @staticmethod
    def handle_critical_error(
        error: Exception,
        request_id: str,
        question: Optional[str] = None,
        start_time: Optional[datetime] = None,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> DetailedResponse:
        """
        Handle critical errors in query processing workflow.
        
        Args:
            error: Exception that occurred
            request_id: Request ID for tracking
            question: Optional original question
            start_time: Optional start time for processing time calculation
            additional_context: Optional additional context (e.g., temp_file_path)
            
        Returns:
            DetailedResponse with error information
        """
        logger.error(
            f"[{request_id}] Critical error: {error}",
            exc_info=True
        )
        
        return ErrorHandler.build_error_response(
            error=error,
            request_id=request_id,
            question=question,
            start_time=start_time,
            additional_details=additional_context
        )


# Create singleton instance for convenience
error_handler = ErrorHandler()

