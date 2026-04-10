"""
Integration tests for response_helpers module.

Tests response helpers integration with FastAPI and request handling.
"""

import pytest
from unittest.mock import Mock
from fastapi import Request
from app.core.response_helpers import (
    get_request_id,
    success_response,
    error_response
)
from app.core.schemas import APIResponse


@pytest.mark.integration
class TestResponseHelpersIntegration:
    """Integration tests for response helpers."""
    
    def test_get_request_id_with_fastapi_request(self, client):
        """Test get_request_id with actual FastAPI request."""
        # Create a request with request_id in state
        response = client.get("/")
        
        # Simulate request with request_id
        request = Mock(spec=Request)
        request.state.request_id = "integration-test-123"
        
        request_id = get_request_id(request)
        
        assert request_id == "integration-test-123"
    
    def test_success_response_integration_with_request(self, client):
        """Test success_response integration with FastAPI request."""
        request = Mock(spec=Request)
        request.state.request_id = "test-request-id"
        
        data = {"id": 1, "name": "Test"}
        response = success_response(data=data, message="Success", request=request)
        
        assert isinstance(response, APIResponse)
        assert response.success is True
        assert response.request_id == "test-request-id"
        assert response.data == data
    
    def test_error_response_integration_with_request(self, client):
        """Test error_response integration with FastAPI request."""
        request = Mock(spec=Request)
        request.state.request_id = "error-request-id"
        
        response = error_response(
            message="Error occurred",
            error_code="ERROR_001",
            request=request
        )
        
        assert isinstance(response, APIResponse)
        assert response.success is False
        assert response.request_id == "error-request-id"
        assert response.error_code == "ERROR_001"
    
    def test_response_helpers_with_missing_request_id(self, client):
        """Test response helpers when request_id is missing."""
        request = Mock(spec=Request)
        request.state = Mock(spec=['__class__'])  # Use spec to prevent auto-attribute creation
        # Don't set request_id attribute on state - use spec_set or getattr will return None
        
        response = success_response(data={"test": "data"}, request=request)
        
        # getattr(request.state, 'request_id', None) should return None when attribute doesn't exist
        assert response.request_id is None
    
    def test_response_helpers_workflow_integration(self, client):
        """Test complete response helpers workflow in integration."""
        # Simulate successful operation
        request = Mock(spec=Request)
        request.state.request_id = "workflow-test"
        
        success_resp = success_response(
            data={"result": "success"},
            message="Operation completed",
            request=request
        )
        
        assert success_resp.success is True
        assert success_resp.request_id == "workflow-test"
        
        # Simulate error operation
        error_resp = error_response(
            message="Operation failed",
            error_code="OP_FAILED",
            request=request
        )
        
        assert error_resp.success is False
        assert error_resp.request_id == "workflow-test"
    
    def test_response_helpers_with_none_request(self, client):
        """Test response helpers with None request."""
        response = success_response(data={"test": "data"}, request=None)
        
        assert response.request_id is None
        assert response.success is True

