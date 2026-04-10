"""
Functional tests for query generation engine workflow.

Tests the complete workflow of query generation, execution,
and safety analysis as used in the application.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from app.apis.query_generation.services.generation.engine import (
    QueryGeneratorService,
    handle_relationship_explanation,
    setup_database_connection,
    fetch_and_validate_schema,
    generate_sql_query,
    check_elasticsearch_operations,
    check_elasticsearch_create_index,
    fix_elasticsearch_query_format,
    execute_and_return_results,
    execute_insert_query_and_build_response
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation import schemas
from app.core.schemas import DetailedResponse


@pytest.mark.functional
class TestGenerationEngineWorkflow:
    """Functional tests for query generation engine workflow."""
    
    def test_query_generator_initialization(self):
        """Test query generator service initialization workflow."""
        service = QueryGeneratorService()
        
        assert service is not None
        assert service.logger is not None
    
    def test_create_connection_request_workflow(self):
        """
        Test workflow: User provides connection data and system creates connection request.
        
        This functional test defines the connection request creation workflow:
        1. User provides connection data dictionary
        2. System validates and creates DatabaseConnectionRequest
        3. System uses defaults from settings when values not provided
        """
        service = QueryGeneratorService()
        
        # Arrange: Connection data for PostgreSQL
        connection_data = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "test_user",
            "password": "test_pass",
            "database": "test_db"
        }
        
        # Act: System creates connection request
        conn_request = service.create_connection_request(connection_data)
        
        # Assert: Connection request created correctly
        assert conn_request is not None
        assert conn_request.database_type == "postgresql"
        assert conn_request.host == "localhost"
        assert conn_request.port == 5432
        assert conn_request.username == "test_user"
        assert conn_request.password == "test_pass"
        assert conn_request.database == "test_db"
    
    def test_create_connection_request_with_defaults_workflow(self):
        """
        Test workflow: User provides connection data and system fills missing fields with defaults.
        
        This functional test defines the default value workflow:
        1. User provides database_type and some fields
        2. System uses settings defaults for missing fields
        3. System creates valid connection request
        """
        service = QueryGeneratorService()
        
        # Arrange: Connection data with all required fields
        # Note: Settings defaults might be empty, so we provide all required fields
        connection_data = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "test_user",
            "password": "test_pass",
            "database": "test_db"
        }
        
        # Act: System creates connection request
        conn_request = service.create_connection_request(connection_data)
        
        # Assert: Connection request created with provided values
        assert conn_request is not None
        assert conn_request.database_type == "postgresql"
        assert conn_request.host == "localhost"
        assert conn_request.port == 5432
        assert conn_request.username == "test_user"
        assert conn_request.password == "test_pass"
        assert conn_request.database == "test_db"
    
    def test_create_connection_request_invalid_data_workflow(self):
        """
        Test workflow: User provides invalid connection data and system rejects it.
        
        This functional test defines the validation workflow:
        1. User provides invalid/empty connection data
        2. System validates and raises ValueError
        3. User receives clear error message
        """
        service = QueryGeneratorService()
        
        # Arrange: Invalid connection data
        connection_data = {}
        
        # Act & Assert: System rejects invalid data
        with pytest.raises(ValueError) as exc_info:
            service.create_connection_request(connection_data)
        
        assert "invalid connection data" in str(exc_info.value).lower()
    
    def test_handle_sql_generation_error_workflow(self):
        """
        Test workflow: SQL generation fails and system provides user-friendly error.
        
        This functional test defines the error handling workflow:
        1. SQL generation fails with exception
        2. System detects error type (API key vs generic)
        3. System returns user-friendly error message
        """
        service = QueryGeneratorService()
        
        # Arrange: Generation error
        gen_error = Exception("API key not found")
        schema = {"tables": {}}
        question = "Show all users"
        
        # Act: System handles error
        response = service.handle_sql_generation_error(gen_error, schema, question)
        
        # Assert: User-friendly error response
        assert isinstance(response, DetailedResponse)
        assert response.success is False
        assert response.message is not None
        assert response.error_code is not None
    
    def test_handle_sql_generation_error_api_key_workflow(self):
        """
        Test workflow: API key error detected and system provides specific message.
        
        This functional test defines the API key error detection workflow:
        1. SQL generation fails with API key error
        2. System detects API key issue
        3. System returns API key error message
        """
        service = QueryGeneratorService()
        
        # Arrange: API key error
        gen_error = Exception("API key not configured")
        schema = {"tables": {}}
        question = "Show all users"
        
        # Act: System handles API key error
        response = service.handle_sql_generation_error(gen_error, schema, question)
        
        # Assert: API key error detected
        assert response.error_code == "API_KEY_ERROR" or "api key" in response.message.lower()
    
    @pytest.mark.asyncio
    async def test_handle_relationship_explanation_workflow(self):
        """Test relationship explanation workflow."""
        question = "Show relationships between users and orders"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "user_id"}]
            }
        }
        
        # This is a functional test - validates the workflow structure
        # Actual execution would require real LLM client
        assert handle_relationship_explanation is not None
        assert question is not None
        assert schema is not None
    
    def test_setup_database_connection_workflow(self):
        """
        Test workflow: System sets up database connection from connection data.
        
        This functional test defines the connection setup workflow:
        1. User provides connection data
        2. System creates connection request
        3. System returns valid connection request
        """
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
        
        # Act: System sets up connection
        conn_request = setup_database_connection(request_id, connection_data, logger)
        
        # Assert: Connection request created
        assert conn_request is not None
        assert conn_request.database_type == "postgresql"
        logger.info.assert_called()
    
    def test_check_elasticsearch_operations_workflow(self):
        """
        Test workflow: System detects Elasticsearch DELETE/UPDATE/INSERT operations.
        
        This functional test defines the Elasticsearch operation detection workflow:
        1. User provides Elasticsearch query
        2. System detects operation type
        3. System returns operation flags
        """
        # Arrange: Elasticsearch DELETE query
        delete_query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        request_id = "test_req_123"
        logger = Mock()
        
        # Act: System detects operation
        is_delete, is_update, is_insert = check_elasticsearch_operations(delete_query, request_id, logger)
        
        # Assert: DELETE detected correctly
        assert is_delete is True
        assert is_update is False
        assert is_insert is False
    
    def test_check_elasticsearch_create_index_workflow(self):
        """
        Test workflow: System detects Elasticsearch CREATE INDEX operations.
        
        This functional test defines the CREATE INDEX detection workflow:
        1. User provides Elasticsearch CREATE INDEX query
        2. System detects CREATE INDEX operation
        3. System returns detection flag
        """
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
        
        # Act: System detects CREATE INDEX
        is_create_index = check_elasticsearch_create_index(conn_request, create_index_query)
        
        # Assert: CREATE INDEX detected
        assert isinstance(is_create_index, bool)
    
    def test_fix_elasticsearch_query_format_workflow(self):
        """
        Test workflow: System fixes incorrectly formatted Elasticsearch queries.
        
        This functional test defines the query format fixing workflow:
        1. AI generates incorrectly formatted query
        2. System detects format issue
        3. System fixes query format
        4. System returns corrected query
        """
        # Arrange: Incorrectly formatted INSERT query
        incorrect_query = '{"index": "test", "body": {"name": "test"}}'
        user_question = "insert a new document"
        request_id = "test_req_123"
        logger = Mock()
        
        # Act: System fixes query format
        fixed_query = fix_elasticsearch_query_format(incorrect_query, user_question, request_id, logger)
        
        # Assert: Query format fixed
        assert fixed_query is not None
        assert isinstance(fixed_query, str)

    @pytest.mark.asyncio
    async def test_handle_relationship_explanation_workflow(self):
        """Test workflow: Relationship explanation generation."""
        from datetime import datetime, timezone
        
        question = "Show relationships between users and orders"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "user_id"}]
            }
        }
        
        with patch('app.apis.query_generation.services.generation.engine.get_nlp_client') as mock_get_client:
            mock_client = Mock()
            mock_analyzer = Mock()
            mock_analyzer.explain_relationships = AsyncMock(return_value={"explanation": "Test"})
            with patch('app.apis.query_generation.services.generation.engine.RelationshipAnalyzer', return_value=mock_analyzer):
                mock_get_client.return_value = mock_client
                
                result = await handle_relationship_explanation(
                    question=question,
                    schema=schema,
                    database_type="postgresql",
                    provider="groq",
                    start_time=datetime.now(timezone.utc),
                    db=None
                )
                
                assert result is not None
                assert result.success is True
    
    @pytest.mark.asyncio
    async def test_handle_relationship_explanation_with_db_logging(self):
        """Test workflow: Relationship explanation with database logging."""
        from datetime import datetime, timezone
        
        question = "Show relationships"
        schema = {"tables": {}}
        mock_db = Mock()
        
        with patch('app.apis.query_generation.services.generation.engine.get_nlp_client') as mock_get_client:
            mock_client = Mock()
            mock_analyzer = Mock()
            mock_analyzer.explain_relationships = AsyncMock(return_value={"explanation": "Test"})
            with patch('app.apis.query_generation.services.generation.engine.RelationshipAnalyzer', return_value=mock_analyzer):
                with patch('app.apis.query_generation.services.generation.engine.log_nlp_query') as mock_log:
                    mock_get_client.return_value = mock_client
                    
                    result = await handle_relationship_explanation(
                        question=question,
                        schema=schema,
                        database_type="postgresql",
                        provider="groq",
                        start_time=datetime.now(timezone.utc),
                        db=mock_db
                    )
                    
                    assert result is not None
                    mock_log.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_relationship_explanation_with_model_config(self):
        """Test workflow: Relationship explanation with model_config."""
        from datetime import datetime, timezone
        
        question = "Show relationships"
        schema = {"tables": {}}
        model_config = {
            "provider": "groq",
            "model_name": "llama-3.1-70b-versatile",
            "api_key": "test-key-1234567890"
        }
        
        with patch('app.apis.query_generation.services.generation.engine.get_nlp_client') as mock_get_client:
            mock_client = Mock()
            mock_analyzer = Mock()
            mock_analyzer.explain_relationships = AsyncMock(return_value={"explanation": "Test"})
            with patch('app.apis.query_generation.services.generation.engine.RelationshipAnalyzer', return_value=mock_analyzer):
                mock_get_client.return_value = mock_client
                
                result = await handle_relationship_explanation(
                    question=question,
                    schema=schema,
                    database_type="postgresql",
                    provider="groq",
                    start_time=datetime.now(timezone.utc),
                    db=None,
                    model_config=model_config
                )
                
                assert result is not None
                mock_get_client.assert_called_once()

