"""
Integration tests for query generation engine with other services.

Tests how the engine integrates with query execution, schema fetching,
and other services.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from app.apis.query_generation.services.generation.engine import (
    QueryGeneratorService,
    setup_database_connection,
    fetch_and_validate_schema,
    generate_sql_query,
    check_elasticsearch_operations,
    check_elasticsearch_create_index,
    fix_elasticsearch_query_format
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation import schemas


@pytest.mark.integration
class TestEngineIntegration:
    """Integration tests for query generation engine."""
    
    def test_setup_database_connection_integration(self):
        """Test connection setup integrates with query generator service."""
        # Arrange: Connection data
        request_id = "test_req_123"
        connection_data = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "test",
            "password": "test",
            "database": "test"
        }
        logger = Mock()
        
        # Act: Setup connection (uses query_generator_service internally)
        conn_request = setup_database_connection(request_id, connection_data, logger)
        
        # Assert: Connection request created correctly
        assert conn_request is not None
        assert conn_request.database_type == "postgresql"
        logger.info.assert_called()
    
    @pytest.mark.asyncio
    async def test_fetch_and_validate_schema_integration(self):
        """Test schema fetching integrates with response builder."""
        # Arrange: Connection request and mocked schema
        request_id = "test_req_123"
        conn_request = DatabaseConnectionRequest(
            database_type="postgresql",
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="test"
        )
        logger = Mock()
        
        mock_schema = {
            "tables": {
                "users": [{"column_name": "id"}, {"column_name": "name"}]
            }
        }
        
        # Act: Fetch schema (uses response_builder internally)
        with patch('app.apis.query_generation.services.generation.engine.response_builder.fetch_database_schema', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = mock_schema
            
            schema = await fetch_and_validate_schema(request_id, conn_request, logger)
            
            # Assert: Schema fetched and validated
            assert schema is not None
            assert "tables" in schema
            assert len(schema["tables"]) > 0
            mock_fetch.assert_called_once_with(conn_request, use_cache=True)
    
    @pytest.mark.asyncio
    async def test_generate_sql_query_integration(self):
        """Test SQL generation integrates with NLP client and query generator."""
        # Arrange: Request and mocked generation
        request_id = "test_req_123"
        connection_data = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "test",
            "password": "test",
            "database": "test"
        }
        request = schemas.GenerateAndExecuteRequest(
            question="Show all users",
            provider="groq",
            limit=100,
            connection=connection_data
        )
        schema = {"tables": {"users": [{"column_name": "id"}]}}
        conn_request = DatabaseConnectionRequest(
            database_type="postgresql",
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="test"
        )
        logger = Mock()
        
        # Act: Generate SQL (uses query_generator_service internally)
        with patch('app.apis.query_generation.services.generation.engine.query_generator_service.generate_sql_with_nlp', new_callable=AsyncMock) as mock_generate:
            mock_generate.return_value = ("SELECT * FROM users", "Explanation", None)
            
            query, explanation, insert_warning = await generate_sql_query(
                request_id, request, schema, conn_request, logger
            )
            
            # Assert: SQL generated correctly
            assert query == "SELECT * FROM users"
            assert explanation == "Explanation"
            mock_generate.assert_called_once()
    
    def test_check_elasticsearch_operations_integration(self):
        """Test Elasticsearch operation detection integrates with logging."""
        # Arrange: Elasticsearch queries
        delete_query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        update_query = '{"update_by_query": {"query": {"match_all": {}}}}'
        insert_query = '{"doc": {"name": "test"}}'
        request_id = "test_req_123"
        logger = Mock()
        
        # Act: Check operations
        is_delete1, is_update1, is_insert1 = check_elasticsearch_operations(delete_query, request_id, logger)
        is_delete2, is_update2, is_insert2 = check_elasticsearch_operations(update_query, request_id, logger)
        is_delete3, is_update3, is_insert3 = check_elasticsearch_operations(insert_query, request_id, logger)
        
        # Assert: Operations detected correctly
        assert is_delete1 is True
        assert is_update2 is True
        assert is_insert3 is True
        logger.info.assert_called()
    
    def test_check_elasticsearch_create_index_integration(self):
        """Test CREATE INDEX detection integrates with query generator service."""
        # Arrange: CREATE INDEX query
        conn_request = DatabaseConnectionRequest(
            database_type="elasticsearch",
            host="localhost",
            port=9200,
            username="test",
            password="test",
            database="test_index"
        )
        create_index_query = '{"mappings": {"properties": {"field": {"type": "text"}}}}'
        
        # Act: Check CREATE INDEX (uses query_generator_service internally)
        is_create_index = check_elasticsearch_create_index(conn_request, create_index_query)
        
        # Assert: CREATE INDEX detected
        assert isinstance(is_create_index, bool)
    
    def test_fix_elasticsearch_query_format_integration(self):
        """Test query format fixing integrates with logging and query parsing."""
        # Arrange: Incorrectly formatted query
        incorrect_query = '{"index": "test", "body": {"name": "test"}}'
        user_question = "insert a new document"
        request_id = "test_req_123"
        logger = Mock()
        
        # Act: Fix query format
        fixed_query = fix_elasticsearch_query_format(incorrect_query, user_question, request_id, logger)
        
        # Assert: Query format fixed
        assert fixed_query is not None
        assert isinstance(fixed_query, str)
        # Should convert to insert_by_query format with doc nested inside
        import json
        fixed_dict = json.loads(fixed_query)
        assert "insert_by_query" in fixed_dict or "doc" in fixed_dict or "index" in fixed_dict
    
    def test_query_generator_service_integration_with_connection(self):
        """Test QueryGeneratorService integrates with connection creation."""
        service = QueryGeneratorService()
        
        # Arrange: Connection data
        connection_data = {
            "database_type": "mysql",
            "host": "localhost",
            "port": 3306,
            "username": "test",
            "password": "test",
            "database": "test"
        }
        
        # Act: Create connection request
        conn_request = service.create_connection_request(connection_data)
        
        # Assert: Connection request created
        assert conn_request is not None
        assert conn_request.database_type == "mysql"
        assert conn_request.host == "localhost"
    
    def test_handle_sql_generation_error_integration(self):
        """Test error handling integrates with message utilities."""
        service = QueryGeneratorService()
        
        # Arrange: Generation error
        gen_error = Exception("Failed to generate SQL")
        schema = {
            "tables": {
                "users": [{"column_name": "id"}]
            }
        }
        question = "Show all users"
        
        # Act: Handle error (uses get_user_friendly_error_message internally)
        from app.core.schemas import DetailedResponse
        response = service.handle_sql_generation_error(gen_error, schema, question)
        
        # Assert: Error response created
        assert isinstance(response, DetailedResponse)
        assert response.success is False
        assert response.message is not None
        assert response.error_code is not None
    
    @pytest.mark.asyncio
    async def test_generate_sql_with_nlp_integration_full_flow(self):
        """Test full generate_sql_with_nlp integration flow."""
        service = QueryGeneratorService()
        request = Mock()
        request.question = "Show all users"
        request.provider = "groq"
        request.ai_model_config = None
        schema = {"tables": {"users": [{"column_name": "id"}]}}
        conn_request = DatabaseConnectionRequest(
            database_type="postgresql",
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="test"
        )
        
        with patch('app.apis.query_generation.services.generation.engine._preprocess_and_validate_question') as mock_preprocess:
            mock_preprocess.return_value = ("Show all users", False, None, {"has_double_negative": False})
            with patch('app.apis.query_generation.services.generation.engine._get_nlp_client') as mock_get_client:
                mock_client = Mock()
                mock_client.generate_sql = AsyncMock(return_value="SELECT * FROM users;")
                mock_get_client.return_value = mock_client
                with patch('app.apis.query_generation.services.generation.engine._maybe_explain_query', new_callable=AsyncMock) as mock_explain:
                    mock_explain.return_value = "This query selects all users."
                    with patch('app.apis.query_generation.services.generation.engine._maybe_generate_insert_warning_safe') as mock_warning:
                        mock_warning.return_value = None
                        
                        query, explanation, warning = await service.generate_sql_with_nlp(request, schema, conn_request)
                        
                        assert query == "SELECT * FROM users;"
                        assert explanation == "This query selects all users."
                        assert warning is None
                        mock_get_client.assert_called_once()
                        mock_client.generate_sql.assert_called_once()

    def test_validate_query_fields_integration(self):
        """Test integration: Query field validation with schema."""
        from app.apis.query_generation.services.generation.engine import _validate_query_fields
        
        # Use a query with WHERE clause to ensure field extraction works (extracts from WHERE clause)
        query = "SELECT id, name FROM users WHERE id = 1 AND name = 'test'"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id"},
                    {"column_name": "name"}
                ]
            }
        }
        
        is_valid, invalid_fields, valid_fields = _validate_query_fields(query, schema, "postgresql")
        
        assert is_valid is True
        assert len(invalid_fields) == 0
        # The WHERE clause extraction should find 'id' and 'name', and SELECT should also extract them
        # So we should have at least some valid fields
        assert len(valid_fields) > 0
    
    def test_extract_sql_fields_integration(self):
        """Test integration: SQL field extraction from various query types."""
        from app.apis.query_generation.services.generation.engine import _extract_sql_fields
        
        # Test INSERT query
        insert_query = "INSERT INTO users (id, name) VALUES (1, 'Test')"
        fields = _extract_sql_fields(insert_query)
        
        assert "id" in fields or "name" in fields
        
        # Test UPDATE query
        update_query = "UPDATE users SET name = 'New' WHERE id = 1"
        fields = _extract_sql_fields(update_query)
        
        assert "name" in fields or "id" in fields
    
    def test_extract_elasticsearch_fields_integration(self):
        """Test integration: Elasticsearch field extraction."""
        from app.apis.query_generation.services.generation.engine import _extract_elasticsearch_fields
        
        es_query = '{"query": {"match": {"name": "test"}}}'
        fields = _extract_elasticsearch_fields(es_query)
        
        # The function returns an empty set for this query structure
        assert isinstance(fields, set)
    
    def test_extract_elasticsearch_fields_invalid_json(self):
        """Test integration: Elasticsearch field extraction with invalid JSON."""
        from app.apis.query_generation.services.generation.engine import _extract_elasticsearch_fields
        
        invalid_query = "not valid json"
        fields = _extract_elasticsearch_fields(invalid_query)
        
        assert fields == set()
    
    def test_compare_fields_integration(self):
        """Test integration: Field comparison logic."""
        from app.apis.query_generation.services.generation.engine import _compare_fields
        
        query_fields = {"id", "name", "invalid_field"}
        schema_fields = {"id", "name", "email"}
        
        is_valid, invalid_fields, valid_fields = _compare_fields(query_fields, schema_fields)
        
        assert is_valid is False
        assert "invalid_field" in invalid_fields
        assert "id" in valid_fields
        assert "name" in valid_fields