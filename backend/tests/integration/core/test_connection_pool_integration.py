"""
Integration tests for connection pool module.

Tests connection pool integration with database drivers.
"""

import pytest
from unittest.mock import Mock, patch
from app.core.connection_pool import (
    DatabaseConnectionPool,
    get_connection_pool_manager
)


@pytest.mark.integration
class TestConnectionPoolIntegration:
    """Integration tests for connection pool."""
    
    def test_connection_pool_manager_singleton_integration(self):
        """Test that connection pool manager is a singleton across integration."""
        import app.core.connection_pool
        app.core.connection_pool._connection_pool_manager = None
        
        manager1 = get_connection_pool_manager()
        manager2 = get_connection_pool_manager()
        
        assert manager1 is manager2
        assert isinstance(manager1, DatabaseConnectionPool)
    
    def test_pool_creation_and_reuse_integration(self):
        """Test pool creation and reuse in integration scenario."""
        pool = DatabaseConnectionPool()
        
        connection_params = {
            "host": "localhost",
            "port": 5432,
            "database": "testdb",
            "user": "testuser",
            "password": "testpass"
        }
        
        with patch('app.core.connection_pool.PSYCOPG2_AVAILABLE', True):
            with patch('app.core.connection_pool.pool') as mock_pool_module:
                mock_pool_obj = Mock()
                mock_pool_module.SimpleConnectionPool.return_value = mock_pool_obj
                
                # Get pool multiple times
                pool1 = pool.get_pool('postgresql', connection_params)
                pool2 = pool.get_pool('postgresql', connection_params)
                
                # Should reuse same pool
                assert pool1 is pool2
                assert mock_pool_module.SimpleConnectionPool.call_count == 1
    
    def test_connection_lifecycle_integration(self):
        """Test connection lifecycle in integration."""
        pool = DatabaseConnectionPool()
        
        mock_pool = Mock()
        mock_conn = Mock()
        mock_pool.getconn.return_value = mock_conn
        mock_pool.putconn = Mock()
        
        with patch.object(pool, 'get_pool', return_value=mock_pool):
            # Use connection in context manager
            with pool.get_connection('postgresql', {}):
                # Simulate using connection
                assert mock_conn is not None
            
            # Connection should be returned
            mock_pool.putconn.assert_called_once_with(mock_conn)
    
    def test_multiple_pools_integration(self):
        """Test managing multiple pools in integration."""
        pool = DatabaseConnectionPool()
        
        postgres_params = {
            "host": "localhost",
            "port": 5432,
            "database": "postgres_db",
            "user": "user1",
            "password": "pass1"
        }
        
        mysql_params = {
            "host": "localhost",
            "port": 3306,
            "database": "mysql_db",
            "user": "user2",
            "password": "pass2"
        }
        
        with patch('app.core.connection_pool.PSYCOPG2_AVAILABLE', True):
            with patch('app.core.connection_pool.MYSQL_AVAILABLE', True):
                with patch('app.core.connection_pool.pool') as mock_pg_pool:
                    with patch('app.core.connection_pool.pooling') as mock_mysql_pool:
                        mock_pg_pool_obj = Mock()
                        mock_mysql_pool_obj = Mock()
                        mock_pg_pool.SimpleConnectionPool.return_value = mock_pg_pool_obj
                        mock_mysql_pool.MySQLConnectionPool.return_value = mock_mysql_pool_obj
                        
                        pg_pool = pool.get_pool('postgresql', postgres_params)
                        mysql_pool = pool.get_pool('mysql', mysql_params)
                        
                        # Should have different pools
                        assert pg_pool is not mysql_pool
                        assert mock_pg_pool.SimpleConnectionPool.call_count == 1
                        assert mock_mysql_pool.MySQLConnectionPool.call_count == 1
    
    def test_pool_cleanup_integration(self):
        """Test pool cleanup in integration."""
        pool = DatabaseConnectionPool()
        
        mock_pool = Mock()
        mock_pool.closeall = Mock()
        
        with patch('app.core.connection_pool.pool') as mock_pool_module:
            mock_pool_module.SimpleConnectionPool = type(mock_pool)
            pool._pools['test_key'] = mock_pool
            
            pool.close_all_pools()
            
            assert len(pool._pools) == 0
            mock_pool.closeall.assert_called_once()
    
    def test_connection_error_handling_integration(self):
        """Test connection error handling in integration."""
        pool = DatabaseConnectionPool()
        
        mock_pool = Mock()
        mock_pool.getconn.side_effect = Exception("Connection error")
        mock_pool.putconn = Mock()
        
        with patch.object(pool, 'get_pool', return_value=mock_pool):
            with pytest.raises(Exception) as exc_info:
                with pool.get_connection('postgresql', {}):
                    pass
            
            assert "Connection error" in str(exc_info.value)
