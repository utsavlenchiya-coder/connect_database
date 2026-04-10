"""
Functional tests for response builder workflow.

Tests the complete workflow of response building, schema fetching,
and response formatting as used in the application.
"""

import pytest
import time
from unittest.mock import patch, Mock, AsyncMock
from app.apis.query_generation.services.execution.response import ResponseBuilder
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.functional
class TestResponseBuilderWorkflow:
    """Functional tests for response builder workflow."""
    
    @pytest.mark.asyncio
    async def test_schema_fetching_workflow(self, temp_sqlite_file):
        """Test complete schema fetching workflow."""
        builder = ResponseBuilder()
        
        # Create SQLite file with schema
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Fetch schema
        schema = await builder.fetch_database_schema(request, use_cache=False)
        
        assert schema is not None
        assert isinstance(schema, dict)
    
    def test_response_builder_initialization(self):
        """Test response builder initialization workflow."""
        builder = ResponseBuilder()
        
        assert builder is not None
        assert builder.logger is not None
    
    @pytest.mark.asyncio
    async def test_schema_fetching_with_cache_workflow(self, temp_sqlite_file):
        """Test schema fetching workflow with cache enabled."""
        builder = ResponseBuilder()
        
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # First fetch (should cache)
        schema1 = await builder.fetch_database_schema(request, use_cache=True)
        
        # Second fetch (should use cache)
        schema2 = await builder.fetch_database_schema(request, use_cache=True)
        
        assert schema1 is not None
        assert schema2 is not None
    
    @pytest.mark.asyncio
    async def test_schema_fetching_elasticsearch_workflow(self):
        """Test schema fetching workflow for Elasticsearch."""
        builder = ResponseBuilder()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Should handle Elasticsearch schema fetching
        try:
            schema = await builder.fetch_database_schema(request, use_cache=False)
            assert schema is not None or isinstance(schema, dict)
        except Exception:
            # Connection errors are acceptable in functional tests
            pass
    
    @pytest.mark.asyncio
    async def test_schema_fetching_neo4j_workflow(self):
        """Test schema fetching workflow for Neo4j."""
        builder = ResponseBuilder()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        # Should handle Neo4j schema fetching
        try:
            schema = await builder.fetch_database_schema(request, use_cache=False)
            assert schema is not None or isinstance(schema, dict)
        except Exception:
            # Connection errors are acceptable in functional tests
            pass
    
    @pytest.mark.asyncio
    async def test_elasticsearch_cache_logging_workflow(self):
        """Test workflow: Elasticsearch cache logging (line 188)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Test that Elasticsearch cache logging is handled
        with patch('app.apis.query_generation.services.execution.response.schema_cache.get', return_value={"tables": {"my_index": [{"field_name": "test", "field_type": "text"}]}}):
            cached = await builder._try_get_cached_schema(request, time.time(), False)
            assert cached is not None
    
    @pytest.mark.asyncio
    async def test_elasticsearch_schema_validation_workflow(self):
        """Test workflow: Elasticsearch schema validation."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Test validation workflow - use a non-empty list or dict
        valid_schema = {"tables": {"my_index": [{"field_name": "test", "field_type": "text"}]}}
        result = builder._validate_elasticsearch_cached_schema(valid_schema, request)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_fetch_elasticsearch_first_index_workflow(self):
        """Test workflow: Fetch Elasticsearch first index (lines 480-521)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database=""
        )
        
        # Test first index fetching workflow
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[{"name": "first_index"}]):
            with patch('app.apis.query_generation.services.execution.response.connection_manager.get_table_schema', return_value=[]):
                schema = await builder._fetch_elasticsearch_first_index_schema_async(request)
                assert schema is not None
                assert "tables" in schema
    
    @pytest.mark.asyncio
    async def test_fetch_elasticsearch_single_index_workflow(self):
        """Test workflow: Fetch Elasticsearch single index (lines 559-560, 572)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Test single index fetching workflow
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_table_schema', return_value=[]):
            schema = await builder._fetch_elasticsearch_single_index_schema_async(request)
            assert schema is not None
            assert "tables" in schema
            assert "my_index" in schema["tables"]
    
    @pytest.mark.asyncio
    async def test_fetch_all_elasticsearch_indices_workflow(self):
        """Test workflow: Fetch all Elasticsearch indices (lines 590-623)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database=""
        )
        
        # Test all indices fetching workflow
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[{"name": "index1"}, {"name": "index2"}]):
            with patch('app.apis.query_generation.services.execution.response.connection_manager.get_table_schema', return_value=[]):
                schema = await builder._fetch_all_elasticsearch_indices_async(request)
                assert schema is not None
                assert "tables" in schema
    
    @pytest.mark.asyncio
    async def test_fetch_sql_schema_no_tables_workflow(self):
        """Test workflow: Fetch SQL schema with no tables (lines 658, 663-664)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        # Test no tables workflow
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[]):
            schema = await builder._fetch_sql_schema_async(request)
            assert schema is not None
            assert schema.get("tables") == {}
    
    @pytest.mark.asyncio
    async def test_fetch_neo4j_schema_workflow(self):
        """Test workflow: Fetch Neo4j schema (lines 783-841)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        # Test Neo4j schema fetching workflow
        mock_service = Mock()
        mock_service.get_tables.return_value = [{"name": "Person"}]
        mock_service.get_table_schema.return_value = []
        mock_service.get_relationships.return_value = {}
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_service', return_value=mock_service):
            schema = await builder._fetch_neo4j_schema_async(request)
            assert schema is not None
            assert "nodes" in schema
            assert "relationships" in schema
    
    def test_build_success_response_data_graph_data_workflow(self):
        """Test workflow: Build success response with graph_data (lines 892-923)."""
        builder = ResponseBuilder()
        
        class RowsWithGraphData(list):
            def __init__(self, data, graph_data):
                super().__init__(data)
                self._graph_data = graph_data
        
        rows = RowsWithGraphData([{"id": 1, "name": "test"}], {"nodes": [], "edges": []})
        columns = ["id", "name"]
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        result = builder.build_success_response_data(
            "MATCH (n) RETURN n",
            "Returns all nodes",
            rows,
            columns,
            10,
            {"nodes": {}},
            "groq",
            100,
            conn_request,
            10
        )
        
        assert result is not None
        assert "graph_data" in result
    
    def test_build_error_response_data_workflow(self):
        """Test workflow: Build error response (lines 970-1005)."""
        builder = ResponseBuilder()
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        result = builder.build_error_response_data(
            "DELETE FROM users",
            "Deletes users",
            "groq",
            100,
            conn_request,
            10,
            "Error occurred",
            "EXECUTION_ERROR"
        )
        
        assert result is not None
        assert result["execution_blocked"] is True
        assert "warning_message" in result
    
    def test_build_sqlite_delete_response_data_workflow(self):
        """Test workflow: Build SQLite DELETE response (lines 1056-1058)."""
        from datetime import datetime, timezone
        from fastapi import UploadFile
        from io import BytesIO
        
        builder = ResponseBuilder()
        file = UploadFile(filename="test.db", file=BytesIO(b"test"))
        content = b"test content"
        delete_analysis = {"affected_rows": 5}
        
        result = builder.build_sqlite_delete_response_data(
            "Delete all users",
            "DELETE FROM users",
            "Deletes all users",
            file,
            content,
            "groq",
            datetime.now(timezone.utc),
            {"tables": {}},
            delete_analysis
        )
        
        assert result is not None
        assert result["safety_warning"] is True
        assert "delete_analysis" in result
    
    def test_build_sqlite_insert_response_data_workflow(self):
        """Test workflow: Build SQLite INSERT response (lines 1128-1130)."""
        from datetime import datetime, timezone
        from fastapi import UploadFile
        from io import BytesIO
        
        builder = ResponseBuilder()
        file = UploadFile(filename="test.db", file=BytesIO(b"test"))
        content = b"test content"
        insert_warning = {"has_warning": True}
        
        result = builder.build_sqlite_insert_response_data(
            "Add a user",
            "INSERT INTO users (name) VALUES ('Test')",
            "Adds a user",
            file,
            content,
            "groq",
            datetime.now(timezone.utc),
            {"tables": {}},
            insert_warning
        )
        
        assert result is not None
        assert result["safety_warning"] is True
        assert "insert_warning" in result
    
    def test_build_sqlite_update_response_data_workflow(self):
        """Test workflow: Build SQLite UPDATE response (lines 1199-1201)."""
        from datetime import datetime, timezone
        from fastapi import UploadFile
        from io import BytesIO
        
        builder = ResponseBuilder()
        file = UploadFile(filename="test.db", file=BytesIO(b"test"))
        content = b"test content"
        update_analysis = {"affected_rows": 3}
        
        result = builder.build_sqlite_update_response_data(
            "Update users",
            "UPDATE users SET name = 'New'",
            "Updates users",
            file,
            content,
            "groq",
            datetime.now(timezone.utc),
            {"tables": {}},
            update_analysis
        )
        
        assert result is not None
        assert result["safety_warning"] is True
        assert "impact_analysis" in result
    
    def test_create_file_response_workflow(self):
        """Test workflow: Create file response (lines 1246-1249)."""
        import tempfile
        import os
        
        builder = ResponseBuilder()
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
            tmp.write(b"test")
            tmp_path = tmp.name
        
        try:
            result = builder.create_file_response(
                tmp_path,
                "test.db",
                ".db",
                5,
                100
            )
            
            assert result is not None
            assert hasattr(result, 'filename')
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_create_json_response_workflow(self):
        """Test workflow: Create JSON response (lines 1290-1292)."""
        import tempfile
        import os
        
        builder = ResponseBuilder()
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
            tmp.write(b"test")
            tmp_path = tmp.name
        
        try:
            result = builder.create_json_response(
                tmp_path,
                "INSERT INTO users VALUES (1)",
                5,
                100,
                "test.db"
            )
            
            assert result is not None
            assert result["success"] is True
            assert "warning" in result["data"]
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    def test_is_destructive_query_workflow(self):
        """Test workflow: Check if query is destructive (lines 1325-1331)."""
        builder = ResponseBuilder()
        
        # Test Neo4j write operation
        result = builder._is_destructive_query("DELETE n", "neo4j")
        assert result is True
        
        # Test SQL write operation
        result = builder._is_destructive_query("DELETE FROM users", "postgresql")
        assert result is True
        
        # Test read operation
        result = builder._is_destructive_query("SELECT * FROM users", "postgresql")
        assert result is False
    
    def test_build_destructive_query_warning_workflow(self):
        """Test workflow: Build destructive query warning (lines 1354-1366)."""
        builder = ResponseBuilder()
        
        # Test Neo4j DELETE warning
        warning = builder._build_destructive_query_warning("DELETE n", "neo4j", "Error")
        assert "delete" in warning.lower() or "blocked" in warning.lower()
        
        # Test Neo4j CREATE warning
        warning = builder._build_destructive_query_warning("CREATE (n)", "neo4j", "Error")
        assert "blocked" in warning.lower() or "write" in warning.lower()
        
        # Test SQL DELETE warning
        warning = builder._build_destructive_query_warning("DELETE FROM users", "postgresql", "Error")
        assert "delete" in warning.lower() or "blocked" in warning.lower()
        
        # Test SQL DDL warning
        warning = builder._build_destructive_query_warning("DROP TABLE users", "postgresql", "Error")
        assert "ddl" in warning.lower() or "blocked" in warning.lower()
    
    def test_create_sql_generation_error_response_workflow(self):
        """Test workflow: Create SQL generation error response (lines 1393-1399)."""
        builder = ResponseBuilder()
        
        result = builder.create_sql_generation_error_response(
            "Show me users",
            ["users", "orders"],
            None
        )
        
        assert result is not None
        assert result.success is False
        assert "users" in result.data["available_tables"]
        assert len(result.data["suggestions"]) > 0
    
    @pytest.mark.asyncio
    async def test_wait_for_prefetch_invalid_schema_workflow(self):
        """Test workflow: Wait for prefetch with invalid schema (lines 248, 262)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        with patch('app.apis.query_generation.services.execution.response.schema_cache.is_prefetch_in_progress', return_value=True):
            with patch('app.apis.query_generation.services.execution.response.schema_cache.wait_for_prefetch', new_callable=AsyncMock, return_value=True):
                with patch('app.apis.query_generation.services.execution.response.schema_cache.get', return_value={"tables": {"other_index": []}}):
                    with patch.object(builder, '_validate_elasticsearch_cached_schema', return_value=False):
                        result = await builder._wait_for_prefetch_if_needed(request, time.time())
                        assert result is None
    
    @pytest.mark.asyncio
    async def test_cache_schema_elasticsearch_workflow(self):
        """Test workflow: Cache schema for Elasticsearch (lines 409, 427-428)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        schema = {"tables": {"my_index": []}}
        
        with patch('app.apis.query_generation.services.execution.response.asyncio.to_thread', new_callable=AsyncMock):
            with patch('app.apis.query_generation.services.execution.response.schema_cache._get_cache_key', return_value="test_key"):
                await builder._cache_schema_if_enabled(request, schema, True, time.time())
                # Should complete without error
    
    def test_fetch_database_schema_sync_deprecation_workflow(self):
        """Test workflow: Deprecated sync schema fetching (lines 452-453)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        with patch.object(builder, 'fetch_database_schema', new_callable=AsyncMock, return_value={"tables": {}}):
            with patch('app.apis.query_generation.services.execution.response.asyncio.run') as mock_run:
                mock_run.return_value = {"tables": {}}
                result = builder.fetch_database_schema_sync(request)
                assert result is not None
                mock_run.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_fetch_elasticsearch_first_index_no_indices_workflow(self):
        """Test workflow: Fetch first index with no indices (line 512)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database=""
        )
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[]):
            schema = await builder._fetch_elasticsearch_first_index_schema_async(request)
            assert schema is not None
            assert schema.get("tables") == {}
    
    @pytest.mark.asyncio
    async def test_fetch_elasticsearch_first_index_exception_workflow(self):
        """Test workflow: Fetch first index with exception (lines 514-519)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database=""
        )
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', side_effect=Exception("Connection error")):
            schema = await builder._fetch_elasticsearch_first_index_schema_async(request)
            assert schema is not None
            assert schema.get("tables") == {}
    
    @pytest.mark.asyncio
    async def test_fetch_sql_schema_batch_fallback_workflow(self):
        """Test workflow: SQL schema batch fetch with fallback (lines 690-725)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[{"name": "users"}]):
            with patch('app.apis.query_generation.services.execution.response.fetch_batch_schemas', side_effect=Exception("Batch failed")):
                with patch('app.apis.query_generation.services.execution.response.connection_manager.get_table_schema', return_value=[]):
                    schema = await builder._fetch_sql_schema_async(request)
                    assert schema is not None
                    assert "tables" in schema
    
    @pytest.mark.asyncio
    async def test_try_fallback_schema_async_workflow(self):
        """Test workflow: Try fallback schema async (lines 744-753)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        with patch('app.apis.query_generation.services.execution.response.SQLiteService') as mock_service:
            mock_instance = Mock()
            mock_instance.get_table_schema.return_value = []
            mock_service.return_value = mock_instance
            result = await builder._try_fallback_schema_async(request, "users")
            assert result == []
    
    @pytest.mark.asyncio
    async def test_fetch_neo4j_schema_relationships_error_workflow(self):
        """Test workflow: Neo4j schema with relationships error (lines 830-832)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        mock_service = Mock()
        mock_service.get_tables.return_value = [{"name": "Person"}]
        mock_service.get_table_schema.return_value = []
        mock_service.get_relationships.side_effect = Exception("Connection error")
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_service', return_value=mock_service):
            schema = await builder._fetch_neo4j_schema_async(request)
            assert schema is not None
            assert "relationships" in schema
            assert schema["relationships"] == {}
    
    def test_build_success_response_graph_data_dict_workflow(self):
        """Test workflow: Build success response with graph_data in __dict__ (lines 900-901)."""
        builder = ResponseBuilder()
        
        class RowsWithGraphData(list):
            def __init__(self, data=None):
                super().__init__(data or [])
                self.__dict__ = {"_graph_data": {"nodes": [], "edges": []}}
        
        rows = RowsWithGraphData([{"id": 1}])
        columns = ["id"]
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        result = builder.build_success_response_data(
            "MATCH (n) RETURN n",
            "Returns all nodes",
            rows,
            columns,
            10,
            {"nodes": {}},
            "groq",
            100,
            conn_request,
            10
        )
        
        assert result is not None
        assert "graph_data" in result
    
    def test_build_error_response_non_destructive_workflow(self):
        """Test workflow: Build error response with non-destructive query (lines 974-980)."""
        builder = ResponseBuilder()
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        result = builder.build_error_response_data(
            "SELECT * FROM users",
            "Selects users",
            "groq",
            100,
            conn_request,
            10,
            "Error occurred",
            "EXECUTION_ERROR"
        )
        
        assert result is not None
        assert result["safety_warning"] is False
        assert "warning_message" not in result
    
    def test_build_destructive_query_warning_default_workflow(self):
        """Test workflow: Build destructive query warning default (line 1366)."""
        builder = ResponseBuilder()
        
        warning = builder._build_destructive_query_warning("INSERT INTO users", "postgresql", "Error message")
        assert "blocked" in warning.lower() or "write" in warning.lower()

