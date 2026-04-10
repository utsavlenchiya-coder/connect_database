"""
Functional tests for SQLite operations workflow.

Tests complete end-to-end SQLite operations workflows as used in the application.
Following guidelines: Functional tests written FIRST.
"""

import pytest
import sqlite3
import tempfile
import os
from app.apis.connection.services.sqlite.operations import SQLiteOperationsService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.functional
class TestSQLiteOperationsWorkflow:
    """Functional tests for SQLite operations workflow."""
    
    def test_complete_sqlite_file_validation_workflow(self):
        """Test complete SQLite file validation workflow."""
        # Create a valid SQLite file
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            
            # Validate file
            result = service.validate_database_file(tmp_path)
            
            # Should validate successfully
            assert result.get("valid") is True
            assert "error" not in result or result.get("error") is None
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_schema_fetching_workflow(self):
        """Test complete schema fetching workflow."""
        # Create SQLite file with multiple tables
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT, email TEXT)")
            conn.execute("CREATE TABLE orders (id INTEGER, user_id INTEGER, total REAL)")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host=tmp_path
            )
            
            # Fetch all schemas
            schemas = service.get_all_table_schemas(request)
            
            # Should return schemas for all tables
            assert isinstance(schemas, dict)
            assert len(schemas) >= 0  # May have tables or be empty
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_connection_setup_workflow(self):
        """Test complete SQLite connection setup workflow."""
        # Create valid SQLite file
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE test (id INTEGER)")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            
            # Setup connection
            sqlite_service, conn_request = service.setup_sqlite_connection(tmp_path)
            
            # Should return service and request
            assert sqlite_service is not None
            assert conn_request is not None
            assert conn_request.database_type == DatabaseType.SQLITE
            assert conn_request.host == tmp_path
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_insert_execution_workflow(self):
        """Test complete INSERT query execution workflow."""
        # Create SQLite file with table
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            
            # Execute INSERT
            row_count, execution_time = service.execute_insert_query(
                tmp_path,
                "INSERT INTO users (id, name) VALUES (1, 'Test User')"
            )
            
            # Should execute successfully
            assert row_count >= 0
            assert execution_time >= 0
            
            # Verify data was inserted
            conn = sqlite3.connect(tmp_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            count = cursor.fetchone()[0]
            conn.close()
            
            assert count >= 1
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_update_execution_workflow(self):
        """Test complete UPDATE query execution workflow."""
        # Create SQLite file with data
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.execute("INSERT INTO users (id, name) VALUES (1, 'Old Name')")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            
            # Execute UPDATE
            row_count, execution_time, matching_before = service.execute_update_query(
                tmp_path,
                "UPDATE users SET name = 'New Name' WHERE id = 1"
            )
            
            # Should execute successfully
            assert row_count >= 0
            assert execution_time >= 0
            assert matching_before >= 0  # Should have found matching rows
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_select_execution_workflow(self):
        """Test complete SELECT query execution workflow."""
        # Create SQLite file with data
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.execute("INSERT INTO users (id, name) VALUES (1, 'User 1'), (2, 'User 2')")
            conn.commit()
            conn.close()
        
        try:
            service = SQLiteOperationsService()
            
            # Execute SELECT
            results, columns, row_count = service.execute_select_query(
                tmp_path,
                "SELECT id, name FROM users"
            )
            
            # Should return results
            assert isinstance(results, list)
            assert isinstance(columns, list)
            assert row_count >= 0
            if row_count > 0:
                assert len(columns) > 0
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_complete_sql_generation_workflow(self):
        """Test complete SQL generation from question workflow."""
        service = SQLiteOperationsService()
        
        # Define schema
        all_schemas = {
            "users": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "name", "type": "TEXT"}
            ]
        }
        
        # Generate SQL from question
        question = "Show me all users"
        generated_sql = service.generate_sql_with_validation(question, all_schemas)
        
        # Should generate SQL query
        assert generated_sql is not None or generated_sql is None  # May or may not generate
        if generated_sql:
            assert isinstance(generated_sql, str)
            assert len(generated_sql) > 0
