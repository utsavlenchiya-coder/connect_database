"""
Functional tests for SQLite response builder workflow.

Tests complete end-to-end response building workflows.
Following guidelines: Functional tests written FIRST.
"""

import pytest
import sqlite3
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock
from app.apis.connection.services.sqlite.response_builder import SQLiteResponseBuilder
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.functional
class TestSQLiteResponseBuilderWorkflow:
    """Functional tests for SQLite response builder workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_schema_caching_workflow(self):
        """Test complete schema caching workflow."""
        # Create SQLite file
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
        
        try:
            builder = SQLiteResponseBuilder()
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host=tmp_path
            )
            
            # Get schema (should use cache if available)
            with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
                mock_cache.get.return_value = None
                with patch('app.apis.connection.services.sqlite.response_builder.response_builder.fetch_database_schema', new_callable=AsyncMock) as mock_fetch:
                    mock_fetch.return_value = {"tables": {"users": []}}
                    
                    schema = await builder.get_schema_cached(request)
                    
                    # Should return schema
                    assert schema is not None
                    assert "tables" in schema
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_delete_response_building_workflow(self):
        """Test complete DELETE response building workflow."""
        builder = SQLiteResponseBuilder()
        
        question = "Delete all inactive users"
        generated_sql = "DELETE FROM users WHERE status = 'inactive'"
        delete_analysis = {
            "target_table": "users",
            "estimated_rows": 5,
            "has_where_clause": True
        }
        filename = "test.db"
        content = b"sqlite content"
        execution_time = 100.0
        schema = {"tables": {"users": []}}
        
        # Build DELETE response
        response = builder.build_delete_response(
            question, generated_sql, delete_analysis, filename, content, execution_time, schema
        )
        
        # Should build response with safety warnings
        assert response.success is True
        assert response.data is not None
        assert response.data.get("execution_blocked") is True
        assert response.data.get("safety_warning") is True
        assert "delete_analysis" in response.data
    
    def test_complete_insert_response_building_workflow(self):
        """Test complete INSERT response building workflow."""
        builder = SQLiteResponseBuilder()
        
        question = "Add a new user"
        generated_sql = "INSERT INTO users (name, email) VALUES ('John', 'john@example.com')"
        insert_analysis = {
            "target_table": "users",
            "related_tables": [],
            "warnings": []
        }
        filename = "test.db"
        content = b"sqlite content"
        execution_time = 50.0
        schema = {"tables": {"users": []}}
        
        # Build INSERT response
        response = builder.build_insert_response(
            question, generated_sql, insert_analysis, filename, content, execution_time, schema
        )
        
        # Should build response with manual execution required
        assert response.success is True
        assert response.data is not None
        assert response.data.get("execution_blocked") is True
        assert "insert_warning" in response.data or "impact_analysis" in response.data
    
    def test_complete_update_response_building_workflow(self):
        """Test complete UPDATE response building workflow."""
        builder = SQLiteResponseBuilder()
        
        question = "Update user status"
        generated_sql = "UPDATE users SET status = 'active' WHERE id = 1"
        update_analysis = {
            "target_table": "users",
            "estimated_rows": 1,
            "has_where_clause": True
        }
        filename = "test.db"
        content = b"sqlite content"
        execution_time = 75.0
        schema = {"tables": {"users": []}}
        
        # Build UPDATE response
        response = builder.build_update_response(
            question, generated_sql, update_analysis, filename, content, execution_time, schema
        )
        
        # Should build response with safety blocking
        assert response.success is True
        assert response.data is not None
        assert response.data.get("execution_blocked") is True
        assert "impact_analysis" in response.data
    
    def test_complete_safe_query_execution_workflow(self):
        """Test complete safe query execution workflow."""
        # Create SQLite file with data
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.execute("INSERT INTO users (id, name) VALUES (1, 'Test User')")
            conn.commit()
            conn.close()
        
        try:
            builder = SQLiteResponseBuilder()
            import time
            
            # Execute safe SELECT query
            response = builder.execute_safe_query(
                generated_sql="SELECT * FROM users",
                temp_file_path=tmp_path,
                question="Show all users",
                filename="test.db",
                content=b"content",
                start_time=time.time(),
                schema_for_analysis={"tables": {"users": [{"column_name": "id"}, {"column_name": "name"}]}}
            )
            
            # Should execute successfully
            assert response.success is True
            assert response.data is not None
            assert "results" in response.data
            assert "row_count" in response.data
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_validation_error_workflow(self):
        """Test complete validation error handling workflow."""
        builder = SQLiteResponseBuilder()
        
        question = "Show me invalid columns"
        generated_sql = "SELECT invalid_column FROM users"
        filename = "test.db"
        content = b"content"
        execution_time = 10.0
        validation_error = "Column 'invalid_column' not found"
        suggestions = {"users": ["id", "name", "email"]}
        
        # Build validation error response
        error_message = builder._build_validation_error_message(validation_error, suggestions)
        response = builder._build_validation_error_response(
            question, generated_sql, filename, content, execution_time, error_message, validation_error, suggestions
        )
        
        # Should build error response
        assert response.success is False
        assert response.data is not None
        assert response.data.get("validation_error") is True
        assert "error_message" in response.data

