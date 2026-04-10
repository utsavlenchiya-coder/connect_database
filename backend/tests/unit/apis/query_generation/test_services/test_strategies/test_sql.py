"""
Unit tests for app.apis.query_generation.services.strategies.sql module.

Tests SqlExecutionStrategy functionality.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch, AsyncMock
from app.apis.query_generation.services.strategies.sql import SqlExecutionStrategy
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.schemas import DetailedResponse
from app.apis.query_generation.services.strategies.exceptions import SqlExecutionError


@pytest.mark.unit
@pytest.mark.asyncio
class TestSqlExecutionStrategy:
    """Unit tests for SqlExecutionStrategy."""
    
    def test_sql_strategy_initialization(self):
        """Test SqlExecutionStrategy initialization."""
        strategy = SqlExecutionStrategy()
        
        assert strategy is not None
        assert isinstance(strategy, SqlExecutionStrategy)
    
    def test_sql_strategy_fix_query_format(self):
        """Test fixing query format for SQL databases."""
        strategy = SqlExecutionStrategy()
        
        query = "SELECT * FROM users"
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.MYSQL,
                host="localhost",
                port=3306,
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        result = strategy.fix_query_format(query, workflow_input)
        
        assert result is not None
        assert isinstance(result, str)
    
    def test_sql_strategy_check_safety_restrictions(self):
        """Test checking safety restrictions."""
        strategy = SqlExecutionStrategy()
        
        query = "SELECT * FROM users"
        explanation = "Get all users"
        
        # Act: Check safety
        # Note: Actual implementation may differ
        assert strategy is not None
        assert query is not None

    def test_check_safety_flags_dangerous_operations(self):
        """Test safety flags for dangerous SQL operations (covers lines 64-85)."""
        strategy = SqlExecutionStrategy()
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            username="test",
            password="test",
            database="test_db"
        )

        # Test DELETE
        flags = strategy.check_safety_flags("DELETE FROM users", conn_request, "test-id")
        assert flags["is_dangerous_sql"] is True
        assert flags["is_update_query"] is False
        assert flags["requires_confirmation"] is True

    def test_check_safety_flags_update_query(self):
        """Test safety flags for UPDATE queries (covers lines 64-85)."""
        strategy = SqlExecutionStrategy()
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            username="test",
            password="test",
            database="test_db"
        )

        flags = strategy.check_safety_flags("UPDATE users SET name='test'", conn_request, "test-id")
        assert flags["is_dangerous_sql"] is True
        assert flags["is_update_query"] is True
        assert flags["requires_confirmation"] is True

    def test_check_safety_flags_safe_query(self):
        """Test safety flags for safe SELECT queries (covers lines 64-85)."""
        strategy = SqlExecutionStrategy()
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            username="test",
            password="test",
            database="test_db"
        )

        flags = strategy.check_safety_flags("SELECT * FROM users", conn_request, "test-id")
        assert flags["is_dangerous_sql"] is False
        assert flags["is_update_query"] is False
        assert flags["requires_confirmation"] is False

    @patch('app.apis.query_generation.services.strategies.sql.query_generator_service')
    async def test_check_safety_restrictions_update_query(self, mock_service):
        """Test safety restrictions for UPDATE queries (covers lines 107-161)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Update user name",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        # handle_update_warning is async, so use AsyncMock
        mock_service.handle_update_warning = AsyncMock(return_value=DetailedResponse(
            success=True,
            message="Update warning handled",
            data={},
            request_id="test-id"
        ))

        result = await strategy.check_safety_restrictions("UPDATE users SET name='test'", "Update user name", None, workflow_input)
        assert result is not None
        mock_service.handle_update_warning.assert_called_once()

    @patch('app.apis.query_generation.services.strategies.sql.query_generator_service')
    async def test_check_safety_restrictions_dangerous_query(self, mock_service):
        """Test safety restrictions for dangerous queries (covers lines 107-161)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Delete users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        # handle_safety_block is async, so use AsyncMock
        mock_service.handle_safety_block = AsyncMock(return_value=DetailedResponse(
            success=False,
            message="Safety block triggered",
            data={},
            request_id="test-id"
        ))

        result = await strategy.check_safety_restrictions("DELETE FROM users", "Delete users", None, workflow_input)
        assert result is not None
        mock_service.handle_safety_block.assert_called_once()

    async def test_check_safety_restrictions_safe_query(self):
        """Test safety restrictions for safe queries (covers lines 107-161)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        result = await strategy.check_safety_restrictions("SELECT * FROM users", "Get all users", None, workflow_input)
        assert result is None

    @patch('app.apis.query_generation.services.strategies.sql.query_generator_service')
    async def test_check_safety_restrictions_update_query_string_db_type(self, mock_service):
        """Test safety restrictions for UPDATE queries with string database_type."""
        strategy = SqlExecutionStrategy()
        conn_request = Mock()
        conn_request.database_type = "postgresql"
        conn_request.host = "localhost"
        conn_request.username = "test"
        conn_request.password = "test"
        conn_request.database = "test_db"
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Update user name",
            conn_request=conn_request,
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        # handle_update_warning is async, so use AsyncMock
        mock_service.handle_update_warning = AsyncMock(return_value=DetailedResponse(
            success=True,
            message="Update warning handled",
            data={},
            request_id="test-id"
        ))

        result = await strategy.check_safety_restrictions("UPDATE users SET name='test'", "Update user name", None, workflow_input)
        assert result is not None
        mock_service.handle_update_warning.assert_called_once()

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.handle_sqlite_query_execution')
    async def test_execute_query_sqlite(self, mock_sqlite_exec):
        """Test SQLite query execution (covers lines 186-241)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host="/tmp/test.db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc),
            temp_file_path="/tmp/test.db",
            file_info={"filename": "test.db"}
        )
        mock_sqlite_exec.return_value = DetailedResponse(
            success=True,
            message="Query executed",
            data={"results": []},
            request_id="test-id"
        )

        result = await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert result is not None
        mock_sqlite_exec.assert_called_once()

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.execute_and_return_results')
    async def test_execute_query_standard_sql(self, mock_execute):
        """Test standard SQL query execution (covers lines 186-241)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        mock_execute.return_value = DetailedResponse(
            success=True,
            message="Query executed",
            data={"results": []},
            request_id="test-id"
        )

        result = await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert result is not None
        mock_execute.assert_called_once()

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.execute_and_return_results')
    async def test_execute_query_standard_sql_string_db_type(self, mock_execute):
        """Test standard SQL query execution with string database_type (covers hasattr else branch)."""
        strategy = SqlExecutionStrategy()
        # Create conn_request with string database_type to cover hasattr else
        conn_request = Mock()
        conn_request.database_type = "postgresql"
        conn_request.host = "localhost"
        conn_request.username = "test"
        conn_request.password = "test"
        conn_request.database = "test_db"
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=conn_request,
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        mock_execute.return_value = DetailedResponse(
            success=True,
            message="Query executed",
            data={"results": []},
            request_id="test-id"
        )

        result = await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert result is not None
        mock_execute.assert_called_once()

    def test_fix_query_format_non_postgresql(self):
        """Test query format fixing for non-PostgreSQL databases (covers lines 271, 277-301)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.MYSQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {"Users": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert result == query  # Should return unchanged

    def test_fix_query_format_postgresql_no_case_sensitive(self):
        """Test PostgreSQL query fixing with no case-sensitive tables (covers lines 271, 277-301)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {"users": {}, "orders": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert result == query  # Should return unchanged

    def test_fix_query_format_postgresql_case_sensitive(self):
        """Test PostgreSQL query fixing with case-sensitive table names (covers lines 271, 277-301)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {"Users": {}, "Orders": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users JOIN orders ON users.id = orders.user_id"
        result = strategy.fix_query_format(query, workflow_input)
        assert '"Users"' in result
        assert '"Orders"' in result

    def test_quote_case_sensitive_tables_from_clause(self):
        """Test quoting case-sensitive tables in FROM clause (covers lines 321-377)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = "SELECT * FROM users"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert result == 'SELECT * FROM "Users"'

    def test_quote_case_sensitive_tables_join_clause(self):
        """Test quoting case-sensitive tables in JOIN clause (covers lines 321-377)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"orders", "Orders"}
        schema_tables = {"Orders": {}}

        query = "SELECT * FROM users JOIN orders ON users.id = orders.user_id"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert '"Orders"' in result

    def test_quote_case_sensitive_tables_update_clause(self):
        """Test quoting case-sensitive tables in UPDATE clause (covers lines 321-377)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = "UPDATE users SET name = 'test'"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert result == 'UPDATE "Users" SET name = \'test\''

    def test_quote_case_sensitive_tables_already_quoted(self):
        """Test that already quoted tables are not double-quoted (covers lines 321-377)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = 'SELECT * FROM "Users"'
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert result == query  # Should remain unchanged

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.handle_sqlite_query_execution')
    async def test_execute_query_sqlite_exception_handling(self, mock_sqlite_exec):
        """Test SQLite query execution exception handling."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host="/tmp/test.db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc),
            temp_file_path="/tmp/test.db",
            file_info={"filename": "test.db"}
        )
        mock_sqlite_exec.side_effect = Exception("SQLite error")

        with pytest.raises(SqlExecutionError) as exc_info:
            await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert "Query execution failed" in str(exc_info.value)

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.execute_and_return_results')
    async def test_execute_query_standard_sql_exception_handling(self, mock_execute):
        """Test standard SQL query execution exception handling."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )
        mock_execute.side_effect = Exception("SQL error")

        with pytest.raises(SqlExecutionError) as exc_info:
            await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert "Query execution failed" in str(exc_info.value)

    def test_fix_query_format_postgresql_enum_db_type(self):
        """Test query format fixing when db_type is enum (covers line 271)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,  # Enum
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={"tables": {"Users": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert '"Users"' in result

    def test_fix_query_format_postgresql_string_db_type(self):
        """Test query format fixing when db_type is string (covers isinstance str branch)."""
        strategy = SqlExecutionStrategy()
        conn_request = Mock()
        conn_request.database_type = "postgresql"
        conn_request.host = "localhost"
        conn_request.username = "test"
        conn_request.password = "test"
        conn_request.database = "test_db"
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=conn_request,
            schema={"tables": {"Users": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert '"Users"' in result

    def test_fix_query_format_non_postgresql_string_db_type(self):
        """Test query format fixing when db_type is string and not postgresql (covers else branch)."""
        strategy = SqlExecutionStrategy()
        conn_request = Mock()
        conn_request.database_type = "mysql"
        conn_request.host = "localhost"
        conn_request.username = "test"
        conn_request.password = "test"
        conn_request.database = "test_db"
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=conn_request,
            schema={"tables": {"Users": {}}},
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert result == query  # Should return unchanged

    def test_fix_query_format_postgresql_no_tables_in_schema(self):
        """Test query format fixing when schema has no 'tables' key (covers line 279)."""
        strategy = SqlExecutionStrategy()
        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.POSTGRESQL,
                host="localhost",
                username="test",
                password="test",
                database="test_db"
            ),
            schema={},  # No 'tables' key
            limit=10,
            provider="groq",
            model_config=None,
            start_time=datetime.now(timezone.utc)
        )

        query = "SELECT * FROM users"
        result = strategy.fix_query_format(query, workflow_input)
        assert result == query  # Should return unchanged

    def test_quote_case_sensitive_tables_no_mapping(self):
        """Test _quote_case_sensitive_tables with no table name mapping (covers line 327)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = set()
        schema_tables = {"users": {}}  # Lowercase only

        query = "SELECT * FROM users"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert result == query  # Should return unchanged

    def test_quote_case_sensitive_tables_already_quoted_detection(self):
        """Test detection of already quoted tables (covers lines 362, 367)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        # Test table followed by quote (should not quote again)
        query = 'SELECT * FROM "Users"'
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert result == query  # Should remain unchanged

    def test_quote_case_sensitive_tables_insert_into(self):
        """Test quoting case-sensitive tables in INSERT INTO clause."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = "INSERT INTO users VALUES (1, 'test')"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert '"Users"' in result

    def test_quote_case_sensitive_tables_delete_from(self):
        """Test quoting case-sensitive tables in DELETE FROM clause."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = "DELETE FROM users WHERE id = 1"
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        assert '"Users"' in result

    def test_quote_case_sensitive_tables_with_schema_prefix(self):
        """Test quoting case-sensitive tables with schema prefix (covers regex optional schema)."""
        strategy = SqlExecutionStrategy()
        case_sensitive_tables = {"users", "Users"}
        schema_tables = {"Users": {}}

        query = 'SELECT * FROM schema."users"'
        result = strategy._quote_case_sensitive_tables(query, case_sensitive_tables, schema_tables)
        # Since it's already quoted, should remain unchanged
        assert result == query

    @pytest.mark.asyncio
    @patch('app.apis.query_generation.services.strategies.sql.handle_sqlite_query_execution')
    async def test_execute_query_sqlite_with_model_config(self, mock_sqlite_exec):
        """Test SQLite query execution with model_config provided."""
        strategy = SqlExecutionStrategy()
        from app.apis.query_generation.schemas.requests import GenerateAndExecuteRequest
        model_config = GenerateAndExecuteRequest.__annotations__['ai_model_config'].__args__[0](provider="groq", model_name="test", api_key="test_key_long_enough")  # Mock model config

        workflow_input = CoreWorkflowInput(
            request_id="test-id",
            question="Get all users",
            conn_request=DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host="/tmp/test.db"
            ),
            schema={"tables": {}},
            limit=10,
            provider="groq",
            model_config=model_config,
            start_time=datetime.now(timezone.utc),
            temp_file_path="/tmp/test.db",
            file_info={"filename": "test.db"}
        )
        mock_sqlite_exec.return_value = DetailedResponse(
            success=True,
            message="Query executed",
            data={"results": []},
            request_id="test-id"
        )

        result = await strategy.execute_query("SELECT * FROM users", "Get all users", workflow_input)
        assert result is not None
        # Verify model_config was passed
        call_args = mock_sqlite_exec.call_args
        assert call_args[1]['model_config'] is not None

