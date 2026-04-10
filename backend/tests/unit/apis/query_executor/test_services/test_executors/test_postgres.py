"""
Unit tests for app.apis.query_executor.services.executors.postgres module.

Tests PostgresExecutor functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from app.apis.query_executor.services.executors.postgres import PostgresExecutor
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException
import asyncpg


@pytest.mark.unit
class TestPostgresExecutor:
    """Unit tests for PostgresExecutor."""
    
    def test_postgres_executor_initialization(self):
        """Test PostgresExecutor initialization."""
        executor = PostgresExecutor()
        
        assert executor is not None
        assert hasattr(executor, 'logger')
    
    def test_postgres_executor_has_execute_method(self):
        """Test that PostgresExecutor has execute method."""
        executor = PostgresExecutor()
        
        assert hasattr(executor, 'execute')
        assert callable(executor.execute)
    
    def test_postgres_executor_validate_query_safety(self):
        """Test query safety validation."""
        executor = PostgresExecutor()
        
        # SELECT query should pass validation
        executor.validate_query_safety(
            sql_query="SELECT * FROM users",
            database_type=DatabaseType.POSTGRESQL,
            bypass_safety_checks=False
        )
        
        # Should not raise exception for SELECT
    
    @pytest.mark.asyncio
    async def test_handle_insert_success(self):
        """Test _handle_insert success (lines 149-168)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        # asyncpg execute returns string like "INSERT 0 1"
        mock_conn.execute.return_value = "INSERT 0 1"
        
        result, columns, total = await executor._handle_insert(mock_conn, "INSERT INTO users (name) VALUES ('Test')")
        
        assert len(result) > 0
        assert result[0]['status'] == 'success'
        assert result[0]['rows_affected'] == 1
        assert 'status' in columns
    
    @pytest.mark.asyncio
    async def test_handle_insert_error(self):
        """Test _handle_insert with error (lines 170-171)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = asyncpg.PostgresError("Insert error")
        
        from app.apis.query_executor.services.executors.base import ExecutorError
        with pytest.raises(ExecutorError):
            await executor._handle_insert(mock_conn, "INSERT INTO users (name) VALUES ('Test')")
    
    @pytest.mark.asyncio
    async def test_handle_update_success(self):
        """Test _handle_update success (lines 187-206)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        # asyncpg execute returns string like "UPDATE 2"
        mock_conn.execute.return_value = "UPDATE 2"
        
        result, columns, total = await executor._handle_update(mock_conn, "UPDATE users SET name = 'Updated' WHERE id = 1")
        
        assert len(result) > 0
        assert result[0]['status'] == 'success'
        assert result[0]['rows_affected'] == 2
        assert 'status' in columns
    
    @pytest.mark.asyncio
    async def test_handle_update_error(self):
        """Test _handle_update with error (lines 208-209)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        mock_conn.execute.side_effect = asyncpg.PostgresError("Update error")
        
        from app.apis.query_executor.services.executors.base import ExecutorError
        with pytest.raises(ExecutorError):
            await executor._handle_update(mock_conn, "UPDATE users SET name = 'Updated' WHERE id = 1")
    
    @pytest.mark.asyncio
    async def test_handle_select_with_count(self):
        """Test _handle_select with count query (lines 224-233)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        
        # asyncpg fetch return list of dict-like records
        mock_conn.fetch.return_value = [{'id': 1, 'name': 'Test'}, {'id': 2, 'name': 'Test2'}]
        # fetchval returns single value (count)
        mock_conn.fetchval.return_value = 10
        
        with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.convert_to_count_query', return_value="SELECT COUNT(*) FROM users"):
            # Need to mock generate_unique_column_names because fetch returns dicts which have keys
            with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.generate_unique_column_names') as mock_unique:
                mock_unique.side_effect = lambda cols, query: cols # identity
                
                results, columns, total = await executor._handle_select(mock_conn, "SELECT * FROM users", limit=10)
                
                assert total == 10
                assert len(results) == 2
    
    @pytest.mark.asyncio
    async def test_handle_select_without_count(self):
        """Test _handle_select without count query (lines 232-233, 257-258)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        mock_conn.fetch.return_value = [{'id': 1, 'name': 'Test'}, {'id': 2, 'name': 'Test2'}]
        # fetchval will return None if count query fails or returns nothing
        mock_conn.fetchval.return_value = None
        
        with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.convert_to_count_query', return_value=None):
             with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.generate_unique_column_names') as mock_unique:
                mock_unique.side_effect = lambda cols, query: cols
                results, columns, total = await executor._handle_select(mock_conn, "SELECT * FROM users", limit=10)
                
                assert total == 2
                assert len(results) == 2
    
    @pytest.mark.asyncio
    async def test_handle_select_with_limit(self):
        """Test _handle_select with LIMIT in query (lines 236-238)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        mock_conn.fetch.return_value = [{'id': 1}]
        
        with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.convert_to_count_query', return_value=None):
            with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.generate_unique_column_names') as mock_unique:
                mock_unique.side_effect = lambda cols, query: cols
                
                results, columns, total = await executor._handle_select(mock_conn, "SELECT * FROM users LIMIT 5", limit=10)
                
                # Verify LIMIT check logic (implementation adds LIMIT if not present)
                # In this case it shouldn't add it or should respect existing.
                call_args = mock_conn.fetch.call_args
                assert "LIMIT 10" not in call_args[0][0] # Should NOT add LIMIT 10 if LIMIT 5 is there? 
                # Wait, implementation: if 'LIMIT' not in query_upper: append limit.
                # So if LIMIT is there, it leaves it alone.
                
                assert len(results) >= 0
    
    @pytest.mark.asyncio
    async def test_handle_select_without_limit(self):
        """Test _handle_select without LIMIT in query (lines 237-238)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        mock_conn.fetch.return_value = [{'id': 1}]
        
        with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.convert_to_count_query', return_value=None):
            with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.generate_unique_column_names') as mock_unique:
                mock_unique.side_effect = lambda cols, query: cols
                
                results, columns, total = await executor._handle_select(mock_conn, "SELECT * FROM users", limit=10)
                
                # Should add LIMIT
                call_args = mock_conn.fetch.call_args
                assert "LIMIT 10" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_handle_select_with_duplicate_columns(self):
        """Test _handle_select with duplicate columns (lines 244-254)."""
        executor = PostgresExecutor()
        mock_conn = AsyncMock()
        # Mock result where we have duplicate columns. 
        # In asyncpg, records behave like mappings, keys must be unique in dict, but Record allows duplicates?
        # Creating a custom object to simulate key behavior if needed, or simply trusting SQLUtils.generate_unique_column_names logic is tested elsewhere.
        # But here we mocking fetch returning a list of objects.
        # If we return a dict, keys are unique.
        # Implementation extracts keys from first row: `column_names = list(rows[0].keys())`
        # Safe to assume for this test we can return a mock that returns keys with duplicates?
        
        mock_row = MagicMock()
        mock_row.keys.return_value = ['id', 'id', 'name']
        # __getitem__ behavior for row['id']
        def getitem(name):
            if name == 'id': return 1
            if name == 'name': return 'Test'
            return None
        mock_row.__getitem__ = Mock(side_effect=getitem)
        
        mock_conn.fetch.return_value = [mock_row]
        
        with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.convert_to_count_query', return_value=None):
            with patch('app.apis.query_executor.services.executors.postgres.SQLUtils.generate_unique_column_names', return_value=['id', 'id_1', 'name']):
                results, columns, total = await executor._handle_select(mock_conn, "SELECT u.id, o.id, u.name FROM users u, orders o", limit=10)
                
                assert len(columns) == 3
                assert 'id_1' in columns
    
    @pytest.mark.asyncio
    async def test_execute_insert_operation(self):
        """Test execute with INSERT operation (lines 74-76)."""
        executor = PostgresExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="postgres",
            password="password",
            database="testdb"
        )
        
        mock_conn = AsyncMock()
        
        with patch('app.apis.query_executor.services.executors.postgres.get_connection_pool_manager') as mock_get_pool:
            mock_pool = mock_get_pool.return_value
            mock_pool.async_get_connection.return_value.__aenter__.return_value = mock_conn
            
            with patch.object(executor, '_handle_insert', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([{'status': 'success'}], [], 1)
                
                result, columns, total = await executor.execute(request, "INSERT INTO users (name) VALUES ('Test')", limit=10, bypass_safety_checks=True)
                
                assert len(result) > 0
                mock_handle.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_select_operation(self):
        """Test execute with SELECT operation (lines 78-80)."""
        executor = PostgresExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="postgres",
            password="password",
            database="testdb"
        )
        
        mock_conn = AsyncMock()
        
        with patch('app.apis.query_executor.services.executors.postgres.get_connection_pool_manager') as mock_get_pool:
            mock_pool = mock_get_pool.return_value
            mock_pool.async_get_connection.return_value.__aenter__.return_value = mock_conn
            
            with patch.object(executor, '_handle_select', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([], [], 0)
                
                result, columns, total = await executor.execute(request, "SELECT * FROM users", limit=10)
                
                assert len(result) >= 0
                mock_handle.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_update_operation(self):
        """Test execute with UPDATE operation (lines 82-84)."""
        executor = PostgresExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="postgres",
            password="password",
            database="testdb"
        )
        
        mock_conn = AsyncMock()
        
        with patch('app.apis.query_executor.services.executors.postgres.get_connection_pool_manager') as mock_get_pool:
            mock_pool = mock_get_pool.return_value
            mock_pool.async_get_connection.return_value.__aenter__.return_value = mock_conn
            
            with patch.object(executor, '_handle_update', new_callable=AsyncMock) as mock_handle:
                mock_handle.return_value = ([{'status': 'success'}], [], 1)
                
                result, columns, total = await executor.execute(request, "UPDATE users SET name = 'Updated' WHERE id = 1", limit=10, bypass_safety_checks=True)
                
                assert len(result) > 0
                mock_handle.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_unsupported_operation(self):
        """Test execute with unsupported operation (lines 86-90)."""
        executor = PostgresExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="postgres",
            password="password",
            database="testdb"
        )
        
        mock_conn = AsyncMock()
        
        with patch('app.apis.query_executor.services.executors.postgres.get_connection_pool_manager') as mock_get_pool:
            mock_pool = mock_get_pool.return_value
            mock_pool.async_get_connection.return_value.__aenter__.return_value = mock_conn

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await executor.execute(request, "DELETE FROM users WHERE id = 1", limit=10, bypass_safety_checks=True)
            
            assert "Unsupported query type" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_execute_psycopg2_error(self):
        """Test execute with asyncpg error (lines 92-102)."""
        executor = PostgresExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="postgres",
            password="password",
            database="testdb"
        )
        
        with patch('app.apis.query_executor.services.executors.postgres.get_connection_pool_manager') as mock_get_pool:
            mock_pool = mock_get_pool.return_value
            mock_pool.async_get_connection.return_value.__aenter__.side_effect = asyncpg.PostgresError("Database error")
            
            with pytest.raises(DatabaseConnectionException):
                await executor.execute(request, "SELECT * FROM users", limit=10)
    
    # Removed test_execute_rollback_error because asyncpg handles transaction rollback automatically
    # or explicitly if using transactions. The current implementation of execute does not use explicit transactions block
    # inside execute method (it uses one-off queries or implicit transactions). 

