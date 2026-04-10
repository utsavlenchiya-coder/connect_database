"""
Integration tests for SQLite response builder service.

Tests integration with validators, safety analyzers, and schema cache.
Following guidelines: Integration tests written SECOND.
"""

import pytest
import sqlite3
import tempfile
import os
from unittest.mock import Mock, patch, AsyncMock
from app.apis.connection.services.sqlite.response_builder import SQLiteResponseBuilder
from app.apis.connection.services.sqlite.validator import SQLiteQueryValidator
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
class TestSQLiteResponseBuilderIntegration:
    """Integration tests for SQLite response builder service."""
    
    @pytest.mark.asyncio
    async def test_response_builder_integration_with_schema_cache(self):
        """Test integration with schema cache."""
        builder = SQLiteResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mock cache hit
        with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
            mock_cache.get.return_value = {"tables": {"users": []}}
            
            schema = await builder.get_schema_cached(request)
            
            # Should use cache
            assert schema is not None
            assert "tables" in schema
            mock_cache.get.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_response_builder_integration_with_schema_fetcher(self):
        """Test integration with schema fetcher on cache miss."""
        builder = SQLiteResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/tmp/test.db"
        )
        
        # Mock cache miss and fetch
        with patch('app.apis.connection.services.sqlite.response_builder.schema_cache') as mock_cache:
            mock_cache.get.return_value = None
            with patch('app.apis.connection.services.sqlite.response_builder.response_builder.fetch_database_schema', new_callable=AsyncMock) as mock_fetch:
                mock_fetch.return_value = {"tables": {"users": []}}
                
                schema = await builder.get_schema_cached(request)
                
                # Should fetch schema
                assert schema is not None
                mock_fetch.assert_called_once()
    
    def test_response_builder_integration_with_validator(self):
        """Test integration with SQLiteQueryValidator."""
        validator = SQLiteQueryValidator()
        builder = SQLiteResponseBuilder(validator=validator)
        
        # Create SQLite file
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp_file:
            tmp_path = tmp_file.name
            conn = sqlite3.connect(tmp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
        
        try:
            import time
            schema = {"tables": {"users": [{"column_name": "id"}, {"column_name": "name"}]}}
            
            # Execute query with validation
            response = builder.execute_safe_query(
                generated_sql="SELECT id, name FROM users",
                temp_file_path=tmp_path,
                question="Show users",
                filename="test.db",
                content=b"content",
                start_time=time.time(),
                schema_for_analysis=schema
            )
            
            # Should integrate with validator
            assert response is not None
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_response_builder_integration_with_safety_analyzer_delete(self):
        """Test integration with safety analyzer for DELETE queries."""
        builder = SQLiteResponseBuilder()
        
        # Mock safety analyzer - patch at the import location
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            mock_analyzer.analyze_delete_impact.return_value = {
                "target_table": "users",
                "estimated_rows": 5
            }
            
            question = "Delete users"
            generated_sql = "DELETE FROM users WHERE id > 10"
            query_upper = "DELETE FROM users WHERE id > 10"
            request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
            schema = {"tables": {"users": []}}
            import time
            
            # Handle unsafe query
            response = builder.handle_unsafe_query(
                query_upper, generated_sql, question, request, schema,
                "test.db", b"content", time.time()
            )
            
            # Should integrate with safety analyzer
            assert response is not None
            assert response.success is True
            mock_analyzer.analyze_delete_impact.assert_called_once()
    
    def test_response_builder_integration_with_safety_analyzer_insert(self):
        """Test integration with safety analyzer for INSERT queries."""
        builder = SQLiteResponseBuilder()
        
        # Mock safety analyzer and insert validator - patch at the import location
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            # Patch generate_insert_warning at the location where response_builder imports it
            with patch('app.apis.connection.services.sqlite.response_builder.generate_insert_warning', new=Mock(return_value={"all_columns": ["id", "name"]})):
                mock_analyzer.analyze_insert_impact.return_value = {
                    "target_table": "users",
                    "related_tables": []
                }
                
                question = "Add user"
                generated_sql = "INSERT INTO users (name) VALUES ('Test')"
                query_upper = "INSERT INTO users (name) VALUES ('Test')"
                request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
                schema = {"tables": {"users": []}}
                import time
                
                # Handle unsafe query
                response = builder.handle_unsafe_query(
                    query_upper, generated_sql, question, request, schema,
                    "test.db", b"content", time.time()
                )
                
                # Should integrate with safety analyzer
                assert response is not None
                assert response.success is True
                mock_analyzer.analyze_insert_impact.assert_called_once()
    
    def test_response_builder_integration_with_safety_analyzer_update(self):
        """Test integration with safety analyzer for UPDATE queries."""
        builder = SQLiteResponseBuilder()
        
        # Mock safety analyzer - patch at the import location
        with patch('app.apis.query_generation.services.safety.impact.query_impact_analyzer') as mock_analyzer:
            mock_analyzer.analyze_update_impact.return_value = {
                "target_table": "users",
                "estimated_rows": 3
            }
            
            question = "Update users"
            generated_sql = "UPDATE users SET status = 'active' WHERE id > 5"
            query_upper = "UPDATE users SET status = 'active' WHERE id > 5"
            request = DatabaseConnectionRequest(database_type=DatabaseType.SQLITE, host="/tmp/test.db")
            schema = {"tables": {"users": []}}
            import time
            
            # Handle unsafe query
            response = builder.handle_unsafe_query(
                query_upper, generated_sql, question, request, schema,
                "test.db", b"content", time.time()
            )
            
            # Should integrate with safety analyzer
            assert response is not None
            assert response.success is True
            mock_analyzer.analyze_update_impact.assert_called_once()

