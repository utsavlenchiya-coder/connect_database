"""
Unit tests for app.apis.query_generation.utils.responses module.

Tests error handler and exception classes.
"""

import pytest
from datetime import datetime, timezone
from app.apis.query_generation.utils.responses import (
    QueryGenerationError,
    SafetyViolationError,
    SchemaFetchError,
    QueryExecutionError,
    APIKeyError,
    ErrorHandler,
    error_handler
)


@pytest.mark.unit
class TestQueryGenerationExceptions:
    """Unit tests for query generation exception classes."""
    
    def test_query_generation_error_creation(self):
        """Test creating QueryGenerationError."""
        error = QueryGenerationError("Test error message")
        
        assert str(error) == "Test error message"
        assert error.message == "Test error message"
        assert error.error_code == "QUERY_GENERATION_ERROR"
        assert error.details == {}
    
    def test_query_generation_error_with_details(self):
        """Test creating QueryGenerationError with details."""
        details = {"query": "SELECT * FROM users", "database": "postgresql"}
        error = QueryGenerationError("Test error", details=details)
        
        assert error.details == details
    
    def test_safety_violation_error(self):
        """Test creating SafetyViolationError."""
        error = SafetyViolationError("Dangerous query detected")
        
        assert error.message == "Dangerous query detected"
        assert error.error_code == "SAFETY_VIOLATION"
    
    def test_schema_fetch_error(self):
        """Test creating SchemaFetchError."""
        error = SchemaFetchError("Failed to fetch schema")
        
        assert error.message == "Failed to fetch schema"
        assert error.error_code == "SCHEMA_FETCH_ERROR"
    
    def test_query_execution_error(self):
        """Test creating QueryExecutionError."""
        error = QueryExecutionError("Query execution failed")
        
        assert error.message == "Query execution failed"
        assert error.error_code == "QUERY_EXECUTION_ERROR"
    
    def test_api_key_error(self):
        """Test creating APIKeyError."""
        error = APIKeyError("API key not configured")
        
        assert error.message == "API key not configured"
        assert error.error_code == "API_KEY_ERROR"


@pytest.mark.unit
class TestErrorHandler:
    """Unit tests for ErrorHandler."""
    
    def test_error_handler_is_api_key_error_true(self):
        """Test detecting API key errors."""
        error = Exception("API key not found")
        
        result = ErrorHandler.is_api_key_error(error)
        
        assert result is True
    
    def test_error_handler_is_api_key_error_false(self):
        """Test detecting non-API key errors."""
        error = Exception("Connection failed")
        
        result = ErrorHandler.is_api_key_error(error)
        
        assert result is False
    
    def test_build_error_response(self):
        """Test building error response."""
        error = Exception("Test error")
        response = ErrorHandler.build_error_response(
            error=error,
            error_code="TEST_ERROR",
            request_id="test-123"
        )
        
        assert response is not None
        assert response.success is False
    
    def test_handle_critical_error(self):
        """Test handling critical errors."""
        error = Exception("Critical error")
        response = error_handler.handle_critical_error(
            error=error,
            request_id="test-123",
            question="Test question",
            start_time=datetime.now(timezone.utc)
        )
        
        assert response is not None
        assert response.success is False
    
    def test_error_handler_singleton(self):
        """Test error_handler singleton."""
        assert error_handler is not None
        assert isinstance(error_handler, ErrorHandler)

