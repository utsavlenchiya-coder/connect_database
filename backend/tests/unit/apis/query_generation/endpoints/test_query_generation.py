import pytest
from unittest.mock import Mock, patch, AsyncMock
from fastapi.testclient import TestClient
from datetime import datetime, timezone
import json

from app.main import app
from app.apis.query_generation.schemas.requests import GenerateQueryRequest, NLPProvider, ModelConfig
from app.core.schemas import DetailedResponse, APIResponse
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.deps import get_current_connection, get_ai_config
from app.apis.auth.schemas import AIKeyRequest
from app.database import get_db

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def mock_conn_request():
    return DatabaseConnectionRequest(
        database_type=DatabaseType.POSTGRESQL,
        host="localhost",
        port=5432,
        username="user",
        password="pw",
        database="db"
    )

@pytest.fixture
def mock_orchestrator():
    with patch("app.apis.query_generation.endpoints.query_generation.query_orchestration_service") as mock:
        mock.generate_and_execute = AsyncMock()
        mock.generate_and_execute_sqlite = AsyncMock()
        yield mock

class TestQueryGenerationEndpoints:
    
    def test_generate_and_execute_success(self, client, mock_conn_request, mock_orchestrator):
        # Override dependencies
        app.dependency_overrides[get_current_connection] = lambda: mock_conn_request
        app.dependency_overrides[get_ai_config] = lambda: None
        app.dependency_overrides[get_db] = lambda: Mock()
        
        # Setup mock response parameters
        mock_response = DetailedResponse(
            success=True,
            message="Query executed successfully",
            data={"rows": [{"id": 1, "name": "Test"}], "generated_query": "SELECT * FROM users"}
        )
        mock_orchestrator.generate_and_execute.return_value = mock_response
        
        # Prepare request body
        payload = {
            "question": "Show all users",
            "provider": "gemini",
            "model_config": {
                "provider": "gemini",
                "model_name": "gemini-pro",
                "api_key": "valid-api-key-12345"
            },
            "connection": { # Included for validation but overridden by dependency
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "db"
            }
        }
        
        response = client.post("/api/v1/query-generation/generate-and-execute", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Query executed successfully"
        assert data["data"]["rows"] == [{"id": 1, "name": "Test"}]
        
        # Verify orchestrator called
        mock_orchestrator.generate_and_execute.assert_called_once()
        
        # Cleanup
        app.dependency_overrides = {}

    def test_generate_and_execute_sqlite_success(self, client, mock_orchestrator):
        # Override dependencies
        app.dependency_overrides[get_ai_config] = lambda: None
        app.dependency_overrides[get_db] = lambda: Mock()
        
        mock_response = DetailedResponse(
            success=True,
            message="SQLite query executed",
            data={"rows": [{"val": 1}], "generated_query": "SELECT 1"}
        )
        mock_orchestrator.generate_and_execute_sqlite.return_value = mock_response
        
        # Prepare multipart request
        files = {
            'file': ('test.db', b'sqlite-content', 'application/x-sqlite3')
        }
        data = {
            'question': 'Select value',
            'provider': 'gemini',
            'limit': 100
        }
        
        response = client.post("/api/v1/query-generation/generate-and-execute-sqlite", files=files, data=data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "SQLite query executed"
        
        mock_orchestrator.generate_and_execute_sqlite.assert_called_once()
        app.dependency_overrides = {}

    def test_generate_and_execute_with_auth_token_config(self, client, mock_conn_request, mock_orchestrator):
        # Test usage of AI config from token
        ai_key = AIKeyRequest(provider="openai", api_key="sk-test-key-1234567890", model_name="gpt-4")
        
        app.dependency_overrides[get_current_connection] = lambda: mock_conn_request
        app.dependency_overrides[get_ai_config] = lambda: ai_key
        app.dependency_overrides[get_db] = lambda: Mock()
        
        mock_orchestrator.generate_and_execute.return_value = DetailedResponse(success=True, message="OK")
        
        payload = {
            "question": "Show users",
            "connection": {
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "db"
            }
            # No model_config in body
        }
        
        response = client.post("/api/v1/query-generation/generate-and-execute", json=payload)
        assert response.status_code == 200
        
        # Verify orchestrator called with config from token
        args, kwargs = mock_orchestrator.generate_and_execute.call_args
        query_req = args[0]
        assert query_req.ai_model_config.provider == "openai"
        assert query_req.ai_model_config.api_key == "sk-test-key-1234567890"
        
        app.dependency_overrides = {}

    def test_generate_and_execute_sqlite_invalid_config(self, client, mock_orchestrator):
        # Test invalid AI config in token
        ai_key = AIKeyRequest(provider="invalid", api_key="", model_name="")
        
        app.dependency_overrides[get_ai_config] = lambda: ai_key
        app.dependency_overrides[get_db] = lambda: Mock()
        
        files = {'file': ('test.db', b'content')}
        data = {'question': 'q'}
        
        response = client.post("/api/v1/query-generation/generate-and-execute-sqlite", files=files, data=data)
        
        # It should fail with 400 because provider 'invalid' is not supported
        assert response.status_code == 400
        assert "Invalid AI Configuration" in response.json()["detail"]
        
        app.dependency_overrides = {}
