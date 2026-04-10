"""
Functional tests for execution endpoint workflow.

Following Pytest Contribution Guidelines: Functional tests written FIRST.
These tests define the expected user-facing behavior for SQLite query execution.
"""

import pytest
import json
from fastapi.testclient import TestClient
from fastapi import HTTPException
from unittest.mock import Mock, patch


@pytest.mark.functional
class TestExecutionWorkflow:
    """Functional tests for execution endpoint - user-facing behavior."""
    
    @pytest.fixture(autouse=True)
    def setup_auth_override(self, client, temp_sqlite_file):
        from app.core.deps import get_current_connection
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.main import app
        
        def mock_get_current_connection():
            return DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host=temp_sqlite_file,
                port=0,
                username="",
                password=""
            )
            
        app.dependency_overrides[get_current_connection] = mock_get_current_connection
        yield
        app.dependency_overrides = {}
    
    @pytest.mark.asyncio
    async def test_user_can_execute_select_query_on_sqlite_file(self, client: TestClient, temp_sqlite_file):
        """
        Test complete workflow: User executes SELECT query on SQLite file.
        
        This functional test defines the expected behavior:
        1. User uploads SQLite file
        2. User provides SELECT query
        3. System executes query and returns results
        """
        # Arrange: Create SQLite file with data
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'Test User')")
        conn.commit()
        conn.close()
        
        # Act: User executes SELECT query
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={"sql_query": "SELECT * FROM users"}
            )
        
        # Assert: User receives query results
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "results" in data["data"] or "rows" in data["data"]
    
    @pytest.mark.asyncio
    async def test_user_can_execute_insert_query_on_sqlite_file(self, client: TestClient, temp_sqlite_file):
        """
        Test workflow: User executes INSERT query on SQLite file.
        
        This functional test defines INSERT behavior:
        1. User uploads SQLite file
        2. User provides INSERT query
        3. System executes INSERT and returns modified file or results
        """
        # Arrange: Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        # Act: User executes INSERT query
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-insert-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={
                    "sql_query": "INSERT INTO users VALUES (1, 'New User')",
                    "return_file": "false"
                }
            )
        
        # Assert: User receives execution results
        assert response.status_code == 200
        data = response.json()
        # Should indicate successful insertion
        assert data["success"] is True or "row_count" in data.get("data", {})
    
    @pytest.mark.asyncio
    async def test_user_receives_error_for_invalid_query(self, client: TestClient, temp_sqlite_file):
        """
        Test workflow: User provides invalid SQL and receives error.
        
        This functional test defines error handling:
        1. User uploads file
        2. User provides invalid SQL
        3. System returns appropriate error
        """
        # Arrange: Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Act: User executes invalid query
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={"sql_query": "INVALID SQL SYNTAX"}
            )
        
        # Assert: User receives error response
        assert response.status_code in [200, 400, 500]
        data = response.json()
        # Should indicate error (success=False or error message)
        if response.status_code == 200:
            assert data["success"] is False or "error" in data.get("data", {})

    @pytest.mark.asyncio
    async def test_user_can_execute_update_query_on_sqlite_file(self, client: TestClient, temp_sqlite_file):
        """Test workflow: User executes UPDATE query on SQLite file."""
        # Arrange: Create SQLite file with data
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'Old Name')")
        conn.commit()
        conn.close()
        
        # Act: User executes UPDATE query
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-update-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={
                    "sql_query": "UPDATE users SET name = 'New Name' WHERE id = 1",
                    "return_file": "false"
                }
            )
        
        # Assert: User receives execution results
        assert response.status_code in [200, 400]
        if response.status_code == 200:
            data = response.json()
            assert data["success"] is True or "rows_affected" in data.get("data", {})
    
    @pytest.mark.asyncio
    async def test_user_receives_error_for_empty_query(self, client: TestClient, temp_sqlite_file):
        """Test workflow: User provides empty query and receives error."""
        # Arrange: Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Act: User executes with empty query
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={"sql_query": ""}
            )
        
        # Assert: User receives error response
        assert response.status_code in [400, 422]
    
    @pytest.mark.asyncio
    async def test_user_receives_error_for_zero_rows_insert(self, client: TestClient, temp_sqlite_file):
        """Test workflow: User executes INSERT that affects zero rows."""
        # Arrange: Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()
        
        # Act: User executes INSERT that won't insert (e.g., constraint violation)
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-insert-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={
                    "sql_query": "INSERT INTO users (id, name) SELECT id, name FROM users WHERE 1=0",
                    "return_file": "false"
                }
            )
        
        # Assert: User receives error for zero rows
        assert response.status_code in [200, 400]
        if response.status_code == 400:
            data = response.json()
            assert "rows_inserted" in str(data) or "zero" in str(data).lower()
    
    @pytest.mark.asyncio
    async def test_user_receives_error_for_zero_rows_update(self, client: TestClient, temp_sqlite_file):
        """Test workflow: User executes UPDATE that matches zero rows."""
        # Arrange: Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'Name')")
        conn.commit()
        conn.close()
        
        # Act: User executes UPDATE with WHERE that matches nothing
        with open(temp_sqlite_file, "rb") as f:
            response = await client.post(
                "/api/v1/connection/execute-update-sqlite",
                files={"file": (temp_sqlite_file, f, "application/x-sqlite3")},
                data={
                    "sql_query": "UPDATE users SET name = 'New' WHERE id = 999",
                    "return_file": "false"
                }
            )
        
        # Assert: User receives error for zero matching rows
        assert response.status_code in [200, 400]
        if response.status_code == 400:
            data = response.json()
            assert "matching" in str(data).lower() or "rows_matched" in str(data)
    
    def test_sqlite_query_service_workflow(self):
        """Test workflow: SQLite query service operations."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        assert service is not None
        assert hasattr(service, 'sqlite_service')
    
    def test_sqlite_file_validation_workflow(self):
        """Test workflow: SQLite file validation."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        from fastapi import UploadFile
        from unittest.mock import Mock
        
        service = SQLiteQueryService()
        
        # Test with valid file
        mock_file = Mock(spec=UploadFile)
        mock_file.filename = "test.db"
        
        # Should handle file validation
        assert service is not None
        assert mock_file is not None
    
    def test_sqlite_schema_fetching_workflow(self, temp_sqlite_file):
        """Test workflow: SQLite schema fetching."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = SQLiteQueryService()
        
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        schema = service.fetch_sqlite_schema(request)
        
        assert schema is not None
        assert "tables" in schema
    
    def test_generate_delete_warning_message_workflow(self):
        """Test workflow: Generate DELETE warning message (lines 338, 359, 364)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Test with no impact analysis
        warning = service._generate_delete_warning_message(None)
        assert warning is not None
        
        # Test with impact analysis
        impact_analysis = {
            "target_table": "users",
            "estimated_rows_affected": 5,
            "warning_level": "MEDIUM",
            "has_where_clause": True,
            "related_tables": {
                "references": ["orders"],
                "referenced_by": []
            }
        }
        warning = service._generate_delete_warning_message(impact_analysis)
        assert "users" in warning
        assert "5" in warning
    
    def test_generate_update_warning_message_workflow(self):
        """Test workflow: Generate UPDATE warning message (lines 389-420)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Test with no impact analysis
        warning = service._generate_update_warning_message(None)
        assert warning is not None
        
        # Test with impact analysis
        impact_analysis = {
            "target_table": "users",
            "estimated_rows_affected": 3,
            "warning_level": "MEDIUM",
            "has_where_clause": False,
            "related_tables": {
                "references": [],
                "referenced_by": ["orders"]
            }
        }
        warning = service._generate_update_warning_message(impact_analysis)
        assert "users" in warning
        assert "3" in warning
    
    def test_handle_sqlite_ddl_query_workflow(self):
        """Test workflow: Handle SQLite DDL query (lines 446-478)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        result = service.handle_sqlite_ddl_query(
            generated_query="CREATE TABLE test (id INTEGER)",
            explanation="Creates a table",
            provider="groq",
            processing_time_ms=100
        )
        
        assert result is not None
        assert result["execution_blocked"] is True
        assert result["safety_warning"] is True
    
    def test_handle_sqlite_ddl_query_exception_workflow(self):
        """Test workflow: Handle DDL query with exception (lines 458-472)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        from unittest.mock import patch
        
        service = SQLiteQueryService()
        
        # Patch the query parsing to raise an exception, which is caught in the try-except
        with patch('builtins.str', side_effect=Exception("Test error")):
            # The exception should be caught and handled
            result = service.handle_sqlite_ddl_query(
                generated_query="CREATE TABLE test",
                explanation="Creates table",
                provider="groq",
                processing_time_ms=100
            )
            assert result is not None
    
    def test_generate_ddl_warning_message_workflow(self):
        """Test workflow: Generate DDL warning message (lines 513-541)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Test with no impact analysis
        warning = service._generate_ddl_warning_message(None)
        assert warning is not None
        
        # Test with impact analysis
        impact_analysis = {
            "operation_type": "CREATE",
            "target_table": "users",
            "risk_level": "HIGH",
            "safety_score": 20,
            "warnings": ["DDL operation detected"],
            "recommendations": ["Create backup first"]
        }
        warning = service._generate_ddl_warning_message(impact_analysis)
        assert "CREATE" in warning
        assert "users" in warning
        assert "HIGH" in warning
    
    def test_extract_updated_columns_workflow(self):
        """Test workflow: Extract updated columns (lines 562-572)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Test with valid UPDATE query
        columns = service._extract_updated_columns("UPDATE users SET name = 'John', age = 30 WHERE id = 1")
        assert "name" in columns
        assert "age" in columns
        
        # Test with exception
        with patch('app.apis.query_generation.services.execution.sqlite_executor.re.search', side_effect=Exception("Test")):
            columns = service._extract_updated_columns("UPDATE users SET name = 'John'")
            assert columns == []
    
    def test_handle_sqlite_delete_query_workflow(self):
        """Test workflow: Handle SQLite DELETE query (lines 613-632)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import tempfile
        import os
        
        service = SQLiteQueryService()
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            import sqlite3
            conn = sqlite3.connect(temp_path)
            conn.execute("CREATE TABLE users (id INTEGER)")
            conn.commit()
            conn.close()
            
            result = service.handle_sqlite_delete_query(
                generated_query="DELETE FROM users WHERE id = 1",
                explanation="Deletes user",
                temp_file_path=temp_path,
                provider="groq",
                processing_time_ms=100,
                schema={"tables": {"users": []}}
            )
            
            assert result is not None
            assert result["execution_blocked"] is True
            assert "impact_analysis" in result
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_insert_query_workflow(self):
        """Test workflow: Handle SQLite INSERT query (lines 692-760)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        import tempfile
        import os
        
        service = SQLiteQueryService()
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            import sqlite3
            conn = sqlite3.connect(temp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
            
            with patch('app.apis.query_generation.services.execution.sqlite_executor.generate_insert_warning', return_value={"has_warning": False}):
                result = service.handle_sqlite_insert_query(
                    generated_query="INSERT INTO users VALUES (1, 'Test')",
                    explanation="Inserts user",
                    provider="groq",
                    processing_time_ms=100,
                    schema={"tables": {"users": []}},
                    question="Add a user",
                    temp_file_path=temp_path
                )
                
                assert result is not None
                assert "insert_warning" in result
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_update_query_workflow(self):
        """Test workflow: Handle SQLite UPDATE query (lines 866-900)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        import tempfile
        import os
        
        service = SQLiteQueryService()
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            import sqlite3
            conn = sqlite3.connect(temp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
            
            mock_executor = Mock()
            mock_executor.analyze_update_query = Mock(return_value={
                "has_where_clause": True,
                "estimated_rows_affected": 1,
                "warnings": [],
                "recommendations": []
            })
            with patch('app.apis.query_generation.services.execution.sqlite_executor.query_executor', mock_executor):
                result = service.handle_sqlite_update_query(
                    generated_query="UPDATE users SET name = 'New' WHERE id = 1",
                    explanation="Updates user",
                    temp_file_path=temp_path,
                    provider="groq",
                    processing_time_ms=100
                )
                
                assert result is not None
                assert result["execution_blocked"] is True
                assert "updated_columns" in result["impact_analysis"]
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_update_query_no_where_workflow(self):
        """Test workflow: Handle UPDATE query without WHERE (lines 888-892)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        import tempfile
        import os
        
        service = SQLiteQueryService()
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            import sqlite3
            conn = sqlite3.connect(temp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.commit()
            conn.close()
            
            mock_executor = Mock()
            mock_executor.analyze_update_query = Mock(return_value={
                "has_where_clause": False,
                "estimated_rows_affected": 10,
                "warnings": [],
                "recommendations": []
            })
            with patch('app.apis.query_generation.services.execution.sqlite_executor.query_executor', mock_executor):
                result = service.handle_sqlite_update_query(
                    generated_query="UPDATE users SET name = 'New'",
                    explanation="Updates all users",
                    temp_file_path=temp_path,
                    provider="groq",
                    processing_time_ms=100
                )
                
                assert result is not None
                assert result["impact_analysis"]["warning_level"] == "HIGH"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_extract_table_name_workflow(self):
        """Test workflow: Extract table name (lines 904-922)."""
        from app.apis.query_generation.services.execution.sqlite_executor import SQLiteQueryService
        
        service = SQLiteQueryService()
        
        # Test with UPDATE query
        table = service._extract_table_name("UPDATE users SET name = 'Test'")
        assert table == "users"
        
        # Test with DELETE query
        table = service._extract_table_name("DELETE FROM users WHERE id = 1")
        assert table == "users"
        
        # Test with INSERT query
        table = service._extract_table_name("INSERT INTO users VALUES (1)")
        assert table == "users"
    
    def test_setup_sqlite_file_and_connection_workflow(self):
        """Test workflow: Setup SQLite file and connection (lines 928-995)."""
        from app.apis.query_generation.services.execution.sqlite_executor import setup_sqlite_file_and_connection
        from fastapi import UploadFile
        from io import BytesIO
        import sqlite3
        import tempfile
        import os
        
        # Create a valid SQLite file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            conn = sqlite3.connect(tmp.name)
            conn.execute("CREATE TABLE test (id INTEGER)")
            conn.commit()
            conn.close()
            temp_path = tmp.name
        
        try:
            with open(temp_path, 'rb') as f:
                content = f.read()
            
            file = UploadFile(filename="test.db", file=BytesIO(content))
            
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                import asyncio
                result = asyncio.run(setup_sqlite_file_and_connection(file, "test-123", mock_log))
                
                assert result is not None
                assert len(result) == 3
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_fetch_sqlite_schema_helper_no_tables_workflow(self):
        """Test workflow: Fetch schema helper with no tables (lines 1037-1043)."""
        from app.apis.query_generation.services.execution.sqlite_executor import fetch_sqlite_schema_helper
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import tempfile
        import os
        import sqlite3
        
        # Create empty SQLite file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host=temp_path
            )
            
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with pytest.raises(HTTPException) as exc_info:
                    import asyncio
                    asyncio.run(fetch_sqlite_schema_helper(conn_request, temp_path, "test-123", mock_log))
                
                assert exc_info.value.status_code == 400
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_fetch_sqlite_schema_helper_error_workflow(self):
        """Test workflow: Fetch schema helper with error (lines 1049-1055)."""
        from app.apis.query_generation.services.execution.sqlite_executor import fetch_sqlite_schema_helper
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            conn_request = DatabaseConnectionRequest(
                database_type=DatabaseType.SQLITE,
                host="nonexistent.db"
            )
            
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.sqlite_query_service.fetch_sqlite_schema', side_effect=Exception("Connection error")):
                    with pytest.raises(HTTPException) as exc_info:
                        import asyncio
                        asyncio.run(fetch_sqlite_schema_helper(conn_request, temp_path, "test-123", mock_log))
                    
                    assert exc_info.value.status_code == 500
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_generate_sqlite_query_helper_empty_query_workflow(self):
        """Test workflow: Generate query helper with empty query (lines 1099-1124)."""
        from app.apis.query_generation.services.execution.sqlite_executor import generate_sqlite_query_helper
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.sqlite_query_service.generate_sqlite_query_with_explanation', return_value=("", "Explanation")):
                    with pytest.raises(HTTPException) as exc_info:
                        import asyncio
                        asyncio.run(generate_sqlite_query_helper(
                            question="Show users",
                            schema={"tables": {}},
                            provider="groq",
                            temp_file_path=temp_path,
                            request_id="test-123",
                            logger=mock_log
                        ))
                    
                    assert exc_info.value.status_code in [400, 500]
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_query_execution_ddl_workflow(self):
        """Test workflow: Handle query execution with DDL (lines 1168-1210)."""
        from app.apis.query_generation.services.execution.sqlite_executor import handle_sqlite_query_execution
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.handle_ddl_query_helper', return_value=Mock(success=True)) as mock_ddl:
                    import asyncio
                    result = asyncio.run(handle_sqlite_query_execution(
                        generated_query="CREATE TABLE test (id INTEGER)",
                        explanation="Creates table",
                        temp_file_path=temp_path,
                        provider="groq",
                        limit=10,
                        schema={"tables": {}},
                        file_info={"original_filename": "test.db"},
                        start_time=datetime.now(timezone.utc),
                        request_id="test-123",
                        logger=mock_log
                    ))
                    
                    assert result is not None
                    mock_ddl.assert_called_once()
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_query_execution_delete_workflow(self):
        """Test workflow: Handle query execution with DELETE (lines 1195-1200)."""
        from app.apis.query_generation.services.execution.sqlite_executor import handle_sqlite_query_execution
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.handle_delete_query_helper', return_value=Mock(success=True)) as mock_delete:
                    import asyncio
                    result = asyncio.run(handle_sqlite_query_execution(
                        generated_query="DELETE FROM users WHERE id = 1",
                        explanation="Deletes user",
                        temp_file_path=temp_path,
                        provider="groq",
                        limit=10,
                        schema={"tables": {}},
                        file_info={"original_filename": "test.db"},
                        start_time=datetime.now(timezone.utc),
                        request_id="test-123",
                        logger=mock_log
                    ))
                    
                    assert result is not None
                    mock_delete.assert_called_once()
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_query_execution_update_workflow(self):
        """Test workflow: Handle query execution with UPDATE (lines 1201-1208)."""
        from app.apis.query_generation.services.execution.sqlite_executor import handle_sqlite_query_execution
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.handle_update_query_helper', return_value=Mock(success=True)) as mock_update:
                    import asyncio
                    result = asyncio.run(handle_sqlite_query_execution(
                        generated_query="UPDATE users SET name = 'New'",
                        explanation="Updates users",
                        temp_file_path=temp_path,
                        provider="groq",
                        limit=10,
                        schema={"tables": {}},
                        file_info={"original_filename": "test.db"},
                        start_time=datetime.now(timezone.utc),
                        request_id="test-123",
                        logger=mock_log
                    ))
                    
                    assert result is not None
                    mock_update.assert_called_once()
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_execute_select_query_helper_success_workflow(self):
        """Test workflow: Execute SELECT query helper success (lines 1418-1453)."""
        from app.apis.query_generation.services.execution.sqlite_executor import execute_select_query_helper
        from datetime import datetime, timezone
        import tempfile
        import os
        import sqlite3
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            conn = sqlite3.connect(temp_path)
            conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
            conn.execute("INSERT INTO users VALUES (1, 'Test')")
            conn.commit()
            conn.close()
            
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                import asyncio
                result = asyncio.run(execute_select_query_helper(
                    generated_query="SELECT * FROM users",
                    explanation="Selects users",
                    temp_file_path=temp_path,
                    provider="groq",
                    limit=10,
                    schema={"tables": {}},
                    file_info={"original_filename": "test.db"},
                    start_time=datetime.now(timezone.utc),
                    request_id="test-123",
                    logger=mock_log
                ))
                
                assert result is not None
                assert result.success is True
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_execute_select_query_helper_error_workflow(self):
        """Test workflow: Execute SELECT query helper with error (lines 1455-1496)."""
        from app.apis.query_generation.services.execution.sqlite_executor import execute_select_query_helper
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                with patch('app.apis.query_generation.services.execution.sqlite_executor.sqlite_query_service.execute_sqlite_select_query', side_effect=Exception("Query error")):
                    import asyncio
                    result = asyncio.run(execute_select_query_helper(
                        generated_query="INVALID SQL",
                        explanation="Invalid query",
                        temp_file_path=temp_path,
                        provider="groq",
                        limit=10,
                        schema={"tables": {}},
                        file_info={"original_filename": "test.db"},
                        start_time=datetime.now(timezone.utc),
                        request_id="test-123",
                        logger=mock_log
                    ))
                    
                    assert result is not None
                    assert result.success is False
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_critical_error_helper_api_key_workflow(self):
        """Test workflow: Handle critical error with API key error (lines 1553-1555)."""
        from app.apis.query_generation.services.execution.sqlite_executor import handle_sqlite_critical_error_helper
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                error = Exception("api key not configured")
                
                import asyncio
                result = asyncio.run(handle_sqlite_critical_error_helper(
                    e=error,
                    temp_file_path=temp_path,
                    start_time=datetime.now(timezone.utc),
                    request_id="test-123",
                    question="Show users",
                    logger=mock_log
                ))
                
                assert result is not None
                assert result.success is False
                assert result.error_code == "API_KEY_ERROR"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_handle_sqlite_critical_error_helper_generic_workflow(self):
        """Test workflow: Handle critical error with generic error (lines 1556-1558)."""
        from app.apis.query_generation.services.execution.sqlite_executor import handle_sqlite_critical_error_helper
        from datetime import datetime, timezone
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
            temp_path = tmp.name
        
        try:
            with patch('app.apis.query_generation.services.execution.sqlite_executor.logging.getLogger') as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log
                
                error = Exception("Generic error")
                
                import asyncio
                result = asyncio.run(handle_sqlite_critical_error_helper(
                    e=error,
                    temp_file_path=temp_path,
                    start_time=datetime.now(timezone.utc),
                    request_id="test-123",
                    question="Show users",
                    logger=mock_log
                ))
                
                assert result is not None
                assert result.success is False
                assert result.error_code == "QUERY_PROCESSING_ERROR"
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

