"""
Unit tests for app.core.response_helpers module.

Tests response helper functions for creating standardized API responses.
"""

import pytest
from unittest.mock import Mock
from fastapi import Request
from app.core.response_helpers import (
    get_request_id,
    success_response,
    error_response,
)
from app.core.schemas import APIResponse


@pytest.mark.unit
class TestGetRequestId:
    """Unit tests for get_request_id function."""
    
    def test_get_request_id_exists(self):
        """Test getting request ID when it exists."""
        request = Mock(spec=Request)
        request.state.request_id = "test-request-id-123"
        
        result = get_request_id(request)
        
        assert result == "test-request-id-123"
    
    def test_get_request_id_not_exists(self):
        """Test getting request ID when it doesn't exist."""
        request = Mock(spec=Request)
        delattr(request.state, 'request_id')
        
        result = get_request_id(request)
        
        assert result is None


@pytest.mark.unit
class TestSuccessResponse:
    """Unit tests for success_response function."""
    
    def test_success_response_with_data(self):
        """Test creating success response with data."""
        data = {"id": 1, "name": "Test"}
        response = success_response(data=data, message="Success")
        
        assert isinstance(response, APIResponse)
        assert response.success is True
        assert response.data == data
        assert response.message == "Success"
        assert response.error_code is None
    
    def test_success_response_without_data(self):
        """Test creating success response without data."""
        response = success_response(message="Operation completed")
        
        assert response.success is True
        assert response.data is None
        assert response.message == "Operation completed"
    
    def test_success_response_with_request_id(self):
        """Test creating success response with request ID."""
        request = Mock(spec=Request)
        request.state.request_id = "test-request-id"
        
        response = success_response(data={"test": "data"}, request=request)
        
        assert response.request_id == "test-request-id"
    
    def test_success_response_without_request(self):
        """Test creating success response without request."""
        response = success_response(data={"test": "data"})
        
        assert response.request_id is None


@pytest.mark.unit
class TestErrorResponse:
    """Unit tests for error_response function."""
    
    def test_error_response_creation(self):
        """Test creating error response."""
        response = error_response(
            message="Operation failed",
            error_code="OPERATION_FAILED"
        )
        
        assert isinstance(response, APIResponse)
        assert response.success is False
        assert response.message == "Operation failed"
        assert response.error_code == "OPERATION_FAILED"
        assert response.data is None
    
    def test_error_response_with_data(self):
        """Test creating error response with error details."""
        error_data = {"field": "email", "reason": "Invalid format"}
        response = error_response(
            message="Validation failed",
            error_code="VALIDATION_ERROR",
            data=error_data
        )
        
        assert response.data == error_data
    
    def test_error_response_with_request_id(self):
        """Test creating error response with request ID."""
        request = Mock(spec=Request)
        request.state.request_id = "test-request-id"
        
        response = error_response(
            message="Error occurred",
            error_code="ERROR",
            request=request
        )
        
        assert response.request_id == "test-request-id"
    
    def test_error_response_without_request(self):
        """Test creating error response without request."""
        response = error_response(
            message="Error occurred",
            error_code="ERROR"
        )
        
        assert response.request_id is None
    
    def test_get_request_id_with_none_state(self):
        """Test get_request_id when request.state is None."""
        request = Mock(spec=Request)
        # Create a mock state that doesn't have request_id attribute
        # Use spec_set to prevent automatic attribute creation
        request.state = Mock(spec=['__class__'])
        # Don't set request_id attribute - getattr will return None
        
        result = get_request_id(request)
        
        # getattr(request.state, 'request_id', None) will return None when attribute doesn't exist
        assert result is None
    
    def test_success_response_with_none_data(self):
        """Test success response with explicitly None data."""
        response = success_response(data=None, message="Test")
        
        assert response.data is None
        assert response.success is True
    
    def test_success_response_with_empty_string_message(self):
        """Test success response with empty string message."""
        response = success_response(data={"test": "data"}, message="")
        
        assert response.message == ""
        assert response.success is True
    
    def test_error_response_with_empty_string_message(self):
        """Test error response with empty string message."""
        response = error_response(message="", error_code="ERROR")
        
        assert response.message == ""
        assert response.success is False
    
    def test_error_response_with_none_data(self):
        """Test error response with None data."""
        response = error_response(
            message="Error",
            error_code="ERROR",
            data=None
        )
        
        assert response.data is None
        assert response.success is False
    
    def test_success_response_with_complex_data(self):
        """Test success response with complex nested data."""
        complex_data = {
            "users": [
                {"id": 1, "name": "User1"},
                {"id": 2, "name": "User2"}
            ],
            "metadata": {
                "total": 2,
                "page": 1
            }
        }
        
        response = success_response(data=complex_data, message="Success")
        
        assert response.data == complex_data
        assert isinstance(response.data["users"], list)
        assert len(response.data["users"]) == 2
    
    def test_error_response_with_complex_data(self):
        """Test error response with complex error details."""
        error_details = {
            "validation_errors": [
                {"field": "email", "message": "Invalid format"},
                {"field": "password", "message": "Too weak"}
            ],
            "code": "VALIDATION_FAILED"
        }
        
        response = error_response(
            message="Validation failed",
            error_code="VALIDATION_ERROR",
            data=error_details
        )
        
        assert response.data == error_details
        assert len(response.data["validation_errors"]) == 2

