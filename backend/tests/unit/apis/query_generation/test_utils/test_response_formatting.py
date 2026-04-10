"""
Unit tests for app.apis.query_generation.utils.response_formatting module.

Tests response formatting utilities.
"""

import pytest
from app.apis.query_generation.utils.response_formatting import (
    truncate_text,
    format_nlp_response
)


@pytest.mark.unit
class TestResponseFormatting:
    """Unit tests for response formatting utilities."""
    
    def test_truncate_text_normal(self):
        """Test truncating normal text."""
        text = "This is a long text that needs truncation"
        result = truncate_text(text, 10)
        
        assert result == "This is a "
        assert len(result) == 10
    
    def test_truncate_text_short(self):
        """Test truncating text that's already short."""
        text = "Short"
        result = truncate_text(text, 10)
        
        assert result == "Short"
        assert len(result) == 5
    
    def test_truncate_text_none(self):
        """Test truncating None."""
        result = truncate_text(None, 10)
        
        assert result is None
    
    def test_truncate_text_empty(self):
        """Test truncating empty string."""
        result = truncate_text("", 10)
        
        assert result is None
    
    def test_format_nlp_response_success(self):
        """Test formatting successful NLP response."""
        response = format_nlp_response(
            sql_query="SELECT * FROM users",
            explanation="Get all users",
            confidence=0.95,
            tables_used=["users"],
            success=True
        )
        
        assert response["success"] is True
        assert response["sql_query"] == "SELECT * FROM users"
        assert response["explanation"] == "Get all users"
        assert response["confidence"] == 0.95
        assert response["tables_used"] == ["users"]
    
    def test_format_nlp_response_error(self):
        """Test formatting error NLP response."""
        response = format_nlp_response(
            success=False,
            error_message="Query generation failed"
        )
        
        assert response["success"] is False
        assert response["error"] == "Query generation failed"
    
    def test_format_nlp_response_with_kwargs(self):
        """Test formatting response with additional kwargs."""
        response = format_nlp_response(
            sql_query="SELECT * FROM users",
            success=True,
            custom_field="custom_value"
        )
        
        assert response["success"] is True
        assert response["custom_field"] == "custom_value"

