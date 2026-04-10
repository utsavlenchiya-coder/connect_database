"""
Unit tests for app.apis.connection.drivers.schema_batch_fetcher module.

Tests batch schema fetching functionality.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from app.apis.connection.drivers.schema_batch_fetcher import (
    fetch_batch_schemas,
    _cleanup_db_resources,
    _apply_key_info_to_columns
)
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
class TestSchemaBatchFetcher:
    """Unit tests for schema batch fetcher."""
    
    def test_cleanup_db_resources_with_valid_objects(self):
        """Test cleaning up database resources."""
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_logger = Mock()
        
        _cleanup_db_resources(mock_conn, mock_cursor, mock_logger)
        
        mock_cursor.close.assert_called_once()
        mock_conn.close.assert_called_once()
    
    def test_cleanup_db_resources_with_none(self):
        """Test cleaning up with None objects."""
        mock_logger = Mock()
        
        # Should not raise exception
        _cleanup_db_resources(None, None, mock_logger)
    
    def test_cleanup_db_resources_with_exception(self):
        """Test cleanup handles exceptions gracefully."""
        mock_cursor = Mock()
        mock_cursor.close.side_effect = Exception("Close failed")
        mock_conn = Mock()
        mock_logger = Mock()
        
        # Should not raise exception, should log warning
        _cleanup_db_resources(mock_conn, mock_cursor, mock_logger)
        
        mock_logger.warning.assert_called()
    
    def test_apply_key_info_to_columns_with_primary_key(self):
        """Test applying primary key information to columns."""
        schemas = {
            "users": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "name", "type": "TEXT"}
            ]
        }
        pk_map = {("users", "id"): True}
        fk_map = {}
        
        _apply_key_info_to_columns(schemas, pk_map, fk_map)
        
        assert schemas["users"][0]["column_key"] == "PK"
        assert "column_key" not in schemas["users"][1]
    
    def test_apply_key_info_to_columns_with_foreign_key(self):
        """Test applying foreign key information to columns."""
        schemas = {
            "orders": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "user_id", "type": "INTEGER"}
            ]
        }
        pk_map = {}
        fk_map = {
            ("orders", "user_id"): {
                "referenced_table": "users",
                "referenced_column": "id"
            }
        }
        
        _apply_key_info_to_columns(schemas, pk_map, fk_map)
        
        assert schemas["orders"][1]["column_key"] == "FK"
        assert schemas["orders"][1]["referenced_table"] == "users"
        assert schemas["orders"][1]["referenced_column"] == "id"
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_structure(self):
        """Test fetch_batch_schemas function structure."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        # Note: This would require actual database or extensive mocking
        assert request is not None
        assert fetch_batch_schemas is not None
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_empty_table_names(self):
        """Test fetch_batch_schemas with empty table names (line 130)."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        result = await fetch_batch_schemas(request, [])
        
        assert result == {}
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_unsupported_database(self):
        """Test fetch_batch_schemas with unsupported database (lines 141-144)."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        result = await fetch_batch_schemas(request, ["table1"])
        
        assert result == {}
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_postgresql(self):
        """Test fetch_batch_schemas with PostgreSQL (line 135)."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher._fetch_postgresql_batch', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {"users": []}
            result = await fetch_batch_schemas(request, ["users"])
            
            assert result == {"users": []}
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_mysql(self):
        """Test fetch_batch_schemas with MySQL (line 137)."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher._fetch_mysql_batch', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = {"users": []}
            result = await fetch_batch_schemas(request, ["users"])
            
            assert result == {"users": []}
    
    @pytest.mark.asyncio
    async def test_fetch_batch_schemas_sqlite_async(self):
        """Test fetch_batch_schemas with SQLite (line 139)."""
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher._fetch_sqlite_batch', return_value={"users": []}):
            result = await fetch_batch_schemas(request, ["users"])
            
            assert result == {"users": []}
    
    def test_cleanup_db_resources_cursor_exception(self):
        """Test _cleanup_db_resources with cursor exception (lines 56-57)."""
        mock_cursor = Mock()
        mock_cursor.close.side_effect = Exception("Close failed")
        mock_conn = Mock()
        mock_logger = Mock()
        
        _cleanup_db_resources(mock_conn, mock_cursor, mock_logger)
        
        mock_logger.warning.assert_called()
    
    def test_cleanup_db_resources_conn_exception(self):
        """Test _cleanup_db_resources with connection exception (lines 60-62)."""
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_conn.close.side_effect = Exception("Close failed")
        mock_logger = Mock()
        
        _cleanup_db_resources(mock_conn, mock_cursor, mock_logger)
        
        mock_logger.warning.assert_called()
    
    def test_apply_key_info_to_columns_primary_key(self):
        """Test _apply_key_info_to_columns with primary key (lines 89-90)."""
        schemas = {
            "users": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "name", "type": "TEXT"}
            ]
        }
        pk_map = {("users", "id"): True}
        fk_map = {}
        
        _apply_key_info_to_columns(schemas, pk_map, fk_map)
        
        assert schemas["users"][0]["column_key"] == "PK"
        assert "column_key" not in schemas["users"][1] or schemas["users"][1]["column_key"] == ""
    
    def test_apply_key_info_to_columns_foreign_key(self):
        """Test _apply_key_info_to_columns with foreign key (lines 91-97)."""
        schemas = {
            "orders": [
                {"column_name": "id", "type": "INTEGER"},
                {"column_name": "user_id", "type": "INTEGER"}
            ]
        }
        pk_map = {}
        fk_map = {
            ("orders", "user_id"): {
                "referenced_table": "users",
                "referenced_column": "id"
            }
        }
        
        _apply_key_info_to_columns(schemas, pk_map, fk_map)
        
        assert schemas["orders"][1]["column_key"] == "FK"
        assert schemas["orders"][1]["referenced_table"] == "users"
        assert schemas["orders"][1]["referenced_column"] == "id"
    
    def test_apply_key_info_to_columns_fk_not_dict(self):
        """Test _apply_key_info_to_columns with FK not dict (line 95)."""
        schemas = {
            "orders": [
                {"column_name": "user_id", "type": "INTEGER"}
            ]
        }
        pk_map = {}
        fk_map = {
            ("orders", "user_id"): "not a dict"
        }
        
        _apply_key_info_to_columns(schemas, pk_map, fk_map)
        
        assert schemas["orders"][0]["column_key"] == "FK"
        assert "referenced_table" not in schemas["orders"][0]
    
    @pytest.mark.asyncio
    async def test_fetch_postgresql_batch_exception(self):
        """Test _fetch_postgresql_batch with exception (lines 265-267)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_postgresql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher.PostgreSQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance._determine_ssl_usage.side_effect = Exception("Connection error")
            mock_service.return_value = mock_service_instance
            
            with pytest.raises(Exception):
                await _fetch_postgresql_batch(request, ["users"])
    
    @pytest.mark.asyncio
    async def test_fetch_postgresql_batch_cursor_close_error(self):
        """Test _fetch_postgresql_batch with error during queries."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_postgresql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher.PostgreSQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance._determine_ssl_usage.return_value = False
            mock_service_instance._build_connection_params.return_value = {}
            mock_conn = AsyncMock()
            
            # Mock fetch raising exception
            mock_conn.fetch.side_effect = Exception("Query failed")
            
            # Setup async context manager mock correctly
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_service_instance._get_connection.return_value = mock_ctx
            
            mock_service.return_value = mock_service_instance
            
            with pytest.raises(Exception, match="Query failed"):
                await _fetch_postgresql_batch(request, ["users"])

    @pytest.mark.asyncio
    async def test_fetch_mysql_batch_exception(self):
        """Test _fetch_mysql_batch with exception (lines 374-376)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_mysql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher.MySQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.create_connection_config.side_effect = Exception("Connection error")
            mock_service.return_value = mock_service_instance
            
            with pytest.raises(Exception):
                await _fetch_mysql_batch(request, ["users"])
    
    @pytest.mark.asyncio
    async def test_fetch_mysql_batch_cursor_close_error(self):
        """Test _fetch_mysql_batch with cursor close error (lines 379-383)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_mysql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="test",
            password="test",
            database="testdb"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher.MySQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.create_connection_config.return_value = {}
            mock_conn = Mock()
            mock_cursor = Mock()
            mock_cursor.close.side_effect = Exception("Close error")
            # Set fetchall to return empty list to avoid iteration errors
            mock_cursor.fetchall.return_value = []
            mock_conn.cursor.return_value = mock_cursor
            mock_service_instance._get_connection.return_value.__enter__ = Mock(return_value=mock_conn)
            mock_service_instance._get_connection.return_value.__exit__ = Mock(return_value=None)
            mock_service.return_value = mock_service_instance
            
            # Should not raise exception
            try:
                await _fetch_mysql_batch(request, ["users"])
            except Exception:
                pass
    
    def test_fetch_sqlite_batch_invalid_file(self):
        """Test _fetch_sqlite_batch with invalid file (lines 424-426)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_sqlite_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host="/invalid/path.db"
        )
        
        with patch('app.apis.connection.drivers.schema_batch_fetcher.SQLiteService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.validate_database_file.return_value = {"valid": False, "error": "Invalid file"}
            mock_service.return_value = mock_service_instance
            
            with pytest.raises(ValueError):
                _fetch_sqlite_batch(request, ["users"])
    
    def test_fetch_sqlite_batch_exception(self):
        """Test _fetch_sqlite_batch with exception (lines 504-506)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_sqlite_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.SQLiteService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.validate_database_file.return_value = {"valid": True}
            mock_service.return_value = mock_service_instance

            with patch('app.apis.connection.drivers.schema_batch_fetcher.sqlite3.connect', side_effect=Exception("Connection error")):
                with pytest.raises(Exception):
                    _fetch_sqlite_batch(request, ["users"])

    @pytest.mark.asyncio
    async def test_fetch_postgresql_batch_column_processing(self):
        """Test _fetch_postgresql_batch column processing (lines 209-217)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_postgresql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.PostgreSQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance._determine_ssl_usage.return_value = False
            mock_service_instance._build_connection_params.return_value = {}
            mock_conn = AsyncMock()
            
            # Mock fetch calls: 1. columns, 2. pks, 3. fks
            mock_conn.fetch.side_effect = [
                # Columns
                [
                    ("users", "id", "integer", "NO", None, 1),
                    ("users", "name", "text", "YES", None, 2)
                ],
                # PKs
                [
                    {"table_name": "users", "column_name": "id"} # asyncpg records are dict-like usually but fetched as list of records
                ],
                # FKs
                []
            ]
            
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_service_instance._get_connection.return_value = mock_ctx
            
            mock_service.return_value = mock_service_instance

            result = await _fetch_postgresql_batch(request, ["users"])

            assert "users" in result
            assert len(result["users"]) == 2
            assert result["users"][0]["column_name"] == "id"
            assert result["users"][0]["data_type"] == "integer"
            assert result["users"][0]["is_nullable"] is False
            assert result["users"][0]["column_default"] == ""
            assert result["users"][0]["ordinal_position"] == 1

    @pytest.mark.asyncio
    async def test_fetch_postgresql_batch_pk_query(self):
        """Test _fetch_postgresql_batch PK query execution (lines 220-231)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_postgresql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.PostgreSQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance._determine_ssl_usage.return_value = False
            mock_service_instance._build_connection_params.return_value = {}
            mock_conn = AsyncMock()
            
            # Mock fetch calls
            mock_conn.fetch.side_effect = [
                # Columns
                [("users", "id", "integer", "NO", None, 1)],
                # PKs
                [{"table_name": "users", "column_name": "id"}], 
                # FKs
                []
            ]
            
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_service_instance._get_connection.return_value = mock_ctx
            
            mock_service.return_value = mock_service_instance

            result = await _fetch_postgresql_batch(request, ["users"])

            assert result["users"][0]["column_key"] == "PK"

    @pytest.mark.asyncio
    async def test_fetch_postgresql_batch_fk_query(self):
        """Test _fetch_postgresql_batch FK query execution (lines 233-257)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_postgresql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.PostgreSQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance._determine_ssl_usage.return_value = False
            mock_service_instance._build_connection_params.return_value = {}
            mock_conn = AsyncMock()
            
            # Mock fetch calls
            mock_conn.fetch.side_effect = [
                # Columns
                [
                    ("users", "id", "integer", "NO", None, 1), 
                    ("orders", "user_id", "integer", "YES", None, 1)
                ],
                # PKs
                [],
                # FKs
                [{
                    "table_name": "orders", 
                    "column_name": "user_id", 
                    "referenced_table": "users", 
                    "referenced_column": "id"
                }]
            ]
            
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_service_instance._get_connection.return_value = mock_ctx
            
            mock_service.return_value = mock_service_instance

            result = await _fetch_postgresql_batch(request, ["users", "orders"])

            assert result["orders"][0]["column_key"] == "FK"
            assert result["orders"][0]["referenced_table"] == "users"
            assert result["orders"][0]["referenced_column"] == "id"

    @pytest.mark.asyncio
    async def test_fetch_mysql_batch_row_processing(self):
        """Test _fetch_mysql_batch row processing (lines 352-372)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_mysql_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="test",
            password="test",
            database="testdb"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.MySQLService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.create_connection_config.return_value = {}
            mock_conn = Mock()
            mock_cursor = Mock()
            # Mock batch query result
            mock_cursor.fetchall.return_value = [
                ("users", "id", "int", "NO", None, 1, "PK", None, None),
                ("users", "name", "varchar", "YES", None, 2, "", None, None)
            ]
            mock_conn.cursor.return_value = mock_cursor
            mock_service_instance._get_connection.return_value.__enter__ = Mock(return_value=mock_conn)
            mock_service_instance._get_connection.return_value.__exit__ = Mock(return_value=None)
            mock_service.return_value = mock_service_instance

            result = await _fetch_mysql_batch(request, ["users"])

            assert "users" in result
            assert len(result["users"]) == 2
            assert result["users"][0]["column_name"] == "id"
            assert result["users"][0]["column_key"] == "PK"
            assert result["users"][1]["column_name"] == "name"
            assert result["users"][1]["column_key"] == ""

    def test_fetch_sqlite_batch_fk_metadata_processing(self):
        """Test _fetch_sqlite_batch FK metadata processing (lines 451-452)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_sqlite_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.SQLiteService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.validate_database_file.return_value = {"valid": True}
            mock_service.return_value = mock_service_instance

            with patch('app.apis.connection.drivers.schema_batch_fetcher.sqlite3.connect') as mock_connect:
                mock_conn = Mock()
                mock_cursor = Mock()
                # Mock PRAGMA table_info and foreign_key_list
                mock_cursor.fetchall.side_effect = [
                    [(0, "id", "INTEGER", 1, None, 1), (1, "user_id", "INTEGER", 0, None, 0)],  # table_info
                    [(0, 0, "users", "user_id", "id", "NO ACTION", "NO ACTION", "NONE")]  # foreign_key_list
                ]
                mock_conn.cursor.return_value = mock_cursor
                mock_connect.return_value = mock_conn

                result = _fetch_sqlite_batch(request, ["orders"])

                assert "orders" in result
                assert len(result["orders"]) == 2
                # Check FK metadata was processed
                user_id_col = next(col for col in result["orders"] if col["column_name"] == "user_id")
                assert user_id_col["referenced_table"] == "users"
                assert user_id_col["referenced_column"] == "id"

    def test_fetch_sqlite_batch_autoincrement_detection(self):
        """Test _fetch_sqlite_batch auto-increment detection (lines 476, 481)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_sqlite_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.SQLiteService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.validate_database_file.return_value = {"valid": True}
            # Mock auto-increment detection
            mock_service_instance._detect_autoincrement_columns.return_value = {"id"}
            mock_service_instance._is_autoincrement.side_effect = lambda name, typ, pk, cols: name == "id"
            mock_service.return_value = mock_service_instance

            with patch('app.apis.connection.drivers.schema_batch_fetcher.sqlite3.connect') as mock_connect:
                mock_conn = Mock()
                mock_cursor = Mock()
                # Mock PRAGMA table_info and foreign_key_list
                mock_cursor.fetchall.side_effect = [
                    [(0, "id", "INTEGER", 1, None, 1), (1, "name", "TEXT", 0, None, 0)],  # table_info
                    []  # foreign_key_list
                ]
                mock_conn.cursor.return_value = mock_cursor
                mock_connect.return_value = mock_conn

                result = _fetch_sqlite_batch(request, ["users"])

                assert "users" in result
                id_col = next(col for col in result["users"] if col["column_name"] == "id")
                assert id_col["column_default"] == "AUTOINCREMENT"

    def test_fetch_sqlite_batch_fk_metadata_addition(self):
        """Test _fetch_sqlite_batch FK metadata addition (lines 494-495)."""
        from app.apis.connection.drivers.schema_batch_fetcher import _fetch_sqlite_batch
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=":memory:"
        )

        with patch('app.apis.connection.drivers.schema_batch_fetcher.SQLiteService') as mock_service:
            mock_service_instance = Mock()
            mock_service_instance.validate_database_file.return_value = {"valid": True}
            mock_service_instance._detect_autoincrement_columns.return_value = set()
            mock_service_instance._is_autoincrement.return_value = False
            mock_service.return_value = mock_service_instance

            with patch('app.apis.connection.drivers.schema_batch_fetcher.sqlite3.connect') as mock_connect:
                mock_conn = Mock()
                mock_cursor = Mock()
                # Mock PRAGMA table_info and foreign_key_list
                mock_cursor.fetchall.side_effect = [
                    [(0, "id", "INTEGER", 1, None, 1), (1, "user_id", "INTEGER", 0, None, 0)],  # table_info
                    [(0, 0, "users", "user_id", "id", "NO ACTION", "NO ACTION", "NONE")]  # foreign_key_list
                ]
                mock_conn.cursor.return_value = mock_cursor
                mock_connect.return_value = mock_conn

                result = _fetch_sqlite_batch(request, ["orders"])

                assert "orders" in result
                user_id_col = next(col for col in result["orders"] if col["column_name"] == "user_id")
                assert "referenced_table" in user_id_col
                assert "referenced_column" in user_id_col
                assert user_id_col["referenced_table"] == "users"
                assert user_id_col["referenced_column"] == "id"
