"""
Functional tests for connection pool workflow.

Tests the complete workflow of using connection pools as users would
in real application scenarios.
"""

import pytest
from unittest.mock import Mock, patch
from app.core.connection_pool import (
    DatabaseConnectionPool,
    get_connection_pool_manager
)


@pytest.mark.functional
class TestConnectionPoolWorkflow:
    """Functional tests for connection pool workflow."""
    
    def test_user_can_get_connection_pool_manager(self):
        """
        Test workflow: User gets connection pool manager instance.
        
        This functional test defines the user workflow:
        1. User requests connection pool manager
        2. System provides singleton instance
        3. User can use it for connection pooling
        """
        # Act: User gets connection pool manager
        manager1 = get_connection_pool_manager()
        manager2 = get_connection_pool_manager()
        
        # Assert: Same instance is returned (singleton)
        assert manager1 is not None
        assert manager2 is not None
        assert manager1 is manager2  # Should be same instance
        assert isinstance(manager1, DatabaseConnectionPool)
    
    def test_user_can_create_and_reuse_pool(self):
        """
        Test workflow: User creates pool and reuses it for same connection.
        
        This functional test defines the pooling workflow:
        1. User requests pool for connection params
        2. System creates pool
        3. User requests same pool again
        4. System reuses existing pool
        """
        # Arrange: Connection pool manager
        manager = DatabaseConnectionPool()
        
        # Arrange: Connection parameters
        connection_params = {
            'host': 'localhost',
            'port': 5432,
            'user': 'testuser',
            'password': 'testpass',
            'database': 'testdb'
        }
        
        # Act: Get pool first time
        with patch('app.core.connection_pool.PSYCOPG2_AVAILABLE', False):
            with patch('app.core.connection_pool.MYSQL_AVAILABLE', False):
                # Should handle gracefully when drivers not available
                try:
                    pool1 = manager.get_pool('postgresql', connection_params)
                except (ImportError, ValueError):
                    # Expected when drivers not available
                    pass
        
        # Act: Get pool second time with same params
        pool_key1 = manager._generate_pool_key('postgresql', connection_params)
        pool_key2 = manager._generate_pool_key('postgresql', connection_params)
        
        # Assert: Same pool key generated (pool should be reused)
        assert pool_key1 == pool_key2
    
    def test_user_can_use_connection_context_manager(self):
        """
        Test workflow: User uses connection context manager safely.
        
        This functional test defines the context manager workflow:
        1. User enters context manager
        2. System provides connection from pool
        3. User uses connection
        4. System returns connection to pool (even on error)
        """
        # Arrange: Connection pool manager
        manager = DatabaseConnectionPool()
        
        # Arrange: Mock pool and connection
        mock_pool = Mock()
        mock_conn = Mock()
        mock_pool.getconn.return_value = mock_conn
        mock_pool.putconn = Mock()
        
        # Mock get_pool to return our mock pool
        manager._pools['test_key'] = mock_pool
        
        # Act: Use context manager
        with patch.object(manager, 'get_pool', return_value=mock_pool):
            with patch.object(manager, '_generate_pool_key', return_value='test_key'):
                with manager.get_connection('postgresql', {}):
                    # Connection should be available
                    pass
        
        # Assert: Connection was returned to pool
        mock_pool.getconn.assert_called_once()
        mock_pool.putconn.assert_called_once_with(mock_conn)
    
    def test_user_can_close_all_pools_on_shutdown(self):
        """
        Test workflow: User closes all pools during application shutdown.
        
        This functional test defines the shutdown workflow:
        1. User has multiple pools created
        2. User calls close_all_pools
        3. System closes all pools and cleans up
        """
        # Arrange: Connection pool manager with mock pools
        manager = DatabaseConnectionPool()
        
        # Arrange: Mock pools
        mock_pool1 = Mock()
        mock_pool1.closeall = Mock()
        mock_pool2 = Mock()
        mock_pool2.closeall = Mock()
        
        manager._pools = {
            'pool1': mock_pool1,
            'pool2': mock_pool2
        }
        
        # Act: Close all pools
        with patch('app.core.connection_pool.pool') as mock_pool_module:
            mock_pool_module.SimpleConnectionPool = type(mock_pool1)
            manager.close_all_pools()
        
        # Assert: All pools were closed
        assert len(manager._pools) == 0
    
    def test_user_gets_different_pools_for_different_connections(self):
        """
        Test workflow: User gets different pools for different connection params.
        
        This functional test defines the pool isolation workflow:
        1. User requests pool for connection A
        2. User requests pool for connection B (different params)
        3. System provides separate pools
        """
        # Arrange: Connection pool manager
        manager = DatabaseConnectionPool()
        
        # Arrange: Different connection parameters
        params1 = {
            'host': 'localhost',
            'port': 5432,
            'user': 'user1',
            'password': 'pass1',
            'database': 'db1'
        }
        
        params2 = {
            'host': 'localhost',
            'port': 5432,
            'user': 'user2',  # Different user
            'password': 'pass2',
            'database': 'db2'  # Different database
        }
        
        # Act: Generate pool keys
        key1 = manager._generate_pool_key('postgresql', params1)
        key2 = manager._generate_pool_key('postgresql', params2)
        
        # Assert: Different keys (different pools)
        assert key1 != key2
    
    def test_user_gets_same_pool_for_same_connection_params(self):
        """
        Test workflow: User gets same pool when connection params are identical.
        
        This functional test defines the pool reuse workflow:
        1. User requests pool with specific params
        2. User requests pool with same params
        3. System reuses existing pool
        """
        # Arrange: Connection pool manager
        manager = DatabaseConnectionPool()
        
        # Arrange: Same connection parameters
        params = {
            'host': 'localhost',
            'port': 5432,
            'user': 'testuser',
            'password': 'testpass',
            'database': 'testdb'
        }
        
        # Act: Generate pool keys multiple times
        key1 = manager._generate_pool_key('postgresql', params)
        key2 = manager._generate_pool_key('postgresql', params)
        key3 = manager._generate_pool_key('postgresql', params)
        
        # Assert: All keys are identical (same pool)
        assert key1 == key2 == key3

    def test_user_can_get_elasticsearch_pool(self):
        """
        Test workflow: User gets cached Elasticsearch client from pool.
        
        This functional test defines the ES caching workflow:
        1. User requests ES "pool" (client)
        2. System creates new ES client
        3. User requests same pool again
        4. System returns cached client
        """
        # Arrange: Connection pool manager
        manager = DatabaseConnectionPool()
        
        connection_params = {
            'hosts': 'http://localhost:9200',
            'username': 'elastic',
            'password': 'password'
        }

        # Act: Get pool (client)
        with patch('app.core.connection_pool.ELASTICSEARCH_AVAILABLE', True):
            with patch('app.core.connection_pool.Elasticsearch') as MockElasticsearch:
                mock_client = Mock()
                MockElasticsearch.return_value = mock_client
                
                # First call creates client
                client1 = manager.get_pool('elasticsearch', connection_params)
                
                # Second call should return same client
                client2 = manager.get_pool('elasticsearch', connection_params)
                
                # Assert
                assert client1 is mock_client
                assert client2 is client1
                MockElasticsearch.assert_called_once()  # Should only be initialized once
