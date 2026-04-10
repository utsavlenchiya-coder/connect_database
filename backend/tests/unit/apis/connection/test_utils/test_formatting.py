"""
Unit tests for app.apis.connection.utils.formatting module.

Tests query result formatting utilities.
"""

import pytest
from app.apis.connection.utils.formatting import format_query_results


@pytest.mark.unit
class TestFormatting:
    """Unit tests for formatting utilities."""
    
    def test_format_query_results_basic(self):
        """Test formatting basic query results."""
        rows = [
            {"id": 1, "name": "User 1"},
            {"id": 2, "name": "User 2"}
        ]
        columns = ["id", "name"]
        
        formatted = format_query_results(rows, columns)
        
        assert formatted is not None
        assert isinstance(formatted, list)
        assert len(formatted) == len(rows)
    
    def test_format_query_results_empty(self):
        """Test formatting empty query results."""
        rows = []
        columns = []
        
        formatted = format_query_results(rows, columns)
        
        assert formatted is not None
        assert isinstance(formatted, list)
        assert len(formatted) == 0
    
    def test_format_query_results_with_different_types(self):
        """Test formatting results with different data types."""
        rows = [
            {"id": 1, "name": "Test", "active": True, "score": 95.5}
        ]
        columns = ["id", "name", "active", "score"]
        
        formatted = format_query_results(rows, columns)
        
        assert formatted is not None
        assert len(formatted) > 0

