"""
Database Connection Pool Manager

This module provides connection pooling for external database connections
(PostgreSQL, MySQL) to improve performance and prevent connection exhaustion.

Features:
- Thread-safe connection pool management
- Automatic pool creation and reuse
- Context manager support for safe connection handling
- Support for PostgreSQL and MySQL connection pools
"""

import threading
import logging
import hashlib
import json
from typing import Dict, Any, Optional
from contextlib import contextmanager, asynccontextmanager

try:
    import psycopg2
    from psycopg2 import pool
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    psycopg2 = None
    pool = None

try:
    import mysql.connector
    from mysql.connector import pooling
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    mysql = None
    pooling = None

try:
    import asyncmy
    ASYNC_MYSQL_AVAILABLE = True
except ImportError:
    ASYNC_MYSQL_AVAILABLE = False
    asyncmy = None

try:
    import asyncpg
    ASYNC_POSTGRES_AVAILABLE = True
except ImportError:
    ASYNC_POSTGRES_AVAILABLE = False
    asyncpg = None

try:
    from elasticsearch import Elasticsearch
    ELASTICSEARCH_AVAILABLE = True
except ImportError:
    ELASTICSEARCH_AVAILABLE = False
    Elasticsearch = None

from app.core.settings import settings

logger = logging.getLogger(__name__)


class DatabaseConnectionPool:
    """
    Manages connection pools for external databases (PostgreSQL, MySQL).
    
    This class provides thread-safe connection pooling to:
    - Reuse connections instead of creating new ones
    - Limit the number of concurrent connections
    - Prevent connection exhaustion
    - Improve performance under load
    
    Attributes:
        _pools: Dictionary of connection pools keyed by pool key
        _lock: Thread lock for pool operations
    """
    
    def __init__(self):
        """Initialize the connection pool manager."""
        self._pools: Dict[str, Any] = {}
        self._lock = threading.Lock()
        self.logger = logger
    
    def _generate_pool_key(self, db_type: str, connection_params: dict) -> str:
        """
        Generate a unique key for a connection pool.
        
        Args:
            db_type: Database type (postgresql, mysql)
            connection_params: Connection parameters dictionary
            
        Returns:
            str: Unique pool key based on connection parameters
        """
        # Create a hash of connection parameters to identify unique connections
        # Exclude password from hash for security, but include it in the key
        key_data = {
            'db_type': db_type,
            'host': connection_params.get('host') or str(connection_params.get('hosts', '')),
            'port': connection_params.get('port', ''),
            'database': connection_params.get('database') or connection_params.get('dbname', ''),
            'user': connection_params.get('user') or connection_params.get('username') or (connection_params.get('basic_auth')[0] if connection_params.get('basic_auth') else ''),
            # Include password in hash to create separate pools for different credentials
            'password': connection_params.get('password') or (connection_params.get('basic_auth')[1] if connection_params.get('basic_auth') else ''),
        }
        
        # Create deterministic hash
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_string.encode()).hexdigest()[:16]
    
    def get_pool(self, db_type: str, connection_params: dict) -> Any:
        """
        Get or create a connection pool for the given database type and parameters.
        
        Args:
            db_type: Database type ('postgresql' or 'mysql')
            connection_params: Connection parameters dictionary
            
        Returns:
            Connection pool object (psycopg2.pool.SimpleConnectionPool or mysql.connector.pooling.MySQLConnectionPool)
            
        Raises:
            ValueError: If database type is not supported
            ImportError: If required database driver is not installed
        """
        pool_key = self._generate_pool_key(db_type, connection_params)
        
        with self._lock:
            if pool_key not in self._pools:
                if db_type == "postgresql":
                    if not PSYCOPG2_AVAILABLE:
                        raise ImportError(
                            "psycopg2 is required for PostgreSQL connection pooling. "
                            "Install with: pip install psycopg2-binary"
                        )
                    
                    # Create PostgreSQL connection pool
                    minconn = 2  # Minimum connections to maintain
                    maxconn = settings.DB_POOL_SIZE
                    
                    # Prepare connection parameters for psycopg2
                    pg_params = {
                        'host': connection_params.get('host'),
                        'port': connection_params.get('port'),
                        'user': connection_params.get('user') or connection_params.get('username'),
                        'password': connection_params.get('password'),
                        'database': connection_params.get('database') or connection_params.get('dbname'),
                        'connect_timeout': connection_params.get('connect_timeout', settings.DB_CONNECT_TIMEOUT),
                    }
                    
                    # Add SSL parameters if present
                    if 'sslmode' in connection_params:
                        pg_params['sslmode'] = connection_params['sslmode']
                    
                    try:
                        self._pools[pool_key] = pool.SimpleConnectionPool(
                            minconn=minconn,
                            maxconn=maxconn,
                            **pg_params
                        )
                        self.logger.info(
                            f"Created PostgreSQL connection pool: "
                            f"host={pg_params['host']}, "
                            f"database={pg_params['database']}, "
                            f"minconn={minconn}, maxconn={maxconn}"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to create PostgreSQL connection pool: {e}")
                        raise
                
                elif db_type == "mysql":
                    if not MYSQL_AVAILABLE:
                        raise ImportError(
                            "mysql-connector-python is required for MySQL connection pooling. "
                            "Install with: pip install mysql-connector-python"
                        )
                    
                    # Create MySQL connection pool
                    pool_name = f"mysql_pool_{pool_key}"
                    
                    # Prepare connection parameters for mysql.connector
                    # Note: MySQL uses 'connection_timeout' (not 'connect_timeout')
                    mysql_params = {
                        'host': connection_params.get('host'),
                        'port': connection_params.get('port'),
                        'user': connection_params.get('user') or connection_params.get('username'),
                        'password': connection_params.get('password'),
                        'database': connection_params.get('database') or connection_params.get('dbname'),
                        'connection_timeout': connection_params.get('connection_timeout') or connection_params.get('connect_timeout', settings.DB_CONNECT_TIMEOUT),
                    }
                    
                    # Add SSL parameters if present (required for SkySQL and other cloud providers)
                    if 'ssl_disabled' in connection_params:
                        mysql_params['ssl_disabled'] = connection_params['ssl_disabled']
                    if 'ssl_ca' in connection_params:
                        mysql_params['ssl_ca'] = connection_params['ssl_ca']
                    if 'ssl_verify_cert' in connection_params:
                        mysql_params['ssl_verify_cert'] = connection_params['ssl_verify_cert']
                    if 'ssl_verify_identity' in connection_params:
                        mysql_params['ssl_verify_identity'] = connection_params['ssl_verify_identity']
                    if 'tls_versions' in connection_params:
                        mysql_params['tls_versions'] = connection_params['tls_versions']
                    
                    try:
                        self._pools[pool_key] = pooling.MySQLConnectionPool(
                            pool_name=pool_name,
                            pool_size=settings.DB_POOL_SIZE,
                            pool_reset_session=True,
                            **mysql_params
                        )
                        self.logger.info(
                            f"Created MySQL connection pool: "
                            f"host={mysql_params['host']}, "
                            f"database={mysql_params['database']}, "
                            f"pool_size={settings.DB_POOL_SIZE}"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to create MySQL connection pool: {e}")
                        raise

                elif db_type == "elasticsearch":
                    if not ELASTICSEARCH_AVAILABLE:
                        raise ImportError(
                            "elasticsearch is required for Elasticsearch connection pooling. "
                            "Install with: pip install elasticsearch"
                        )

                    try:
                        # Elasticsearch client manages its own connection pool
                        # We just cache the client instance
                        self._pools[pool_key] = Elasticsearch(**connection_params)
                        self.logger.info(
                            f"Created cached Elasticsearch client: "
                            f"hosts={connection_params.get('hosts')}"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to create Elasticsearch client: {e}")
                        raise
                
                else:
                    raise ValueError(f"Unsupported database type for pooling: {db_type}")
            
            return self._pools[pool_key]

    async def get_async_pool(self, db_type: str, connection_params: dict) -> Any:
        """
        Get or create an async connection pool.
        
        Args:
            db_type: Database type ('mysql')
            connection_params: Connection parameters dictionary
            
        Returns:
            Async connection pool
        """
        pool_key = self._generate_pool_key(db_type, connection_params)
        
        # Check if pool exists (quick check)
        if pool_key in self._pools:
            return self._pools[pool_key]
            
        if db_type == "mysql":
            if not ASYNC_MYSQL_AVAILABLE:
                raise ImportError(
                    "asyncmy is required for Async MySQL connection pooling. "
                    "Install with: pip install asyncmy"
                )
            
            # Prepare parameters
            mysql_params = {
                'host': connection_params.get('host'),
                'port': connection_params.get('port'),
                'user': connection_params.get('user') or connection_params.get('username'),
                'password': connection_params.get('password'),
                'db': connection_params.get('database') or connection_params.get('dbname'),
                'autocommit': connection_params.get('autocommit', True),
                'pool_recycle': 3600,
            }
            
            # Handle SSL
            # asyncmy uses 'ssl' parameter which can be a dict or SSLContext
            # For simplicity if ssl_disabled is False, we might pass ssl context or just let it handle
            # SkySQL might need specific handling, but basic config first
            
            # Add SSL/TLS context if present in connection_params
            if 'ssl' in connection_params:
                mysql_params['ssl'] = connection_params['ssl']
                
            # Add other MySQL specific params
            if 'charset' in connection_params:
                mysql_params['charset'] = connection_params['charset']
                
            if 'use_unicode' in connection_params:
                mysql_params['use_unicode'] = connection_params['use_unicode']
            
            # Add connect_timeout (asyncmy uses connect_timeout)
            if 'connection_timeout' in connection_params:
                mysql_params['connect_timeout'] = connection_params['connection_timeout']
            elif 'connect_timeout' in connection_params:
                # Handle case where config uses connect_timeout directly (from create_connection_config)
                mysql_params['connect_timeout'] = connection_params['connect_timeout']
                
            try:
                # Create pool (async operation)
                pool = await asyncmy.create_pool(
                    minsize=1,
                    maxsize=settings.DB_POOL_SIZE,
                    **mysql_params
                )
                
                self._pools[pool_key] = pool
                self.logger.info(
                        f"Created Async MySQL pool: {mysql_params['host']}/{mysql_params['db']}"
                )
            except Exception as e:
                self.logger.error(f"Failed to create Async MySQL pool: {e}")
                raise
                
        else:
            if db_type == "postgresql":
                if not ASYNC_POSTGRES_AVAILABLE:
                    raise ImportError(
                        "asyncpg is required for Async PostgreSQL connection pooling. "
                        "Install with: pip install asyncpg"
                    )
                
                # Prepare parameters
                pg_params = {
                    'host': connection_params.get('host'),
                    'port': connection_params.get('port'),
                    'user': connection_params.get('user') or connection_params.get('username'),
                    'password': connection_params.get('password'),
                    'database': connection_params.get('database') or connection_params.get('dbname'),
                    'min_size': 2,
                    'max_size': settings.DB_POOL_SIZE,
                }

                # Handle timeout
                if 'timeout' in connection_params:
                     pg_params['command_timeout'] = connection_params['timeout']
                elif 'connect_timeout' in connection_params:
                     pg_params['command_timeout'] = connection_params['connect_timeout']

                # Handle SSL (asyncpg uses 'ssl' parameter: 'require', 'prefer', 'disable')
                # Our connection_params usually comes from 'request.ssl' (bool) or similar
                # Adapting logic from PostgresExecutor._connect which uses 'require' or 'prefer'
                if 'ssl' in connection_params:
                     # If it's a specific string mode, pass it
                     if isinstance(connection_params['ssl'], str):
                         pg_params['ssl'] = connection_params['ssl']
                     # If boolean True, default to 'require' (safe default for cloud)
                     elif connection_params['ssl'] is True:
                         pg_params['ssl'] = 'require'
                     # If boolean False, asyncpg defaults to disabling or 'prefer' depending on setup
                     # but let's be explicit if needed, or omit if False to standard behavior
                     elif connection_params['ssl'] is False:
                         pg_params['ssl'] = 'disable'

                try:
                    pool = await asyncpg.create_pool(**pg_params)
                    self._pools[pool_key] = pool
                    self.logger.info(
                        f"Created Async PostgreSQL pool: {pg_params['host']}/{pg_params['database']}"
                    )
                except Exception as e:
                    self.logger.error(f"Failed to create Async PostgreSQL pool: {e}")
                    raise

            else:
                 raise ValueError(f"Unsupported database type for async pooling: {db_type}")
             
        return self._pools[pool_key]
    
    @contextmanager
    def get_connection(self, db_type: str, connection_params: dict):
        """
        Get a connection from the pool using a context manager.
        
        This ensures the connection is properly returned to the pool even if
        an exception occurs.
        
        Args:
            db_type: Database type ('postgresql' or 'mysql')
            connection_params: Connection parameters dictionary
            
        Yields:
            Database connection object
            
        Example:
            >>> pool_manager = DatabaseConnectionPool()
            >>> with pool_manager.get_connection("postgresql", params) as conn:
            ...     cursor = conn.cursor()
            ...     cursor.execute("SELECT 1")
        """
        pool_obj = self.get_pool(db_type, connection_params)
        conn = None
        
        try:
            if db_type == "postgresql":
                conn = pool_obj.getconn()
            elif db_type == "mysql":
                conn = pool_obj.get_connection()
            elif db_type == "elasticsearch":
                # For Elasticsearch, the pool/client IS the connection object we want to use
                conn = pool_obj
            else:
                raise ValueError(f"Unsupported database type: {db_type}")
            
            yield conn
        
        finally:
            if conn:
                try:
                    if db_type == "postgresql":
                        pool_obj.putconn(conn)
                    elif db_type == "mysql":
                        conn.close()  # MySQL pool handles connection return automatically
                    elif db_type == "elasticsearch":
                        # Elasticsearch client is reused, don't close it
                        pass
                except Exception as e:
                    self.logger.error(f"Error returning connection to pool: {e}")

    @asynccontextmanager
    async def async_get_connection(self, db_type: str, connection_params: dict):
        """
        Get an async connection from the pool.
        """
        pool_obj = await self.get_async_pool(db_type, connection_params)
        conn = None
        try:
            if db_type == "mysql":
                async with pool_obj.acquire() as conn:
                    yield conn
            elif db_type == "postgresql":
                async with pool_obj.acquire() as conn:
                    yield conn
            else:
                 raise ValueError(f"Unsupported database type for async connection: {db_type}")
        except Exception as e:
            self.logger.error(f"Error in async connection context: {e}")
            raise
    
    def close_all_pools(self):
        """
        Close all connection pools.
        
        This should be called during application shutdown to properly
        close all database connections.
        """
        with self._lock:
            for pool_key, pool_obj in self._pools.items():
                try:
                    if isinstance(pool_obj, pool.SimpleConnectionPool):
                        # PostgreSQL pool
                        pool_obj.closeall()
                    elif isinstance(pool_obj, pooling.MySQLConnectionPool):
                        # MySQL pool - connections are closed automatically
                        # when pool is garbage collected
                        pass
                    elif ELASTICSEARCH_AVAILABLE and isinstance(pool_obj, Elasticsearch):
                        # Close Elasticsearch client
                        pool_obj.close()
                    self.logger.info(f"Closed connection pool: {pool_key}")
                except Exception as e:
                    self.logger.error(f"Error closing pool {pool_key}: {e}")
            
            self._pools.clear()
            self.logger.info("All connection pools closed")


# Global connection pool manager instance
_connection_pool_manager: Optional[DatabaseConnectionPool] = None


def get_connection_pool_manager() -> DatabaseConnectionPool:
    """
    Get the global connection pool manager instance.
    
    Returns:
        DatabaseConnectionPool: Global connection pool manager
    """
    global _connection_pool_manager
    if _connection_pool_manager is None:
        _connection_pool_manager = DatabaseConnectionPool()
    return _connection_pool_manager

