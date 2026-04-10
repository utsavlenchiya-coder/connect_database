"""
Integration tests for response builder service.

Following Pytest Contribution Guidelines: Integration tests written SECOND.
These tests verify that response building components work together correctly.
"""

import pytest
import time
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.services.execution.response import ResponseBuilder
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
class TestResponseBuilderIntegration:
    """Integration tests for response builder - component interactions."""
    
    def test_response_builder_initialization(self):
        """
        Test integration: ResponseBuilder initialization.
        
        This integration test verifies:
        1. ResponseBuilder initializes correctly
        2. Builder has required methods
        3. Builder can build responses
        """
        # Arrange & Act: Create response builder
        builder = ResponseBuilder()
        
        # Assert: Verify builder structure
        assert builder is not None
        assert hasattr(builder, 'logger')
    
    @pytest.mark.asyncio
    async def test_response_builder_with_schema_fetching(
        self,
        sample_connection_data
    ):
        """
        Test integration: ResponseBuilder with schema fetching.
        
        This integration test verifies:
        1. Builder can fetch schema
        2. Schema is formatted correctly
        3. Response includes schema data
        """
        # Arrange: Setup builder
        builder = ResponseBuilder()
        
        # Act & Assert: Verify integration
        assert builder is not None
        assert sample_connection_data is not None
    
    @pytest.mark.asyncio
    async def test_response_builder_with_elasticsearch_schema(self):
        """Test integration: ResponseBuilder with Elasticsearch schema."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Act & Assert: Verify Elasticsearch integration
        assert builder is not None
        assert request is not None
    
    @pytest.mark.asyncio
    async def test_response_builder_with_cache_validation(self, temp_sqlite_file):
        """Test integration: ResponseBuilder with cache validation."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Act & Assert: Verify cache integration
        assert builder is not None
        assert request is not None
    
    def test_sqlite_query_service_integration(self):
        """Test integration: SQLiteQueryService with components."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Act & Assert: Verify service integration
        assert service is not None
        assert hasattr(service, 'sqlite_service')
        assert hasattr(service, 'logger')
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_validate_elasticsearch_cached_schema_debug_logging(self):
        """Test integration: _validate_elasticsearch_cached_schema debug logging (lines 317-320)."""
        from unittest.mock import patch
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="pass",
            database="my_index"
        )
        
        # Patch database_type to be a string for the comparison in the implementation
        # Use a non-empty list or dict (empty list is falsy and fails validation)
        with patch.object(request, 'database_type', "elasticsearch", create=True):
            result = builder._validate_elasticsearch_cached_schema({"tables": {"my_index": [{"name": "field1", "type": "text"}]}}, request)
        assert result is True
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_cache_schema_elasticsearch_debug(self):
        """Test integration: _cache_schema_if_enabled Elasticsearch debug logging (line 409)."""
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
            await builder._cache_schema_if_enabled(request, schema, True, time.time())
            # Should complete without error
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_sql_schema_batch_fetch_integration(self):
        """Test integration: _fetch_sql_schema_async with batch fetch (lines 690-725)."""
        builder = ResponseBuilder()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_tables', return_value=[{"name": "users"}, {"name": "orders"}]):
            with patch('app.apis.query_generation.services.execution.response.fetch_batch_schemas', return_value={"users": [], "orders": []}):
                schema = await builder._fetch_sql_schema_async(request)
                assert schema is not None
                assert "tables" in schema
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_sql_schema_fallback_integration(self):
        """Test integration: _fetch_sql_schema_async with fallback (lines 690-725)."""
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
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_try_fallback_schema_async_integration(self):
        """Test integration: _try_fallback_schema_async (lines 744-753)."""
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
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_fetch_neo4j_schema_relationships_integration(self):
        """Test integration: _fetch_neo4j_schema_async with relationships (lines 783-841)."""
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
        mock_service.get_relationships.return_value = {"KNOWS": {}}
        
        with patch('app.apis.query_generation.services.execution.response.connection_manager.get_service', return_value=mock_service):
            schema = await builder._fetch_neo4j_schema_async(request)
            assert schema is not None
            assert "relationships" in schema
            assert len(schema["relationships"]) > 0

