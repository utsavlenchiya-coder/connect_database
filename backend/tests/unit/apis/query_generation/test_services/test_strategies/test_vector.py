"""
Unit tests for app.apis.query_generation.services.strategies.vector module.

Tests VectorExecutionStrategy functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.apis.query_generation.services.strategies.vector import VectorExecutionStrategy
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation.schemas.internal import CoreWorkflowInput


@pytest.mark.unit
class TestVectorExecutionStrategy:
    """Unit tests for VectorExecutionStrategy."""
    
    def test_vector_strategy_initialization(self):
        """Test VectorExecutionStrategy initialization."""
        strategy = VectorExecutionStrategy()
        
        assert strategy is not None
        assert hasattr(strategy, 'logger')
    
    def test_check_safety_flags_search_query(self):
        """Test checking safety flags for search query."""
        strategy = VectorExecutionStrategy()
        
        query = '{"query": {"match_all": {}}}'
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags is not None
        assert isinstance(flags, dict)
    
    def test_fix_query_format(self):
        """Test fixing query format for Elasticsearch."""
        from unittest.mock import Mock
        from app.apis.query_generation.schemas.internal import CoreWorkflowInput
        
        strategy = VectorExecutionStrategy()
        
        query = '{"query": {"match_all": {}}}'
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "show all documents"
        
        result = strategy.fix_query_format(query, workflow_input)

        assert result is not None
        assert isinstance(result, str)

    @patch('app.apis.query_generation.services.strategies.vector.query_generator_service')
    @pytest.mark.asyncio
    async def test_check_safety_restrictions_create_index(self, mock_query_service):
        """Test check_safety_restrictions with CREATE INDEX operation."""
        strategy = VectorExecutionStrategy()

        # Query with mappings (CREATE INDEX)
        query = '{"mappings": {"properties": {"name": {"type": "text"}}}}'
        explanation = "Create index query"
        insert_warning = None

        # Mock workflow input
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "create index"
        workflow_input.limit = 10
        workflow_input.provider = "groq"
        workflow_input.model_config = None
        workflow_input.start_time = None

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="test_index",
            username="elastic",
            password="password"
        )
        workflow_input.conn_request = conn_request
        workflow_input.schema = {}

        # Mock the handle_safety_block method
        mock_response = Mock()
        mock_query_service.handle_safety_block = AsyncMock(return_value=mock_response)

        result = await strategy.check_safety_restrictions(query, explanation, insert_warning, workflow_input)

        assert result is not None
        mock_query_service.handle_safety_block.assert_called_once()

    @patch('app.apis.query_generation.services.strategies.vector.query_generator_service')
    @pytest.mark.asyncio
    async def test_check_safety_restrictions_delete_operation(self, mock_query_service):
        """Test check_safety_restrictions with DELETE operation."""
        strategy = VectorExecutionStrategy()

        query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        explanation = "Delete documents"
        insert_warning = None

        # Mock workflow input
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "delete documents"
        workflow_input.limit = 10
        workflow_input.provider = "groq"
        workflow_input.model_config = None
        workflow_input.start_time = None

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="test_index",
            username="elastic",
            password="password"
        )
        workflow_input.conn_request = conn_request
        workflow_input.schema = {}

        # Mock the handle_safety_block method
        mock_response = Mock()
        mock_query_service.handle_safety_block = AsyncMock(return_value=mock_response)

        result = await strategy.check_safety_restrictions(query, explanation, insert_warning, workflow_input)

        assert result is not None
        mock_query_service.handle_safety_block.assert_called_once()

    @pytest.mark.asyncio
    async def test_check_safety_restrictions_safe_query(self):
        """Test check_safety_restrictions with safe query."""
        strategy = VectorExecutionStrategy()

        query = '{"query": {"match_all": {}}}'
        explanation = "Safe search query"
        insert_warning = None

        # Mock workflow input
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "search documents"
        workflow_input.limit = 10
        workflow_input.provider = "groq"
        workflow_input.model_config = None

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="test_index",
            username="elastic",
            password="password"
        )
        workflow_input.conn_request = conn_request

        result = await strategy.check_safety_restrictions(query, explanation, insert_warning, workflow_input)

        assert result is None

    @patch('app.apis.query_generation.services.strategies.vector.execute_and_return_results')
    @pytest.mark.asyncio
    async def test_execute_query_success(self, mock_execute):
        """Test execute_query with successful execution."""
        strategy = VectorExecutionStrategy()

        query = '{"query": {"match_all": {}}}'
        explanation = "Search query"

        # Mock workflow input
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "search documents"
        workflow_input.limit = 10
        workflow_input.provider = "groq"
        workflow_input.model_config = None
        workflow_input.start_time = None

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="test_index",
            username="elastic",
            password="password"
        )
        workflow_input.conn_request = conn_request
        workflow_input.schema = {}

        # Mock the execute function
        mock_response = Mock()
        mock_execute.return_value = mock_response

        result = await strategy.execute_query(query, explanation, workflow_input)

        assert result == mock_response
        mock_execute.assert_called_once()

    @patch('app.apis.query_generation.services.strategies.vector.execute_and_return_results')
    async def test_execute_query_failure(self, mock_execute):
        """Test execute_query with execution failure."""
        strategy = VectorExecutionStrategy()

        query = '{"query": {"match_all": {}}}'
        explanation = "Search query"

        # Mock workflow input
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "search documents"
        workflow_input.limit = 10
        workflow_input.provider = "groq"
        workflow_input.model_config = None
        workflow_input.start_time = None

        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            database="test_index",
            username="elastic",
            password="password"
        )
        workflow_input.conn_request = conn_request
        workflow_input.schema = {}

        # Mock the execute function to raise exception
        mock_execute.side_effect = Exception("Execution failed")

        with pytest.raises(Exception):  # Should raise VectorExecutionError
            await strategy.execute_query(query, explanation, workflow_input)

    def test_fix_query_format_with_changes(self):
        """Test fix_query_format when query is modified."""
        from unittest.mock import patch

        strategy = VectorExecutionStrategy()

        query = 'SELECT * FROM index'  # This should be converted to JSON
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "show all documents"

        with patch('app.apis.query_generation.services.strategies.vector.fix_elasticsearch_query_format') as mock_fix:
            mock_fix.return_value = '{"query": {"match_all": {}}}'  # Different from input

            result = strategy.fix_query_format(query, workflow_input)

            assert result == '{"query": {"match_all": {}}}'
            # The logger.info should be called since query changed
    
    def test_fix_query_format_sql_to_json(self):
        """Test converting SQL-like query to JSON format."""
        from unittest.mock import Mock
        from app.apis.query_generation.schemas.internal import CoreWorkflowInput
        
        strategy = VectorExecutionStrategy()
        
        query = "SELECT * FROM index"
        workflow_input = Mock(spec=CoreWorkflowInput)
        workflow_input.request_id = "test-123"
        workflow_input.question = "show all documents"
        
        result = strategy.fix_query_format(query, workflow_input)
        
        assert result is not None
        assert isinstance(result, str)

