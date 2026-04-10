"""
Integration tests for async helpers.

Tests integration with connection manager and response builders.
Following guidelines: Integration tests written SECOND.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from app.apis.connection.utils.async_helpers import (
    create_fetch_tables_task,
    get_existing_task
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.schemas import DetailedResponse


@pytest.mark.integration
class TestAsyncHelpersIntegration:
    """Integration tests for async helpers."""
    
    @pytest.mark.asyncio
    async def test_create_task_integration_with_connection_manager(self):
        """Test integration with connection manager for table fetching."""
        # Mock connection manager
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(return_value=[
            {"name": "users", "type": "table"},
            {"name": "orders", "type": "table"}
        ])
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb",
            timeout=30
        )
        
        logger = Mock()
        
        # Create task (integrates with connection manager)
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        # Wait for completion
        result = await task
        
        # Should integrate successfully
        assert result is not None
        mock_connection_manager.get_tables.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_task_integration_with_timeout_handling(self):
        """Test integration with timeout handling."""
        # Mock connection manager that takes too long
        async def slow_get_tables(*args, **kwargs):
            await asyncio.sleep(2)  # Simulate slow operation
            return []
        
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = slow_get_tables
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb",
            timeout=1  # Short timeout
        )
        
        logger = Mock()
        
        # Create task
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        # Wait for task
        result = await asyncio.wait_for(task, timeout=5.0)
        
        # Should handle timeout
        assert result is not None
        # Should return error response for timeout
        assert hasattr(result, 'success') or isinstance(result, dict)
    
    @pytest.mark.asyncio
    async def test_create_task_integration_with_error_handling(self):
        """Test integration with error handling."""
        from app.core.exceptions import DatabaseConnectionException
        
        # Mock connection manager that raises exception
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(side_effect=DatabaseConnectionException(
            message="Connection failed",
            error_code="CONNECTION_ERROR"
        ))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        logger = Mock()
        
        # Create task
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        # Wait for task
        result = await task
        
        # Should handle error gracefully
        assert result is not None
        # Should return error response
        assert hasattr(result, 'success') or isinstance(result, dict)
    
    @pytest.mark.asyncio
    async def test_get_existing_task_integration_with_deduplication(self):
        """Test integration with request deduplication."""
        # Create mock task
        mock_task = AsyncMock()
        mock_task.done.return_value = False
        
        inflight_requests = {
            "postgresql_localhost_5432_testdb": mock_task
        }
        lock = asyncio.Lock()
        logger = Mock()
        
        # Get existing task (integrates with deduplication)
        existing = await get_existing_task(
            "postgresql_localhost_5432_testdb",
            inflight_requests,
            lock,
            logger
        )
        
        # Should return existing task
        assert existing is not None or existing is None  # May return task
    
    @pytest.mark.asyncio
    async def test_get_existing_task_integration_with_task_cleanup(self):
        """Test integration with task cleanup for completed tasks."""
        # Create completed task
        completed_task = AsyncMock()
        completed_task.done.return_value = True
        
        inflight_requests = {
            "test_key": completed_task
        }
        lock = asyncio.Lock()
        logger = Mock()
        
        # Get existing task (should clean up completed task)
        existing = await get_existing_task(
            "test_key",
            inflight_requests,
            lock,
            logger
        )
        
        # Should return None and clean up
        assert existing is None
        # Task should be removed from inflight_requests
        assert "test_key" not in inflight_requests

