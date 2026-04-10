"""
Unit tests for app.apis.query_executor.services.executors.sqlite module.

Tests SQLiteExecutor functionality.
"""

import pytest
from app.apis.query_executor.services.executors.sqlite import SQLiteExecutor
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.unit
class TestSQLiteExecutor:
    """Unit tests for SQLiteExecutor."""
    
    def test_sqlite_executor_initialization(self):
        """Test SQLiteExecutor initialization."""
        executor = SQLiteExecutor()
        
        assert executor is not None
        assert hasattr(executor, 'logger')
    
    def test_execute_select_query(self, temp_sqlite_file):
        """Test executing SELECT query."""
        executor = SQLiteExecutor()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Create a simple table and test query
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO test VALUES (1, 'Test')")
        conn.commit()
        conn.close()
        
        # Execute SELECT query
        rows, columns, total = executor.execute(
            request=request,
            sql_query="SELECT * FROM test",
            limit=10
        )
        
        assert isinstance(rows, list)
        assert isinstance(columns, list)
        assert isinstance(total, int)
    
    def test_execute_invalid_query(self, temp_sqlite_file):
        """Test executing invalid query raises exception."""
        executor = SQLiteExecutor()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Should raise exception for invalid query
        with pytest.raises(Exception):
            executor.execute(
                request=request,
                sql_query="INVALID SQL QUERY",
                limit=10
            )
    
    def test_validate_select_only(self):
        """Test SELECT-only validation."""
        executor = SQLiteExecutor()

        # SELECT query should pass
        executor._validate_select_only("SELECT * FROM users")

        # INSERT query should fail
        with pytest.raises(Exception):
            executor._validate_select_only("INSERT INTO users VALUES (1, 'Test')")

    def test_execute_sqlite_error(self, temp_sqlite_file):
        """Test that sqlite3.Error is properly handled."""
        from unittest.mock import patch
        from app.core.exceptions import DatabaseConnectionException

        executor = SQLiteExecutor()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )

        # Mock sqlite3.connect to raise sqlite3.Error
        with patch('sqlite3.connect') as mock_connect:
            import sqlite3
            mock_connect.side_effect = sqlite3.Error("Database connection failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                executor.execute(
                    request=request,
                    sql_query="SELECT * FROM test",
                    limit=10
                )

            assert "SQLITE_ERROR" in str(exc_info.value.error_code)

    def test_handle_select_count_query_error(self, temp_sqlite_file):
        """Test that errors in count query are logged and handled gracefully."""
        from unittest.mock import patch, MagicMock

        executor = SQLiteExecutor()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )

        # Create a simple table
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO test VALUES (1, 'Test')")
        conn.commit()
        conn.close()

        # Mock cursor.execute to fail on count query but succeed on main query
        with patch('sqlite3.connect') as mock_connect:
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_connect.return_value = mock_conn
            mock_conn.cursor.return_value = mock_cursor

            # Make count query fail
            mock_cursor.execute.side_effect = [
                Exception("Count query failed"),  # First call (count query)
                None,  # Second call (main query)
            ]
            mock_cursor.fetchall.return_value = [(1, 'Test')]
            mock_cursor.description = [('id',), ('name',)]

            # Execute should still work despite count query failure
            rows, columns, total = executor.execute(
                request=request,
                sql_query="SELECT * FROM test",
                limit=10
            )

            assert len(rows) == 1
            assert total == 1  # Should fall back to len(results)

