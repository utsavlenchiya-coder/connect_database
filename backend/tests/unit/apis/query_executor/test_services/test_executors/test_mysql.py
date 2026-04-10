"""
Unit tests for app.apis.query_executor.services.executors.mysql module.

Tests MySQLExecutor functionality.
"""

import pytest
from unittest.mock import Mock, AsyncMock, MagicMock, patch
from app.apis.query_executor.services.executors.mysql import MySQLExecutor
from app.apis.connection.schemas import DatabaseType, DatabaseConnectionRequest
from app.core.exceptions import DatabaseConnectionException


@pytest.mark.asyncio
class TestMySQLExecutor:
    """Unit tests for MySQLExecutor."""
    
    def test_mysql_executor_initialization(self):
        """Test MySQLExecutor initialization."""
        executor = MySQLExecutor()
        
        assert executor is not None
        assert hasattr(executor, 'logger')
    
    def test_mysql_executor_has_execute_method(self):
        """Test that MySQLExecutor has execute method."""
        executor = MySQLExecutor()
        
        assert hasattr(executor, 'execute')
        # Check if it's a coroutine function (async def)
        import asyncio
        assert asyncio.iscoroutinefunction(executor.execute)
    
    def test_mysql_executor_validate_query_safety(self):
        """Test query safety validation."""
        executor = MySQLExecutor()
        
        # SELECT query should pass validation
        executor.validate_query_safety(
            sql_query="SELECT * FROM users",
            database_type=DatabaseType.MYSQL,
            bypass_safety_checks=False
        )
        
        # Should not raise exception for SELECT
    
    async def test_execute_with_insert_operation(self):
        """Test execute with INSERT operation."""
        executor = MySQLExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="root",
            password="password",
            database="testdb"
        )
        
        query = "INSERT INTO users (name) VALUES ('Test')"
        
        # Mock MySQL connection and cursor
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_cursor.rowcount = 1
        
        # Set up async context manager for cursor
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_conn.commit = AsyncMock() # commit is async
        
        # Mock connect using side_effect to return mock_conn kw-awaitable
        async def connect_side_effect(*args, **kwargs):
            return mock_conn
        
        # Mock global connection pool manager
        with patch('app.apis.query_executor.services.executors.mysql.get_connection_pool_manager') as mock_get_pool_manager:
            mock_pool_manager = mock_get_pool_manager.return_value
            # Set up async_get_connection to return an async context manager that yields mock_conn
            mock_pool_manager.async_get_connection.return_value.__aenter__.return_value = mock_conn
            
            # Mock _handle_insert to return success
            with patch.object(executor, '_handle_insert', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([], [], 0)
                
                result = await executor.execute(request, query, limit=10)
                
                assert result is not None
                mock_pool_manager.async_get_connection.assert_called_once()
                mock_handle.assert_called_once()

    async def test_execute_with_update_operation(self):
        """Test execute with UPDATE operation."""
        executor = MySQLExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="root",
            password="password",
            database="testdb"
        )
        
        query = "UPDATE users SET name = 'Updated' WHERE id = 1"
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        mock_conn.commit = AsyncMock()
        
        with patch('app.apis.query_executor.services.executors.mysql.get_connection_pool_manager') as mock_get_pool_manager:
            mock_pool_manager = mock_get_pool_manager.return_value
            mock_pool_manager.async_get_connection.return_value.__aenter__.return_value = mock_conn

            with patch.object(executor, '_handle_update', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([], [], 0)
                
                result = await executor.execute(request, query, limit=10)
                assert result is not None
                mock_handle.assert_called_once()
    
    async def test_execute_with_select_operation(self):
        """Test execute with SELECT operation."""
        executor = MySQLExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="root",
            password="password",
            database="testdb"
        )
        
        query = "SELECT * FROM users"
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        with patch('app.apis.query_executor.services.executors.mysql.get_connection_pool_manager') as mock_get_pool_manager:
            mock_pool_manager = mock_get_pool_manager.return_value
            mock_pool_manager.async_get_connection.return_value.__aenter__.return_value = mock_conn

            with patch.object(executor, '_handle_select', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([], [], 0)
                
                result = await executor.execute(request, query, limit=10)
                assert result is not None
                mock_handle.assert_called_once()
    
    async def test_execute_with_unsupported_operation(self):
        """Test execute with unsupported operation."""
        executor = MySQLExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="root",
            password="password",
            database="testdb"
        )
        
        query = "DROP TABLE users"
        
        mock_conn = MagicMock()
        mock_cursor = AsyncMock()
        mock_conn.cursor.return_value.__aenter__.return_value = mock_cursor
        
        with patch('app.apis.query_executor.services.executors.mysql.get_connection_pool_manager') as mock_get_pool_manager:
            mock_pool_manager = mock_get_pool_manager.return_value
            mock_pool_manager.async_get_connection.return_value.__aenter__.return_value = mock_conn

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await executor.execute(request, query, limit=10)
            
            assert "INVALID_QUERY_TYPE" in str(exc_info.value.error_code) or "Unsupported" in str(exc_info.value)
    
    async def test_execute_with_mysql_error(self):
        """Test execute with MySQL error."""
        from asyncmy.errors import MySQLError
        
        executor = MySQLExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="root",
            password="password",
            database="testdb"
        )
        
        query = "SELECT * FROM users"
        
        # Mock MySQL connector to raise error
        with patch('app.apis.query_executor.services.executors.mysql.get_connection_pool_manager') as mock_get_pool_manager:
            mock_pool_manager = mock_get_pool_manager.return_value
            # Make the async context manager raise an error on enter
            mock_pool_manager.async_get_connection.return_value.__aenter__.side_effect = MySQLError(1234, "Connection failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await executor.execute(request, query, limit=10)
            
            assert "MYSQL_ERROR" in str(exc_info.value.error_code) or "mysql" in str(exc_info.value).lower()
    
    async def test_handle_insert(self):
        """Test handle insert."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.rowcount = 1
        mock_conn = MagicMock()
        mock_conn.commit = AsyncMock()
        
        query = "INSERT INTO users (name) VALUES ('Test')"
        
        result, columns, total_count = await executor._handle_insert(mock_cursor, mock_conn, query)
        
        assert len(result) == 1
        assert result[0]["status"] == "success"
        assert result[0]["operation"] == "INSERT"
        assert "rows_affected" in result[0]
        assert columns is not None
        assert total_count == 1
        mock_cursor.execute.assert_called_once_with(query)
        mock_conn.commit.assert_called_once()
    
    async def test_handle_insert_with_mysql_error(self):
        """Test handle insert with MySQL error."""
        from asyncmy.errors import MySQLError
        
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.execute.side_effect = MySQLError(1234, "Insert failed")
        mock_conn = MagicMock()
        
        query = "INSERT INTO users (name) VALUES ('Test')"
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await executor._handle_insert(mock_cursor, mock_conn, query)
        
        assert "MYSQL_INSERT_ERROR" in str(exc_info.value.error_code) or "insert" in str(exc_info.value).lower()
    
    async def test_handle_update(self):
        """Test handle update."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.rowcount = 2
        mock_conn = MagicMock()
        mock_conn.commit = AsyncMock()
        
        query = "UPDATE users SET name = 'Updated' WHERE id = 1"
        
        result, columns, total_count = await executor._handle_update(mock_cursor, mock_conn, query)
        
        assert len(result) == 1
        assert result[0]["status"] == "success"
        assert result[0]["operation"] == "UPDATE"
        assert result[0]["rows_affected"] == 2
        assert columns is not None
        assert total_count == 1
        mock_cursor.execute.assert_called_once_with(query)
        mock_conn.commit.assert_called_once()
    
    async def test_handle_update_with_mysql_error(self):
        """Test handle update with MySQL error."""
        from asyncmy.errors import MySQLError
        
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.execute.side_effect = MySQLError(1234, "Update failed")
        mock_conn = MagicMock()
        
        query = "UPDATE users SET name = 'Updated' WHERE id = 1"
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await executor._handle_update(mock_cursor, mock_conn, query)
        
        assert "MYSQL_UPDATE_ERROR" in str(exc_info.value.error_code) or "update" in str(exc_info.value).lower()
    
    async def test_handle_select(self):
        """Test handle select."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.description = [("id",), ("name",)]
        mock_cursor.fetchall.return_value = [(1, "test1"), (2, "test2")]
        mock_cursor.fetchone.return_value = (2,)  # For count query
        
        query = "SELECT id, name FROM users"
        
        result, columns, total_count = await executor._handle_select(mock_cursor, query, limit=10)
        
        assert len(result) == 2
        assert columns is not None
        assert total_count is not None
        assert mock_cursor.execute.call_count >= 1
    
    async def test_handle_select_with_limit(self):
        """Test handle select with LIMIT."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.description = [("id",), ("name",)]
        mock_cursor.fetchall.return_value = [(1, "test1")]
        mock_cursor.fetchone.return_value = (1,)
        
        query = "SELECT id, name FROM users LIMIT 5"
        
        result, columns, total_count = await executor._handle_select(mock_cursor, query, limit=5)
        
        assert len(result) == 1
        assert columns is not None
        # Query should not have LIMIT added since it already has one
        # Check that execute was called with original query
        assert any("LIMIT 5" in str(call) for call in mock_cursor.execute.call_args_list)
    
    async def test_handle_select_without_limit(self):
        """Test handle select without LIMIT."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.description = [("id",), ("name",)]
        mock_cursor.fetchall.return_value = [(1, "test1")]
        mock_cursor.fetchone.return_value = (1,)
        
        query = "SELECT id, name FROM users"
        
        result, columns, total_count = await executor._handle_select(mock_cursor, query, limit=10)
        
        assert len(result) == 1
        assert columns is not None
        # Query should have LIMIT added
        assert any("LIMIT 10" in str(call) for call in mock_cursor.execute.call_args_list)
    
    async def test_handle_select_count_error(self):
        """Test handle select with count query error."""
        executor = MySQLExecutor()
        
        mock_cursor = AsyncMock()
        mock_cursor.description = [("id",), ("name",)]
        mock_cursor.fetchall.return_value = [(1, "test1")]
        
        # Count query fails, but main query succeeds
        async def execute_side_effect(query, *args):
            if "COUNT(*)" in str(query):
                raise Exception("Count failed")
            return None
        
        mock_cursor.execute.side_effect = execute_side_effect
        
        query = "SELECT id, name FROM users"
        
        # Should handle count error gracefully
        result, columns, total_count = await executor._handle_select(mock_cursor, query, limit=10)
        
        # Should still return results even if count fails
        assert len(result) == 1
        assert columns is not None
        # total_count should fallback to len(results)
        assert total_count == 1
