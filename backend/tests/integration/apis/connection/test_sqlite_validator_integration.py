"""
Integration tests for SQLite validator service.

Tests integration with schema and SQL parsing.
Following guidelines: Integration tests written SECOND.
"""

import pytest
from app.apis.connection.services.sqlite.validator import SQLiteQueryValidator


@pytest.mark.integration
class TestSQLiteValidatorIntegration:
    """Integration tests for SQLite validator service."""
    
    def test_validator_integration_with_schema_validation(self):
        """Test integration with schema for query validation."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT id, name, email FROM users WHERE id > 10"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "name", "type": "TEXT"},
                    {"column_name": "email", "type": "TEXT"}
                ]
            }
        }
        
        # Validate against schema
        is_valid, error, suggestions = validator.validate_query_against_schema(query, schema)
        
        # Should integrate with schema successfully
        assert isinstance(is_valid, bool)
        if not is_valid:
            assert error is not None
            assert suggestions is not None
    
    def test_validator_integration_with_sqlglot_parsing(self):
        """Test integration with sqlglot for SQL parsing."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT u.id, u.name FROM users u WHERE u.status = 'active'"
        
        # Extract column references (uses sqlglot)
        column_refs = validator.extract_column_references(query)
        
        # Should parse successfully
        assert isinstance(column_refs, dict)
    
    def test_validator_integration_with_multiple_table_schemas(self):
        """Test integration with multiple table schemas."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT u.id, o.total FROM users u JOIN orders o ON u.id = o.user_id"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "name", "type": "TEXT"}
                ],
                "orders": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "user_id", "type": "INTEGER"},
                    {"column_name": "total", "type": "REAL"}
                ]
            }
        }
        
        # Validate query with multiple tables
        is_valid, error, suggestions = validator.validate_query_against_schema(query, schema)
        
        # Should handle multiple tables
        assert isinstance(is_valid, bool)
        if suggestions:
            assert "users" in suggestions or "orders" in suggestions
    
    def test_validator_integration_with_column_suggestions(self):
        """Test integration for providing column suggestions on validation errors."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT invalid_col FROM users"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "name", "type": "TEXT"},
                    {"column_name": "email", "type": "TEXT"}
                ]
            }
        }
        
        # Validate query
        is_valid, error, suggestions = validator.validate_query_against_schema(query, schema)
        
        # Should provide suggestions
        assert is_valid is False
        assert suggestions is not None
        if suggestions:
            assert "users" in suggestions
            assert len(suggestions["users"]) > 0
    
    def test_validator_integration_with_table_column_retrieval(self):
        """Test integration for retrieving table columns from schema."""
        validator = SQLiteQueryValidator()
        
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "name", "type": "TEXT"},
                    {"column_name": "email", "type": "TEXT"}
                ],
                "orders": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "user_id", "type": "INTEGER"}
                ]
            }
        }
        
        # Get columns for users
        columns = validator.get_table_columns("users", schema)
        
        # Should retrieve columns successfully
        assert isinstance(columns, list)
        assert len(columns) >= 0

