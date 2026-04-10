"""
Unit tests for app.apis.connection.utils.async_helpers module.

Tests async helper utilities for table fetching.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from app.apis.connection.utils.async_helpers import (
    create_fetch_tables_task,
    get_existing_task
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.schemas import DetailedResponse
from app.core.exceptions import DatabaseConnectionException


@pytest.mark.unit
class TestAsyncHelpers:
    """Unit tests for async helper utilities."""
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_success(self):
        """Test creating fetch tables task successfully."""
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(return_value=[
            {"name": "users"},
            {"name": "orders"}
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
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        assert result is not None
        assert hasattr(result, 'success') or isinstance(result, dict)
        mock_connection_manager.get_tables.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_timeout(self):
        """Test creating fetch tables task with timeout."""
        # Mock connection manager to simulate timeout after a delay or just raise generic exception
        # But here we want to test that create_fetch_tables_task catches asyncio.TimeoutError
        # Since implementation has min timeout of 30, we should mock asyncio.wait_for to raise TimeoutError
        
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables.return_value = []
        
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
        
        # We need to patch asyncio.wait_for inside the module to raise TimeoutError
        with patch('app.apis.connection.utils.async_helpers.asyncio.wait_for', side_effect=asyncio.TimeoutError):
            task = create_fetch_tables_task(
                request,
                mock_connection_manager,
                logger,
                DetailedResponse
            )
            
            result = await task
            
            assert result is not None
            assert hasattr(result, 'success') or isinstance(result, dict)
            # Should handle timeout
            logger.error.assert_called()
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_min_timeout(self):
        """Test creating task with timeout less than 30 seconds."""
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(return_value=[])
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb",
            timeout=10  # Less than 30
        )
        
        logger = Mock()
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        # Should use max(30, 10) = 30
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_database_connection_exception(self):
        """Test creating task when DatabaseConnectionException occurs."""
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
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        assert result is not None
        assert hasattr(result, 'success') or isinstance(result, dict)
        logger.error.assert_called()
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_database_exception_no_message(self):
        """Test handling DatabaseConnectionException without message."""
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(side_effect=DatabaseConnectionException(
            message=None,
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
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_generic_exception(self):
        """Test creating task when generic exception occurs."""
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(side_effect=Exception("Generic error"))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        logger = Mock()
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        assert result is not None
        assert hasattr(result, 'success') or isinstance(result, dict)
        logger.error.assert_called()
    
    @pytest.mark.asyncio
    async def test_create_fetch_tables_task_exception_no_message(self):
        """Test handling exception without message."""
        mock_connection_manager = Mock()
        mock_connection_manager.get_tables = Mock(side_effect=Exception())
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        logger = Mock()
        
        task = create_fetch_tables_task(
            request,
            mock_connection_manager,
            logger,
            DetailedResponse
        )
        
        result = await task
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_get_existing_task_found_not_done(self):
        """Test getting existing task that is not done."""
        mock_task = Mock()
        mock_task.done = Mock(return_value=False)
        
        inflight_requests = {"test_key": mock_task}
        lock = asyncio.Lock()
        logger = Mock()
        
        existing = await get_existing_task("test_key", inflight_requests, lock, logger)
        
        assert existing is not None
        assert existing == mock_task
    
    @pytest.mark.asyncio
    async def test_get_existing_task_found_done(self):
        """Test getting existing task that is done."""
        mock_task = AsyncMock()
        mock_task.done.return_value = True
        
        inflight_requests = {"test_key": mock_task}
        lock = asyncio.Lock()
        logger = Mock()
        
        existing = await get_existing_task("test_key", inflight_requests, lock, logger)
        
        assert existing is None
        assert "test_key" not in inflight_requests  # Should be removed
    
    @pytest.mark.asyncio
    async def test_get_existing_task_not_found(self):
        """Test getting non-existent task."""
        inflight_requests = {}
        lock = asyncio.Lock()
        logger = Mock()
        
        existing = await get_existing_task("nonexistent", inflight_requests, lock, logger)
        
        assert existing is None
    
    @pytest.mark.asyncio
    async def test_get_existing_task_concurrent_access(self):
        """Test getting existing task with concurrent access."""
        mock_task = Mock()
        mock_task.done = Mock(return_value=False)
        
        inflight_requests = {"test_key": mock_task}
        lock = asyncio.Lock()
        logger = Mock()
        
        # Simulate concurrent access
        async def concurrent_get():
            return await get_existing_task("test_key", inflight_requests, lock, logger)
        
        results = await asyncio.gather(*[concurrent_get() for _ in range(3)])
        
        # All should get the same task
        assert all(r == mock_task for r in results)

