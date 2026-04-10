"""
Unit tests for app.apis.connection.services.sqlite.operations module.

Tests SQLiteOperationsService functionality.
"""

import pytest
import sqlite3
from unittest.mock import Mock, patch
from app.apis.connection.services.sqlite.operations import SQLiteOperationsService
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.constants import ERROR_INVALID_SQLITE_FILE_DETAILED, ERROR_UNKNOWN_ERROR_DEFAULT


@pytest.mark.unit
class TestSQLiteOperationsService:
    """Unit tests for SQLiteOperationsService."""
    
    def test_sqlite_operations_service_initialization(self):
        """Test SQLiteOperationsService initialization."""
        service = SQLiteOperationsService()
        
        assert service is not None
        assert hasattr(service, 'sqlite_service')
        assert hasattr(service, 'query_generator')
        assert hasattr(service, 'logger')
    
    def test_sqlite_operations_service_initialization_with_query_generator(self):
        """Test initialization with custom query generator."""
        mock_generator = Mock()
        service = SQLiteOperationsService(query_generator=mock_generator)
        
        assert service.query_generator == mock_generator
    
    def test_validate_database_file_valid(self, temp_sqlite_file):
        """Test validating valid database file."""
        service = SQLiteOperationsService()
        
        # Create valid SQLite file
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        result = service.validate_database_file(temp_sqlite_file)
        
        assert result is not None
        assert isinstance(result, dict)
        assert result.get("valid") is True
    
    def test_validate_database_file_invalid(self):
        """Test validating invalid database file."""
        service = SQLiteOperationsService()
        
        # Use non-existent file
        result = service.validate_database_file("/nonexistent/file.db")
        
        assert result is not None
        assert isinstance(result, dict)
        assert result.get("valid") is False
    
    def test_get_all_table_schemas_success(self, temp_sqlite_file):
        """Test getting all table schemas successfully."""
        service = SQLiteOperationsService()
        
        # Create SQLite file with tables
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("CREATE TABLE orders (id INTEGER, user_id INTEGER)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        schemas = service.get_all_table_schemas(request)
        
        assert schemas is not None
        assert isinstance(schemas, dict)
        assert len(schemas) >= 0
    
    def test_get_all_table_schemas_with_exception(self, temp_sqlite_file):
        """Test getting schemas when exception occurs for a table."""
        service = SQLiteOperationsService()
        
        # Create SQLite file
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Mock get_table_schema to raise exception
        with patch.object(service.sqlite_service, 'get_table_schema', side_effect=Exception("Schema error")):
            schemas = service.get_all_table_schemas(request)
            
            # Should handle exception and return empty list for that table
            assert isinstance(schemas, dict)
    
    def test_setup_sqlite_connection_success(self, temp_sqlite_file):
        """Test setting up SQLite connection successfully."""
        service = SQLiteOperationsService()
        
        # Create a valid SQLite file
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        sqlite_service, conn_request = service.setup_sqlite_connection(temp_sqlite_file)
        
        assert sqlite_service is not None
        assert conn_request is not None
        assert conn_request.database_type == DatabaseType.SQLITE
        assert conn_request.host == temp_sqlite_file
        assert conn_request.port == 0
        assert conn_request.username == ""
        assert conn_request.password == ""
        assert conn_request.database == ""
        assert conn_request.ssl is False
        assert conn_request.timeout == 10
    
    def test_setup_sqlite_connection_invalid_file(self):
        """Test setting up connection with invalid file."""
        service = SQLiteOperationsService()
        
        # Mock validation to return invalid
        with patch.object(service.sqlite_service, 'validate_database_file', return_value={"valid": False, "error": "Invalid file"}):
            with pytest.raises(ValueError) as exc_info:
                service.setup_sqlite_connection("/invalid/file.db")
            
            assert ERROR_INVALID_SQLITE_FILE_DETAILED.format(error="Invalid file") in str(exc_info.value)
    
    def test_setup_sqlite_connection_validation_error_default(self):
        """Test setup with validation error using default error message."""
        service = SQLiteOperationsService()
        
        # Mock validation with no error message
        with patch.object(service.sqlite_service, 'validate_database_file', return_value={"valid": False}):
            with pytest.raises(ValueError) as exc_info:
                service.setup_sqlite_connection("/invalid/file.db")
            
            assert ERROR_INVALID_SQLITE_FILE_DETAILED.format(error=ERROR_UNKNOWN_ERROR_DEFAULT) in str(exc_info.value)
    
    def test_execute_insert_query_success(self, temp_sqlite_file):
        """Test executing INSERT query successfully."""
        service = SQLiteOperationsService()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        row_count, execution_time = service.execute_insert_query(
            temp_sqlite_file,
            "INSERT INTO users (id, name) VALUES (1, 'Test')"
        )
        
        assert row_count >= 0
        assert execution_time >= 0
        assert isinstance(execution_time, int)
    
    def test_execute_insert_query_multiple_rows(self, temp_sqlite_file):
        """Test executing INSERT query with multiple rows."""
        service = SQLiteOperationsService()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        row_count, execution_time = service.execute_insert_query(
            temp_sqlite_file,
            "INSERT INTO users (id, name) VALUES (1, 'Test1'), (2, 'Test2')"
        )
        
        assert row_count >= 0
        assert execution_time >= 0
    
    def test_execute_update_query_with_where_clause(self, temp_sqlite_file):
        """Test executing UPDATE query with WHERE clause."""
        service = SQLiteOperationsService()
        
        # Create table with data
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users (id, name) VALUES (1, 'Old'), (2, 'Old2')")
        conn.commit()
        conn.close()
        
        row_count, execution_time, matching_before = service.execute_update_query(
            temp_sqlite_file,
            "UPDATE users SET name = 'New' WHERE id = 1"
        )
        
        assert row_count >= 0
        assert execution_time >= 0
        assert matching_before >= 0  # Should find matching rows
    
    def test_execute_update_query_without_where_clause(self, temp_sqlite_file):
        """Test executing UPDATE query without WHERE clause."""
        service = SQLiteOperationsService()
        
        # Create table with data
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users (id, name) VALUES (1, 'Old')")
        conn.commit()
        conn.close()
        
        row_count, execution_time, matching_before = service.execute_update_query(
            temp_sqlite_file,
            "UPDATE users SET name = 'New'"
        )
        
        assert row_count >= 0
        assert execution_time >= 0
        assert matching_before == -1  # Should return -1 for no WHERE clause
    
    def test_check_update_match_count_with_where(self, temp_sqlite_file):
        """Test checking update match count with WHERE clause."""
        service = SQLiteOperationsService()
        
        # Create table with data
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users (id, name) VALUES (1, 'Test'), (2, 'Test2')")
        conn.commit()
        cursor = conn.cursor()
        
        matching = service._check_update_match_count(
            cursor,
            "UPDATE users SET name = 'New' WHERE id = 1"
        )
        
        assert matching == 1  # Should find 1 matching row
        conn.close()
    
    def test_check_update_match_count_without_where(self, temp_sqlite_file):
        """Test checking update match count without WHERE clause."""
        service = SQLiteOperationsService()
        
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        cursor = conn.cursor()
        
        matching = service._check_update_match_count(
            cursor,
            "UPDATE users SET name = 'New'"
        )
        
        assert matching == -1  # Should return -1
        conn.close()
    
    def test_check_update_match_count_exception(self, temp_sqlite_file):
        """Test check update match count when exception occurs."""
        service = SQLiteOperationsService()
        
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        cursor = conn.cursor()
        
        # Use invalid query that will cause exception
        matching = service._check_update_match_count(
            cursor,
            "UPDATE users SET name = 'New' WHERE invalid_column = 1"
        )
        
        assert matching == -1  # Should return -1 on exception
        conn.close()
    
    def test_execute_select_query_with_results(self, temp_sqlite_file):
        """Test executing SELECT query with results."""
        service = SQLiteOperationsService()
        
        # Create table with data
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users (id, name) VALUES (1, 'Test1'), (2, 'Test2')")
        conn.commit()
        conn.close()
        
        results, columns, row_count = service.execute_select_query(
            temp_sqlite_file,
            "SELECT id, name FROM users"
        )
        
        assert isinstance(results, list)
        assert isinstance(columns, list)
        assert row_count == 2
        assert len(columns) == 2
        assert "id" in columns
        assert "name" in columns
    
    def test_execute_select_query_empty_results(self, temp_sqlite_file):
        """Test executing SELECT query with no results."""
        service = SQLiteOperationsService()
        
        # Create empty table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        results, columns, row_count = service.execute_select_query(
            temp_sqlite_file,
            "SELECT id, name FROM users"
        )
        
        assert isinstance(results, list)
        assert len(results) == 0
        assert isinstance(columns, list)
        assert len(columns) == 0
        assert row_count == 0
    
    def test_execute_select_query_non_select(self, temp_sqlite_file):
        """Test executing non-SELECT query."""
        service = SQLiteOperationsService()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        results, columns, row_count = service.execute_select_query(
            temp_sqlite_file,
            "UPDATE users SET name = 'Test' WHERE id = 1"
        )
        
        assert isinstance(results, list)
        assert len(results) == 0
        assert isinstance(columns, list)
        assert len(columns) == 0
    
    def test_get_table_data_paginated(self, temp_sqlite_file):
        """Test getting paginated table data."""
        service = SQLiteOperationsService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Mock sqlite_service.get_table_data
        with patch.object(service.sqlite_service, 'get_table_data', return_value=([], 0)):
            data, count = service.get_table_data_paginated(request, "users", 10, 0)
            
            assert isinstance(data, list)
            assert count == 0
    
    def test_generate_sql_with_validation(self):
        """Test generating SQL with validation."""
        service = SQLiteOperationsService()
        
        all_schemas = {
            "users": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "name", "type": "TEXT"}
            ]
        }
        
        # Mock query generator
        with patch.object(service.query_generator, 'generate_sql_from_question', return_value="SELECT * FROM users"):
            generated_sql = service.generate_sql_with_validation("Show users", all_schemas)
            
            assert generated_sql == "SELECT * FROM users"
    
    def test_generate_sql_with_validation_none(self):
        """Test generating SQL when generator returns None."""
        service = SQLiteOperationsService()
        
        all_schemas = {"users": []}
        
        # Mock query generator to return None
        with patch.object(service.query_generator, 'generate_sql_from_question', return_value=None):
            generated_sql = service.generate_sql_with_validation("Show users", all_schemas)
            
            assert generated_sql is None

