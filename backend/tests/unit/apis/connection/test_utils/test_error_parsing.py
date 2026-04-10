"""
Unit tests for app.apis.connection.utils.errors module.

Tests database error parsing utilities.
"""

import pytest
from app.apis.connection.utils.errors import parse_database_error


@pytest.mark.unit
class TestErrorParsing:
    """Unit tests for error parsing utilities."""
    
    def test_parse_database_error_postgresql(self):
        """Test parsing PostgreSQL errors."""
        error_message = "relation \"users\" does not exist"
        error = Exception(error_message)
        
        result = parse_database_error(error, "postgresql")
        
        assert result is not None
        assert isinstance(result, dict)
        assert "message" in result
        assert "suggestion" in result
    
    def test_parse_database_error_mysql(self):
        """Test parsing MySQL errors."""
        error_message = "Table 'testdb.users' doesn't exist"
        error = Exception(error_message)
        
        result = parse_database_error(error, "mysql")
        
        assert result is not None
        assert isinstance(result, dict)
        assert "message" in result
        assert "suggestion" in result
    
    def test_parse_database_error_sqlite(self):
        """Test parsing SQLite errors."""
        error_message = "no such table: users"
        error = Exception(error_message)
        
        result = parse_database_error(error, "sqlite")
        
        assert result is not None
        assert isinstance(result, dict)
        assert "message" in result
        assert "suggestion" in result
    
    def test_parse_database_error_generic(self):
        """Test parsing generic database errors."""
        error_message = "Connection failed"
        error = Exception(error_message)
        
        result = parse_database_error(error, "postgresql")
        
        assert result is not None
        assert isinstance(result, dict)
        assert "message" in result
        assert "suggestion" in result

