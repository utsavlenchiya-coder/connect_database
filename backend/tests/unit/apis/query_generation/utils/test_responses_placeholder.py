"""
Unit tests for app.apis.query_generation.utils.responses module.

Tests response building and error handling utilities.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import patch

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
class TestQueryGenerationError:
    """Unit tests for QueryGenerationError exception."""

    def test_query_generation_error_creation(self):
        """Test QueryGenerationError creation with default values."""
        error = QueryGenerationError("Test error")

        assert error.message == "Test error"
        assert error.error_code == "QUERY_GENERATION_ERROR"
        assert error.details == {}

    def test_query_generation_error_with_code_and_details(self):
        """Test QueryGenerationError with custom code and details."""
        details = {"field": "test"}
        error = QueryGenerationError("Test error", "CUSTOM_ERROR", details)

        assert error.message == "Test error"
        assert error.error_code == "CUSTOM_ERROR"
        assert error.details == details


@pytest.mark.unit
class TestSpecificErrors:
    """Unit tests for specific error types."""

    def test_safety_violation_error(self):
        """Test SafetyViolationError creation."""
        error = SafetyViolationError("Unsafe query")

        assert error.message == "Unsafe query"
        assert error.error_code == "SAFETY_VIOLATION"

    def test_schema_fetch_error(self):
        """Test SchemaFetchError creation."""
        error = SchemaFetchError("Schema fetch failed")

        assert error.message == "Schema fetch failed"
        assert error.error_code == "SCHEMA_FETCH_ERROR"

    def test_query_execution_error(self):
        """Test QueryExecutionError creation."""
        error = QueryExecutionError("Query execution failed")

        assert error.message == "Query execution failed"
        assert error.error_code == "QUERY_EXECUTION_ERROR"

    def test_api_key_error(self):
        """Test APIKeyError creation."""
        error = APIKeyError("API key missing")

        assert error.message == "API key missing"
        assert error.error_code == "API_KEY_ERROR"


@pytest.mark.unit
class TestErrorHandler:
    """Unit tests for ErrorHandler class."""

    def test_is_api_key_error_true(self):
        """Test detecting API key related errors."""
        # Test various API key error patterns
        assert ErrorHandler.is_api_key_error(Exception("API key not found")) is True
        assert ErrorHandler.is_api_key_error(Exception("API key invalid")) is True
        assert ErrorHandler.is_api_key_error(Exception("model name format")) is True
        assert ErrorHandler.is_api_key_error(Exception("GenerateContentRequest.model")) is True
        assert ErrorHandler.is_api_key_error(Exception("authentication api")) is True

    def test_is_api_key_error_false(self):
        """Test not detecting non-API key errors."""
        assert ErrorHandler.is_api_key_error(Exception("Database connection failed")) is False
        assert ErrorHandler.is_api_key_error(Exception("Syntax error")) is False

    def test_build_error_response_query_generation_error(self):
        """Test building error response from QueryGenerationError."""
        error = QueryGenerationError("Test error", "CUSTOM_CODE", {"key": "value"})

        response = ErrorHandler.build_error_response(error, request_id="req-123")

        assert response.success is False
        assert response.message == "Test error"
        assert response.error_code == "CUSTOM_CODE"
        assert response.details["original_error"] == "Test error"
        assert response.details["key"] == "value"
        assert response.details["request_id"] == "req-123"

    def test_build_error_response_api_key_error(self):
        """Test building error response for API key errors."""
        error = Exception("API key not configured")

        response = ErrorHandler.build_error_response(error)

        assert response.success is False
        assert response.error_code == "API_KEY_ERROR"

    def test_build_error_response_generic_error(self):
        """Test building error response for generic errors."""
        error = Exception("Generic error")

        response = ErrorHandler.build_error_response(error, request_id="req-123")

        assert response.success is False
        assert response.error_code == "QUERY_GENERATION_ERROR"
        assert "Request ID: req-123" in response.message

    def test_build_error_response_with_schema(self):
        """Test building error response with schema for user-friendly messages."""
        error = Exception("Some error")

        with patch('app.apis.query_generation.utils.responses.get_user_friendly_error_message') as mock_get_msg:
            mock_get_msg.return_value = "User-friendly message"

            response = ErrorHandler.build_error_response(error, schema={"tables": []})

            mock_get_msg.assert_called_once_with("Some error", {"tables": []})
            assert response.message == "User-friendly message"

    def test_build_error_response_with_start_time(self):
        """Test building error response with processing time calculation."""
        start_time = datetime.now(timezone.utc)
        error = Exception("Test error")

        response = ErrorHandler.build_error_response(error, start_time=start_time)

        assert "processing_time_ms" in response.details
        assert isinstance(response.details["processing_time_ms"], int)

    def test_build_error_response_with_question(self):
        """Test building error response with question context."""
        error = Exception("Test error")

        response = ErrorHandler.build_error_response(error, question="Test question")

        assert response.details["question"] == "Test question"

    def test_build_error_response_with_additional_details(self):
        """Test building error response with additional details."""
        error = Exception("Test error")
        additional = {"extra": "info"}

        response = ErrorHandler.build_error_response(error, additional_details=additional)

        assert response.details["extra"] == "info"

    def test_handle_sql_generation_error(self):
        """Test handling SQL generation errors."""
        error = Exception("SQL generation failed")
        schema = {"tables": []}
        question = "Show users"

        with patch('app.apis.query_generation.utils.responses.logger') as mock_logger:
            response = ErrorHandler.handle_sql_generation_error(
                error, schema, question, "req-123"
            )

            mock_logger.error.assert_called_once()
            assert response.success is False
            assert response.details["question"] == question
            assert response.details["request_id"] == "req-123"

    def test_handle_critical_error(self):
        """Test handling critical errors."""
        error = Exception("Critical error")
        start_time = datetime.now(timezone.utc)

        with patch('app.apis.query_generation.utils.responses.logger') as mock_logger:
            response = ErrorHandler.handle_critical_error(
                error, "req-123", "Test question", start_time, {"context": "test"}
            )

            mock_logger.error.assert_called_once()
            assert response.success is False
            assert response.details["question"] == "Test question"
            assert response.details["context"] == "test"
            assert "processing_time_ms" in response.details


@pytest.mark.unit
class TestErrorHandlerSingleton:
    """Unit tests for the error_handler singleton instance."""

    def test_singleton_instance(self):
        """Test that error_handler is an ErrorHandler instance."""
        assert isinstance(error_handler, ErrorHandler)

    def test_singleton_methods(self):
        """Test that singleton methods work."""
        error = Exception("Test error")

        response = error_handler.build_error_response(error)

        assert response.success is False
        assert response.error_code == "QUERY_GENERATION_ERROR"