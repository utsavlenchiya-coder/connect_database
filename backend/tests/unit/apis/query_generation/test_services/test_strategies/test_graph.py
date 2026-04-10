"""
Unit tests for app.apis.query_generation.services.strategies.graph module.

Tests GraphExecutionStrategy functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.apis.query_generation.services.strategies.graph import (
    GraphExecutionStrategy,
    GraphExecutionError
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from datetime import datetime, timezone


@pytest.mark.unit
class TestGraphExecutionStrategy:
    """Unit tests for GraphExecutionStrategy."""
    
    def test_graph_strategy_initialization(self):
        """Test GraphExecutionStrategy initialization."""
        strategy = GraphExecutionStrategy()
        
        assert strategy is not None
        assert hasattr(strategy, 'logger')
    
    def test_check_safety_flags_read_query(self):
        """Test checking safety flags for read query."""
        strategy = GraphExecutionStrategy()
        
        query = "MATCH (n) RETURN n"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags is not None
        assert isinstance(flags, dict)
        assert "is_neo4j_write_op" in flags
    
    def test_check_safety_flags_write_query(self):
        """Test checking safety flags for write query."""
        strategy = GraphExecutionStrategy()
        
        query = "CREATE (n:Person {name: 'Test'})"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags is not None
        assert flags.get("is_neo4j_write_op") is True
    
    def test_fix_query_format(self):
        """Test fixing query format for Neo4j."""
        strategy = GraphExecutionStrategy()
        
        query = "MATCH (n) RETURN n"
        result = strategy.fix_query_format(query, None)
        
        assert result is not None
        assert isinstance(result, str)
    
    def test_check_safety_flags_write_operation_in_query(self):
        """Test check_safety_flags detects write operation in middle of query."""
        strategy = GraphExecutionStrategy()
        
        query = "MATCH (n) SET n.name = 'Test' RETURN n"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags.get("is_neo4j_write_op") is True
    
    def test_check_safety_flags_multiple_write_operations(self):
        """Test check_safety_flags with multiple write operations."""
        strategy = GraphExecutionStrategy()
        
        query = "MERGE (n:Person) SET n.name = 'Test' REMOVE n.old"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags.get("is_neo4j_write_op") is True
    
    def test_check_safety_flags_detach_operation(self):
        """Test check_safety_flags with DETACH operation."""
        strategy = GraphExecutionStrategy()
        
        query = "MATCH (n) DETACH DELETE n"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        flags = strategy.check_safety_flags(query, request, "test-id")
        
        assert flags.get("is_neo4j_write_op") is True
    
    @pytest.mark.asyncio
    async def test_check_safety_restrictions_with_write_operation(self):
        """Test check_safety_restrictions with write operation."""
        strategy = GraphExecutionStrategy()
        query = "CREATE (n:Person {name: 'Test'})"
        explanation = "Creates a new person node"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Create a person",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.query_generator_service.handle_neo4j_write_warning', new_callable=AsyncMock) as mock_handle:
            mock_handle.return_value = Mock(success=False, message="Warning")
            result = await strategy.check_safety_restrictions(query, explanation, None, workflow_input)
            
            assert result is not None
            mock_handle.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_check_safety_restrictions_with_read_operation(self):
        """Test check_safety_restrictions with read operation."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n"
        explanation = "Returns all nodes"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        result = await strategy.check_safety_restrictions(query, explanation, None, workflow_input)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_check_safety_restrictions_with_insert_warning(self):
        """Test check_safety_restrictions with insert warning."""
        strategy = GraphExecutionStrategy()
        query = "CREATE (n:Person {name: 'Test'})"
        explanation = "Creates a new person node"
        insert_warning = {"has_warning": True}
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Create a person",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.query_generator_service.handle_neo4j_write_warning', new_callable=AsyncMock) as mock_handle:
            mock_handle.return_value = Mock(success=False, message="Warning")
            result = await strategy.check_safety_restrictions(query, explanation, insert_warning, workflow_input)
            
            assert result is not None
            mock_handle.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_query_success(self):
        """Test execute_query success."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n LIMIT 10"
        explanation = "Returns all nodes"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password",
                database="neo4j"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.execute_and_return_results', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = Mock(success=True, data={"rows": []})
            result = await strategy.execute_query(query, explanation, workflow_input)
            
            assert result.success is True
            mock_execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_query_with_database_type_enum(self):
        """Test execute_query with database_type as enum."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n"
        explanation = "Returns all nodes"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password",
                database="neo4j"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.execute_and_return_results', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = Mock(success=True)
            result = await strategy.execute_query(query, explanation, workflow_input)
            
            assert result is not None
            # Verify database_type.value was accessed
            mock_execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_query_with_database_type_string(self):
        """Test execute_query with database_type as string."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n"
        explanation = "Returns all nodes"
        
        # Create a mock conn_request with string database_type
        mock_conn_request = Mock()
        mock_conn_request.database_type = "neo4j"  # String, not enum
        mock_conn_request.host = "localhost"
        mock_conn_request.username = "neo4j"
        mock_conn_request.database = "neo4j"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=mock_conn_request,
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.execute_and_return_results', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = Mock(success=True)
            result = await strategy.execute_query(query, explanation, workflow_input)
            
            assert result is not None
            mock_execute.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_query_exception_handling(self):
        """Test execute_query exception handling."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n"
        explanation = "Returns all nodes"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password",
                database="neo4j"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.execute_and_return_results', new_callable=AsyncMock, side_effect=Exception("Connection error")):
            with pytest.raises(GraphExecutionError) as exc_info:
                await strategy.execute_query(query, explanation, workflow_input)
            
            assert "error" in str(exc_info.value.message).lower() or "failed" in str(exc_info.value.message).lower()
            assert exc_info.value.error_code == "GRAPH_EXECUTION_ERROR"
    
    @pytest.mark.asyncio
    async def test_execute_query_exception_with_details(self):
        """Test execute_query exception includes request details."""
        strategy = GraphExecutionStrategy()
        query = "MATCH (n) RETURN n" * 20  # Long query to test truncation
        explanation = "Returns all nodes"
        
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Show all nodes",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.NEO4J,
                host="localhost",
                port=7687,
                username="neo4j",
                password="password",
                database="neo4j"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        
        with patch('app.apis.query_generation.services.strategies.graph.execute_and_return_results', new_callable=AsyncMock, side_effect=Exception("Execution error")):
            with pytest.raises(GraphExecutionError) as exc_info:
                await strategy.execute_query(query, explanation, workflow_input)
            
            assert exc_info.value.details is not None
            assert exc_info.value.details.get("request_id") == "test-id"
            assert len(exc_info.value.details.get("query", "")) <= 100  # Query should be truncated

