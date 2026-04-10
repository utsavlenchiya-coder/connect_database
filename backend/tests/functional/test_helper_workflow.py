"""
Functional tests for helper utilities workflow.

Tests helper functions as used in the application.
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


@pytest.mark.functional
class TestHelperWorkflow:
    """Functional tests for helper utilities workflow."""
    
    def test_helper_utilities_exist(self):
        """Test that helper module exists and is importable."""
        # Test that helper module can be imported
        try:
            import app.helper
            assert app.helper is not None
        except ImportError:
            # Helper may be optional or may not be needed
            pytest.skip("Helper module not available")
    
    def test_complete_error_handling_workflow(self):
        """Test complete error handling workflow using helper functions."""
        # Simulate a workflow where an error occurs
        try:
            raise_http_exception(status_code=404, detail="Resource not found")
        except HTTPException as e:
            # Create error response using helper
            error_resp = error_response(
                message=str(e.detail),
                error_code="NOT_FOUND"
            )
            
            assert error_resp["success"] is False
            assert error_resp["message"] == "Resource not found"
            assert error_resp["error_code"] == "NOT_FOUND"
            assert "timestamp" in error_resp
    
    def test_complete_success_workflow(self):
        """Test complete success workflow using helper functions."""
        # Simulate a successful operation
        data = {"id": 1, "name": "Test User", "email": "test@example.com"}
        
        # Validate email using helper
        is_valid = validate_email(data["email"])
        assert is_valid is True
        
        # Create success response
        success_resp = success_response(
            message="User created successfully",
            data=data
        )
        
        assert success_resp["success"] is True
        assert success_resp["data"] == data
        assert "timestamp" in success_resp
    
    def test_user_registration_validation_workflow(self):
        """Test complete user registration validation workflow."""
        # Test valid email
        email = "user@example.com"
        assert validate_email(email) is True
        
        # Test password strength
        password = "StrongPass123!"
        is_valid, message = validate_password_strength(password)
        assert is_valid is True
        
        # Sanitize user input
        username = "  TestUser  "
        sanitized = sanitize_string(username, max_length=20)
        assert sanitized == "TestUser"
        assert len(sanitized) <= 20
        
        # Create success response
        response = success_response(
            message="User registered successfully",
            data={"username": sanitized, "email": email}
        )
        
        assert response["success"] is True
    
    def test_password_validation_workflow_all_failures(self):
        """Test password validation workflow with all failure cases."""
        # Too short
        is_valid, msg = validate_password_strength("Short1!")
        assert is_valid is False
        assert "short" in msg.lower() or "8" in msg
        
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
    
    def test_email_validation_workflow(self):
        """Test email validation workflow with various inputs."""
        # Valid emails
        valid_emails = [
            "user@example.com",
            "user.name@example.com",
            "user+tag@example.co.uk",
            "user123@example-domain.com"
        ]
        
        for email in valid_emails:
            assert validate_email(email) is True
        
        # Invalid emails
        invalid_emails = [
            "invalid-email",
            "@domain.com",
            "user@",
            "user@domain",
            "user name@domain.com",
            ""
        ]
        
        for email in invalid_emails:
            assert validate_email(email) is False
    
    def test_string_sanitization_workflow(self):
        """Test string sanitization workflow."""
        # Test with whitespace
        dirty = "  Test String  "
        clean = sanitize_string(dirty)
        assert clean == "Test String"
        
        # Test with length limit
        long_string = "A" * 300
        truncated = sanitize_string(long_string, max_length=100)
        assert len(truncated) == 100
        
        # Test with special characters
        special = "  Test@String#123  "
        cleaned = sanitize_string(special)
        assert cleaned == "Test@String#123"
    
    def test_pagination_workflow(self):
        """Test pagination workflow with mock query."""
        from unittest.mock import Mock
        
        # Create mock query with 50 items
        mock_query = Mock()
        mock_query.count.return_value = 50
        
        # Mock pagination chain
        mock_offset = Mock()
        mock_limit = Mock()
        mock_query.offset.return_value = mock_offset
        mock_offset.limit.return_value = mock_limit
        mock_limit.all.return_value = list(range(10))  # 10 items per page
        
        # Test first page
        page1 = paginate_query(mock_query, page=1, limit=10)
        assert page1["page"] == 1
        assert page1["total"] == 50
        assert page1["total_pages"] == 5
        assert page1["has_next"] is True
        assert page1["has_previous"] is False
        
        # Test last page
        mock_query.count.return_value = 50
        page5 = paginate_query(mock_query, page=5, limit=10)
        assert page5["page"] == 5
        assert page5["has_next"] is False
        assert page5["has_previous"] is True

