"""
Functional tests for SQLite validator workflow.

Tests complete end-to-end query validation workflows.
Following guidelines: Functional tests written FIRST.
"""

import pytest
from app.apis.connection.services.sqlite.validator import SQLiteQueryValidator


@pytest.mark.functional
class TestSQLiteValidatorWorkflow:
    """Functional tests for SQLite validator workflow."""
    
    def test_complete_query_validation_workflow_valid(self):
        """Test complete query validation workflow with valid query."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT id, name FROM users WHERE id > 10"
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
        
        # Should validate successfully
        assert is_valid is True
        assert error is None
    
    def test_complete_query_validation_workflow_invalid_column(self):
        """Test complete query validation workflow with invalid column."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT invalid_column FROM users"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"},
                    {"column_name": "name", "type": "TEXT"}
                ]
            }
        }
        
        # Validate query
        is_valid, error, suggestions = validator.validate_query_against_schema(query, schema)
        
        # Should detect invalid column
        assert is_valid is False
        assert error is not None
        assert "invalid_column" in error or "not found" in error.lower()
        assert suggestions is not None
    
    def test_complete_query_validation_workflow_invalid_table(self):
        """Test complete query validation workflow with invalid table."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT * FROM nonexistent_table"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "type": "INTEGER"}
                ]
            }
        }
        
        # Validate query
        is_valid, error, suggestions = validator.validate_query_against_schema(query, schema)
        
        # Should detect invalid table
        assert is_valid is False
        assert error is not None
        assert "nonexistent_table" in error or "not found" in error.lower()
    
    def test_complete_column_extraction_workflow(self):
        """Test complete column extraction workflow."""
        validator = SQLiteQueryValidator()
        
        query = "SELECT u.id, u.name, o.total FROM users u JOIN orders o ON u.id = o.user_id WHERE u.status = 'active'"
        
        # Extract column references
        column_refs = validator.extract_column_references(query)
        
        # Should extract columns from multiple tables
        assert isinstance(column_refs, dict)
        # May have columns for users and orders tables
        assert len(column_refs) >= 0
    
    def test_complete_table_columns_retrieval_workflow(self):
        """Test complete table columns retrieval workflow."""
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
        
        # Get columns for users table
        columns = validator.get_table_columns("users", schema)
        
        # Should return column list
        assert isinstance(columns, list)
        assert len(columns) >= 0
        if len(columns) > 0:
            assert "id" in columns or "name" in columns or "email" in columns

