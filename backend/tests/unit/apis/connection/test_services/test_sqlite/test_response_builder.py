"""
Unit tests for app.apis.connection.services.sqlite.response_builder module.

Tests SQLiteResponseBuilder functionality.
"""

import pytest
import sqlite3
import tempfile
import os
import time
from unittest.mock import Mock, patch, AsyncMock
from app.apis.connection.services.sqlite.response_builder import SQLiteResponseBuilder
from app.apis.connection.services.sqlite.validator import SQLiteQueryValidator
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.constants import (
    SUCCESS_QUERY_GENERATED_BLOCKED,
    SUCCESS_QUERY_GENERATED,
    WARNING_DELETE_BLOCKED_SAFETY_TABLE,
    WARNING_INSERT_REQUIRES_MANUAL,
    WARNING_UPDATE_BLOCKED_SAFETY,
    ERROR_QUERY_VALIDATION_ERROR,
    ERROR_QUERY_EXECUTION_ERROR,
    ERROR_QUERY_EXECUTION_FAILED,
    ERROR_QUERY_VALIDATION_ERROR_FORMATTED,
    ERROR_WITH_COLUMN_SUGGESTIONS_TEMPLATE,
    LOG_CACHE_HIT_SQLITE_SCHEMA,
    LOG_CACHE_MISS_SQLITE_SCHEMA,
)


@pytest.mark.unit
class TestSQLiteResponseBuilder:
    """Unit tests for SQLiteResponseBuilder."""
    
    def test_sqlite_response_builder_initialization(self):
        """Test SQLiteResponseBuilder initialization."""
        builder = SQLiteResponseBuilder()
        
        assert builder is not None
        assert hasattr(builder, 'validator')
        assert hasattr(builder, 'logger')
        assert isinstance(builder.validator, SQLiteQueryValidator)
    
    def test_sqlite_response_builder_initialization_with_validator(self):
        """Test initialization with custom validator."""
        mock_validator = Mock()
        builder = SQLiteResponseBuilder(validator=mock_validator)
        
        assert builder.validator == mock_validator
    
    @pytest.mark.asyncio
    async def test_get_schema_cached_cache_hit(self):
        """Test getting schema from cache."""
        builder = SQLiteResponseBuilder()
        request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
        
        with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
            mock_cache.get.return_value = {"tables": {"users": []}}
            
            schema = await builder.get_schema_cached(request)
            
            assert schema is not None
            assert "tables" in schema
            mock_cache.get.assert_called_once_with(request)
    
    @pytest.mark.asyncio
    async def test_get_schema_cached_cache_miss(self):
        """Test getting schema on cache miss."""
        builder = SQLiteResponseBuilder()
        request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
        
        with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
            mock_cache.get.return_value = None
            with patch('app.apis.connection.services.sqlite.response_builder.response_builder.fetch_database_schema', new_callable=AsyncMock) as mock_fetch:
                mock_fetch.return_value = {"tables": {"users": []}}
                
                schema = await builder.get_schema_cached(request)
                
                assert schema is not None
                assert "tables" in schema
                mock_fetch.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_schema_cached_schema_without_tables_key(self):
        """Test getting schema when schema doesn't have 'tables' key."""
        builder = SQLiteResponseBuilder()
        request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
        
        with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
            mock_cache.get.return_value = None
            with patch('app.apis.connection.services.sqlite.response_builder.response_builder.fetch_database_schema', new_callable=AsyncMock) as mock_fetch:
                mock_fetch.return_value = {"users": []}  # No 'tables' key
                
                schema = await builder.get_schema_cached(request)
                
                assert schema is not None
                assert "tables" in schema
                assert schema["tables"] == {"users": []}
    
    def test_build_delete_response(self):
        """Test building DELETE response."""
        builder = SQLiteResponseBuilder()
        
        question = "Delete users"
        generated_sql = "DELETE FROM users WHERE id > 10"
        delete_analysis = {
            "target_table": "users",
            "estimated_rows": 5
        }
        filename = "test.db"
        content = b"content"
        execution_time = 100.0
        schema = {"tables": {"users": []}}
        
        response = builder.build_delete_response(
            question, generated_sql, delete_analysis, filename, content, execution_time, schema
        )
        
        assert response.success is True
        assert response.message == SUCCESS_QUERY_GENERATED_BLOCKED
        assert response.data is not None
        assert response.data["execution_blocked"] is True
        assert response.data["safety_warning"] is True
        assert response.data["delete_analysis"] == delete_analysis
        assert WARNING_DELETE_BLOCKED_SAFETY_TABLE.format(table_name="users") in response.data["warning_message"]
    
    def test_build_insert_response(self):
        """Test building INSERT response."""
        builder = SQLiteResponseBuilder()
        
        question = "Add user"
        generated_sql = "INSERT INTO users (name) VALUES ('Test')"
        insert_analysis = {
            "target_table": "users",
            "related_tables": []
        }
        filename = "test.db"
        content = b"content"
        execution_time = 50.0
        schema = {"tables": {"users": []}}
        
        response = builder.build_insert_response(
            question, generated_sql, insert_analysis, filename, content, execution_time, schema
        )
        
        assert response.success is True
        assert response.message == SUCCESS_QUERY_GENERATED
        assert response.data is not None
        assert response.data["execution_blocked"] is True
        assert response.data["safety_warning"] is True
        assert response.data["insert_warning"] == insert_analysis
        assert response.data["impact_analysis"] == insert_analysis
        assert response.data["warning_message"] == WARNING_INSERT_REQUIRES_MANUAL
    
    def test_build_update_response(self):
        """Test building UPDATE response."""
        builder = SQLiteResponseBuilder()
        
        question = "Update users"
        generated_sql = "UPDATE users SET status = 'active' WHERE id = 1"
        update_analysis = {
            "target_table": "users",
            "estimated_rows": 1
        }
        filename = "test.db"
        content = b"content"
        execution_time = 75.0
        schema = {"tables": {"users": []}}
        
        response = builder.build_update_response(
            question, generated_sql, update_analysis, filename, content, execution_time, schema
        )
        
        assert response.success is True
        assert response.data is not None
        assert response.data["execution_blocked"] is True
        assert response.data["safety_warning"] is True
        assert response.data["impact_analysis"] == update_analysis
        assert response.data["warning_message"] == WARNING_UPDATE_BLOCKED_SAFETY
    
    def test_handle_unsafe_query_delete(self):
        """Test handling DELETE unsafe query."""
        builder = SQLiteResponseBuilder()
        
        # Patch at the import location where it's actually used
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            # analyze_delete_impact is synchronous, so regular return_value (not AsyncMock)
            mock_analyzer.analyze_delete_impact.return_value = {"target_table": "users"}
            
            question = "Delete users"
            generated_sql = "DELETE FROM users WHERE id = 1"
            query_upper = "DELETE FROM users WHERE id = 1"
            request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
            schema = {"tables": {"users": []}}
            
            response = builder.handle_unsafe_query(
                query_upper, generated_sql, question, request, schema,
                "test.db", b"content", time.time()
            )
            
            assert response is not None
            assert response.success is True
            mock_analyzer.analyze_delete_impact.assert_called_once()
    
    def test_handle_unsafe_query_insert(self):
        """Test handling INSERT unsafe query."""
        builder = SQLiteResponseBuilder()
        
        # Patch at the import location - generate_insert_warning is imported at module level
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            # analyze_insert_impact is synchronous, so regular return_value
            mock_analyzer.analyze_insert_impact.return_value = {"target_table": "users"}
            
            # generate_insert_warning is async BUT not awaited in production code (bug!)
            # So it must return dict directly, not a coroutine
            # Explicitly use Mock, not AsyncMock, with spec to prevent auto-AsyncMock
            with patch('app.apis.connection.services.sqlite.response_builder.generate_insert_warning', new=Mock(return_value={"all_columns": ["id", "name"]})):
                question = "Add user"
                generated_sql = "INSERT INTO users (name) VALUES ('Test')"
                query_upper = "INSERT INTO users (name) VALUES ('Test')"
                request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
                schema = {"tables": {"users": []}}
                
                response = builder.handle_unsafe_query(
                    query_upper, generated_sql, question, request, schema,
                    "test.db", b"content", time.time()
                )
                
                assert response is not None
                assert response.success is True
                mock_analyzer.analyze_insert_impact.assert_called_once()
    
    def test_handle_unsafe_query_update(self):
        """Test handling UPDATE unsafe query."""
        builder = SQLiteResponseBuilder()
        
        # Patch at the import location where it's actually used
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            # analyze_update_impact is synchronous, so regular return_value (not AsyncMock)
            mock_analyzer.analyze_update_impact.return_value = {"target_table": "users"}
            
            question = "Update users"
            generated_sql = "UPDATE users SET status = 'active' WHERE id = 1"
            query_upper = "UPDATE users SET status = 'active' WHERE id = 1"
            request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
            schema = {"tables": {"users": []}}
            
            response = builder.handle_unsafe_query(
                query_upper, generated_sql, question, request, schema,
                "test.db", b"content", time.time()
            )
            
            assert response is not None
            assert response.success is True
            mock_analyzer.analyze_update_impact.assert_called_once()
    
    def test_handle_unsafe_query_none(self):
        """Test handling non-unsafe query."""
        builder = SQLiteResponseBuilder()
        
        question = "Show users"
        generated_sql = "SELECT * FROM users"
        query_upper = "SELECT * FROM users"
        request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
        schema = {"tables": {"users": []}}
        
        response = builder.handle_unsafe_query(
            query_upper, generated_sql, question, request, schema,
            "test.db", b"content", time.time()
        )
        
        assert response is None
    
    def test_build_validation_error_message_without_suggestions(self):
        """Test building validation error message without suggestions."""
        builder = SQLiteResponseBuilder()
        
        error_message = builder._build_validation_error_message("Column not found", None)
        
        assert ERROR_QUERY_VALIDATION_ERROR_FORMATTED.format(validation_error="Column not found") in error_message
    
    def test_build_validation_error_message_with_suggestions(self):
        """Test building validation error message with suggestions."""
        builder = SQLiteResponseBuilder()
        
        suggestions = {
            "users": ["id", "name", "email"],
            "orders": ["id", "total"]
        }
        
        error_message = builder._build_validation_error_message("Column not found", suggestions)
        
        assert ERROR_QUERY_VALIDATION_ERROR_FORMATTED.format(validation_error="Column not found") in error_message
        assert "Available columns" in error_message
        assert "users" in error_message
        assert "orders" in error_message
    
    def test_build_validation_error_message_with_empty_suggestions(self):
        """Test building validation error message with empty suggestions."""
        builder = SQLiteResponseBuilder()
        
        suggestions = {"users": []}
        
        error_message = builder._build_validation_error_message("Column not found", suggestions)
        
        assert ERROR_QUERY_VALIDATION_ERROR_FORMATTED.format(validation_error="Column not found") in error_message
    
    def test_build_validation_error_response(self):
        """Test building validation error response."""
        builder = SQLiteResponseBuilder()
        
        question = "Show invalid"
        generated_sql = "SELECT invalid FROM users"
        filename = "test.db"
        content = b"content"
        execution_time = 10.0
        error_message = "Column 'invalid' not found"
        validation_error = "Column 'invalid' not found"
        suggestions = {"users": ["id", "name"]}
        
        response = builder._build_validation_error_response(
            question, generated_sql, filename, content, execution_time, error_message, validation_error, suggestions
        )
        
        assert response.success is False
        assert response.message == "Query validation failed"
        assert response.data["validation_error"] is True
        assert response.data["error_message"] == error_message
        assert response.error_code == ERROR_QUERY_VALIDATION_ERROR
        assert response.details["validation_error"] == validation_error
        assert response.details["suggestions"] == suggestions
    
    def test_build_helpful_error_message_with_column_suggestions(self):
        """Test building helpful error message with column suggestions."""
        builder = SQLiteResponseBuilder()
        
        error_msg = "no such column: invalid_col"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}, {"column_name": "name"}]
            }
        }
        
        with patch.object(builder.validator, 'get_table_columns', return_value=["id", "name", "email"]):
            helpful_message = builder._build_helpful_error_message(error_msg, schema)
            
            assert ERROR_WITH_COLUMN_SUGGESTIONS_TEMPLATE.format(
                error_msg=error_msg,
                columns="Table 'users' has columns: id, name, email"
            ) in helpful_message
    
    def test_build_helpful_error_message_no_match(self):
        """Test building helpful error message when no column match."""
        builder = SQLiteResponseBuilder()
        
        error_msg = "Some other error"
        schema = {"tables": {"users": []}}
        
        helpful_message = builder._build_helpful_error_message(error_msg, schema)
        
        assert helpful_message == error_msg
    
    def test_build_helpful_error_message_no_schema(self):
        """Test building helpful error message without schema."""
        builder = SQLiteResponseBuilder()
        
        error_msg = "no such column: invalid_col"
        
        helpful_message = builder._build_helpful_error_message(error_msg, None)
        
        assert helpful_message == error_msg
    
    def test_execute_safe_query_success(self, temp_sqlite_file):
        """Test executing safe query successfully."""
        builder = SQLiteResponseBuilder()
        
        # Create table with data
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users (id, name) VALUES (1, 'Test')")
        conn.commit()
        conn.close()
        
        schema = {"tables": {"users": [{"column_name": "id"}, {"column_name": "name"}]}}
        
        response = builder.execute_safe_query(
            generated_sql="SELECT * FROM users",
            temp_file_path=temp_sqlite_file,
            question="Show users",
            filename="test.db",
            content=b"content",
            start_time=time.time(),
            schema_for_analysis=schema
        )
        
        assert response.success is True
        assert response.data["row_count"] == 1
        assert len(response.data["results"]) == 1
    
    def test_execute_safe_query_validation_error(self, temp_sqlite_file):
        """Test executing safe query with validation error."""
        builder = SQLiteResponseBuilder()
        
        schema = {"tables": {"users": [{"column_name": "id"}]}}
        
        # Mock validator to return validation error
        with patch.object(builder.validator, 'validate_query_against_schema', return_value=(False, "Column 'invalid' not found", {"users": ["id"]})):
            response = builder.execute_safe_query(
                generated_sql="SELECT invalid FROM users",
                temp_file_path=temp_sqlite_file,
                question="Show invalid",
                filename="test.db",
                content=b"content",
                start_time=time.time(),
                schema_for_analysis=schema
            )
            
            assert response.success is False
            assert response.data["validation_error"] is True
    
    def test_execute_safe_query_no_schema(self, temp_sqlite_file):
        """Test executing safe query without schema validation."""
        builder = SQLiteResponseBuilder()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        response = builder.execute_safe_query(
            generated_sql="SELECT * FROM users",
            temp_file_path=temp_sqlite_file,
            question="Show users",
            filename="test.db",
            content=b"content",
            start_time=time.time(),
            schema_for_analysis=None
        )
        
        assert response.success is True
    
    def test_execute_safe_query_operational_error(self, temp_sqlite_file):
        """Test executing safe query with operational error."""
        builder = SQLiteResponseBuilder()
        
        # Use a schema that doesn't include the table, so validation passes but execution fails
        # Or use None schema to skip validation
        schema = None
        
        response = builder.execute_safe_query(
            generated_sql="SELECT * FROM nonexistent",
            temp_file_path=temp_sqlite_file,
            question="Show invalid",
            filename="test.db",
            content=b"content",
            start_time=time.time(),
            schema_for_analysis=schema
        )
        
        assert response.success is False
        # The error code should be ERROR_QUERY_EXECUTION_ERROR
        assert response.error_code == ERROR_QUERY_EXECUTION_ERROR
        assert "error_message" in response.data
    
    def test_execute_safe_query_generic_exception(self, temp_sqlite_file):
        """Test executing safe query with generic exception."""
        builder = SQLiteResponseBuilder()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Mock cursor.execute to raise exception
        with patch('sqlite3.connect') as mock_connect:
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.execute.side_effect = Exception("Generic error")
            mock_conn.cursor.return_value = mock_cursor
            mock_connect.return_value = mock_conn
            
            response = builder.execute_safe_query(
                generated_sql="SELECT * FROM users",
                temp_file_path=temp_sqlite_file,
                question="Show users",
                filename="test.db",
                content=b"content",
                start_time=time.time(),
                schema_for_analysis=None
            )
            
            assert response.success is False
            assert response.error_code == ERROR_QUERY_EXECUTION_ERROR
    
    def test_execute_safe_query_non_select(self, temp_sqlite_file):
        """Test executing non-SELECT safe query."""
        builder = SQLiteResponseBuilder()
        
        # Create table
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        response = builder.execute_safe_query(
            generated_sql="UPDATE users SET name = 'Test' WHERE id = 1",
            temp_file_path=temp_sqlite_file,
            question="Update users",
            filename="test.db",
            content=b"content",
            start_time=time.time(),
            schema_for_analysis=None
        )
        
        assert response.success is True
        assert response.data["row_count"] >= 0

