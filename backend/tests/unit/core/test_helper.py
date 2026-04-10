"""
Unit tests for app.helper module.

Tests helper utility functions.
"""

import pytest
from fastapi import HTTPException
from app.helper import (
    raise_http_exception,
    success_response,
    error_response,
    validate_email,
    validate_password_strength,
    sanitize_string,
    paginate_query
)


@pytest.mark.unit
class TestHelper:
    """Unit tests for helper utilities."""
    
    def test_raise_http_exception(self):
        """Test raising HTTP exception."""
        with pytest.raises(HTTPException) as exc_info:
            raise_http_exception(status_code=404, detail="Not found")
        
        assert exc_info.value.status_code == 404
        assert exc_info.value.detail == "Not found"
    
    def test_success_response(self):
        """Test creating success response."""
        response = success_response("Operation successful", data={"id": 1})
        
        assert response["success"] is True
        assert response["message"] == "Operation successful"
        assert response["data"] == {"id": 1}
        assert "timestamp" in response
    
    def test_success_response_without_data(self):
        """Test success response without data."""
        response = success_response("Done")
        
        assert response["success"] is True
        assert response["message"] == "Done"
        assert "timestamp" in response
    
    def test_error_response(self):
        """Test creating error response."""
        response = error_response("Operation failed", error_code="ERR_001")
        
        assert response["success"] is False
        assert response["message"] == "Operation failed"
        assert response["error_code"] == "ERR_001"
        assert "timestamp" in response
    
    def test_validate_email_valid(self):
        """Test email validation with valid email."""
        assert validate_email("test@example.com") is True
        assert validate_email("user.name@domain.co.uk") is True
    
    def test_validate_email_invalid(self):
        """Test email validation with invalid email."""
        assert validate_email("invalid-email") is False
        assert validate_email("@domain.com") is False
        assert validate_email("user@") is False
    
    def test_validate_password_strength_strong(self):
        """Test password strength validation with strong password."""
        is_valid, message = validate_password_strength("StrongPass123!")
        
        assert is_valid is True
        assert "valid" in message.lower() or message == ""
    
    def test_validate_password_strength_weak(self):
        """Test password strength validation with weak password."""
        is_valid, message = validate_password_strength("weak")
        
        assert is_valid is False
        assert len(message) > 0
    
    def test_sanitize_string(self):
        """Test string sanitization."""
        result = sanitize_string("  Test String  ", max_length=10)
        
        assert result == "Test Strin"
        assert len(result) <= 10
    
    def test_paginate_query(self):
        """Test query pagination."""
        # Mock SQLAlchemy query object
        from unittest.mock import Mock
        mock_query = Mock()
        mock_query.count.return_value = 100
        mock_query.offset.return_value.limit.return_value.all.return_value = list(range(10))
        
        page = 1
        limit = 10
        
        paginated = paginate_query(mock_query, page=page, limit=limit)
        
        assert "items" in paginated
        assert "total" in paginated
        assert paginated["total"] == 100
        assert "page" in paginated
        assert "limit" in paginated
        assert "total_pages" in paginated
        assert "has_next" in paginated
        assert "has_previous" in paginated
    
    def test_raise_http_exception_with_headers(self):
        """Test raising HTTP exception with custom headers."""
        headers = {"X-Custom-Header": "value"}
        
        with pytest.raises(HTTPException) as exc_info:
            raise_http_exception(status_code=403, detail="Forbidden", headers=headers)
        
        assert exc_info.value.status_code == 403
        assert exc_info.value.detail == "Forbidden"
        assert exc_info.value.headers == headers
    
    def test_raise_http_exception_without_headers(self):
        """Test raising HTTP exception without headers."""
        with pytest.raises(HTTPException) as exc_info:
            raise_http_exception(status_code=500, detail="Internal error")
        
        assert exc_info.value.status_code == 500
        assert exc_info.value.headers is None
    
    def test_error_response_with_details(self):
        """Test error response with error details."""
        details = {"field": "email", "reason": "Invalid format"}
        response = error_response(
            "Validation failed",
            error_code="VALIDATION_ERROR",
            details=details
        )
        
        assert response["success"] is False
        assert response["details"] == details
    
    def test_error_response_without_error_code(self):
        """Test error response without error code."""
        response = error_response("Error occurred")
        
        assert response["success"] is False
        assert "error_code" not in response
    
    def test_error_response_without_details(self):
        """Test error response without details."""
        response = error_response("Error occurred", error_code="ERROR")
        
        assert response["success"] is False
        assert "details" not in response
    
    def test_validate_email_edge_cases(self):
        """Test email validation with edge cases."""
        # Valid edge cases
        assert validate_email("a@b.co") is True
        assert validate_email("user+tag@example.com") is True
        assert validate_email("user_name@example-domain.com") is True
        
        # Invalid edge cases
        assert validate_email("") is False
        assert validate_email("no-at-sign") is False
        assert validate_email("@nodomain.com") is False
        assert validate_email("nodomain@") is False
        assert validate_email("user@domain") is False  # No TLD
    
    def test_validate_password_strength_all_requirements(self):
        """Test password strength validation with all requirements."""
        # Test each requirement individually
        # Too short
        is_valid, msg = validate_password_strength("Short1!")
        assert is_valid is False
        
        # No uppercase
        is_valid, msg = validate_password_strength("lowercase123!")
        assert is_valid is False
        assert "uppercase" in msg.lower()
        
        # No lowercase
        is_valid, msg = validate_password_strength("UPPERCASE123!")
        assert is_valid is False
        assert "lowercase" in msg.lower()
        
        # No digit
        is_valid, msg = validate_password_strength("NoDigitPass!")
        assert is_valid is False
        assert "digit" in msg.lower()
        
        # No special character
        is_valid, msg = validate_password_strength("NoSpecial123")
        assert is_valid is False
        assert "special" in msg.lower()
        
        # Valid password
        is_valid, msg = validate_password_strength("ValidPass123!")
        assert is_valid is True
    
    def test_sanitize_string_edge_cases(self):
        """Test string sanitization with edge cases."""
        # Empty string
        result = sanitize_string("")
        assert result == ""
        
        # Only whitespace
        result = sanitize_string("   ")
        assert result == ""
        
        # Already clean
        result = sanitize_string("CleanString")
        assert result == "CleanString"
        
        # Exactly at max_length
        result = sanitize_string("A" * 10, max_length=10)
        assert len(result) == 10
        
        # Unicode characters
        result = sanitize_string("  Test中文  ", max_length=20)
        assert result == "Test中文"
    
    def test_sanitize_string_default_max_length(self):
        """Test string sanitization with default max_length."""
        long_string = "A" * 300
        result = sanitize_string(long_string)
        
        assert len(result) == 255  # Default max_length
    
    def test_paginate_query_edge_cases(self):
        """Test query pagination with edge cases."""
        from unittest.mock import Mock
        
        # Empty result set
        mock_query = Mock()
        mock_query.count.return_value = 0
        mock_query.offset.return_value.limit.return_value.all.return_value = []
        
        paginated = paginate_query(mock_query, page=1, limit=10)
        
        assert paginated["total"] == 0
        assert paginated["total_pages"] == 0
        assert paginated["has_next"] is False
        assert paginated["has_previous"] is False
        
        # Single page
        mock_query.count.return_value = 5
        mock_query.offset.return_value.limit.return_value.all.return_value = list(range(5))
        
        paginated = paginate_query(mock_query, page=1, limit=10)
        
        assert paginated["total"] == 5
        assert paginated["total_pages"] == 1
        assert paginated["has_next"] is False
        
        # Last page
        mock_query.count.return_value = 25
        mock_query.offset.return_value.limit.return_value.all.return_value = list(range(5))
        
        paginated = paginate_query(mock_query, page=3, limit=10)
        
        assert paginated["page"] == 3
        assert paginated["total_pages"] == 3
        assert paginated["has_next"] is False
        assert paginated["has_previous"] is True
    
    def test_paginate_query_custom_page_and_limit(self):
        """Test query pagination with custom page and limit."""
        from unittest.mock import Mock
        
        mock_query = Mock()
        mock_query.count.return_value = 100
        mock_query.offset.return_value.limit.return_value.all.return_value = list(range(20))
        
        paginated = paginate_query(mock_query, page=2, limit=20)
        
        assert paginated["page"] == 2
        assert paginated["limit"] == 20
        assert paginated["total_pages"] == 5
        assert paginated["has_next"] is True
        assert paginated["has_previous"] is True

