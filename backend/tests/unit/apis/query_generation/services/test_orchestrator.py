
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone

from app.apis.query_generation.services.orchestrator import query_orchestration_service
from app.apis.query_generation import schemas
from app.core.schemas import DetailedResponse
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from fastapi import HTTPException, UploadFile

@pytest.fixture
def mock_db():
    return Mock()

@pytest.fixture
def orchestrator():
    # Reset internal dependencies with mocks before each test if needed
    query_orchestration_service.core_workflow = Mock()
    query_orchestration_service.core_workflow.process = AsyncMock()
    return query_orchestration_service

class TestQueryOrchestrationService:
    @pytest.mark.asyncio
    async def test_generate_and_execute_success(self, orchestrator, mock_db):
        request = Mock(spec=schemas.GenerateQueryRequest)
        request.question = "test question"
        request.provider = "openai"
        conn_request = Mock(spec=DatabaseConnectionRequest)
        
        expected_response = DetailedResponse(success=True, message="Success")
        orchestrator.core_workflow.process.return_value = expected_response
        
        # Mock adapter
        with patch.object(orchestrator.standard_adapter, 'adapt', new_callable=AsyncMock) as mock_adapt:
            mock_input = Mock(spec=CoreWorkflowInput)
            mock_adapt.return_value = mock_input
            
            response = await orchestrator.generate_and_execute(request, conn_request, mock_db)
            
            assert response == expected_response
            mock_adapt.assert_called_once()
            orchestrator.core_workflow.process.assert_called_once_with(mock_input, mock_db)

    @pytest.mark.asyncio
    async def test_generate_and_execute_error(self, orchestrator, mock_db):
        request = Mock(spec=schemas.GenerateQueryRequest)
        request.question = "test question"
        conn_request = Mock(spec=DatabaseConnectionRequest)
        
        # Mock adapter to raise exception
        with patch.object(orchestrator.standard_adapter, 'adapt', new_callable=AsyncMock) as mock_adapt:
            mock_adapt.side_effect = Exception("Adapter Error")
            
            with pytest.raises(HTTPException) as exc:
                await orchestrator.generate_and_execute(request, conn_request, mock_db)
            
            assert exc.value.status_code == 500

    @pytest.mark.asyncio
    async def test_generate_and_execute_sqlite_success(self, orchestrator, mock_db):
        file = Mock(spec=UploadFile)
        question = "test sqlite"
        provider = "gemini"
        limit = 100
        model_config_str = "{}"
        
        expected_response = DetailedResponse(success=True, message="SQLite Success")
        orchestrator.core_workflow.process.return_value = expected_response
        
        # Mock adapter
        with patch.object(orchestrator.sqlite_adapter, 'adapt', new_callable=AsyncMock) as mock_adapt:
            mock_input = Mock(spec=CoreWorkflowInput)
            temp_path = "/tmp/test.db"
            mock_adapt.return_value = (mock_input, temp_path)
            
            # Mock os.path.exists and os.unlink for cleanup
            with patch('os.path.exists', return_value=True), patch('os.unlink') as mock_unlink:
                response = await orchestrator.generate_and_execute_sqlite(
                    file, question, provider, limit, model_config_str, mock_db
                )
                
                assert response == expected_response
                mock_unlink.assert_called_once_with(temp_path)

    @pytest.mark.asyncio
    async def test_execute_insert_success(self, orchestrator, mock_db):
        conn_request = Mock(spec=DatabaseConnectionRequest)
        conn_request.database_type = "postgresql"
        sql_query = "INSERT INTO users VALUES (1)"
        
        with patch('app.apis.query_generation.services.orchestrator.is_insert_query', return_value=True), \
             patch('app.apis.query_generation.services.orchestrator.execute_insert_query_and_build_response', new_callable=AsyncMock) as mock_exec:
            
            mock_exec.return_value = DetailedResponse(success=True, message="Insert Success")
            
            response = await orchestrator.execute_insert(conn_request, sql_query, mock_db)
            assert response.success is True

    @pytest.mark.asyncio
    async def test_execute_insert_invalid_query(self, orchestrator, mock_db):
        conn_request = Mock(spec=DatabaseConnectionRequest)
        sql_query = "SELECT * FROM users"
        
        with patch('app.apis.query_generation.services.orchestrator.is_insert_query', return_value=False):
            with pytest.raises(HTTPException) as exc:
                await orchestrator.execute_insert(conn_request, sql_query, mock_db)
            assert exc.value.status_code == 400

    @pytest.mark.asyncio
    async def test_execute_update_success(self, orchestrator, mock_db):
        conn_request = Mock(spec=DatabaseConnectionRequest)
        conn_request.database_type = "postgresql"
        sql_query = "UPDATE users SET name='test'"
        
        with patch('app.apis.query_generation.services.orchestrator.query_executor.execute_query', new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = ([{"rows_affected": 1}], [], 1)
            
            response = await orchestrator.execute_update(conn_request, sql_query, mock_db)
            assert response.success is True
            assert "executed" in response.message

    @pytest.mark.asyncio
    async def test_execute_update_invalid_query_type(self, orchestrator, mock_db):
        conn_request = Mock(spec=DatabaseConnectionRequest)
        conn_request.database_type = "postgresql"
        sql_query = "SELECT * FROM users"
        
        with pytest.raises(HTTPException) as exc:
            await orchestrator.execute_update(conn_request, sql_query, mock_db)
        assert exc.value.status_code == 400

    @pytest.mark.asyncio
    async def test_validate_query_success(self, orchestrator, mock_db):
        request = Mock(spec=schemas.QueryValidationRequest)
        request.sql_query = "SELECT * FROM users"
        request.provider = "groq"
        # Fix: Ensure request has these attributes or the mock will fail attribute access in the code under test
        request.database_type = "postgresql"
        request.schema = {}

        with patch('app.apis.query_generation.services.orchestrator.get_nlp_client') as mock_get_client, \
             patch('app.apis.query_generation.services.orchestrator.QueryValidator') as MockValidator:
            
            mock_validator_instance = MockValidator.return_value
            mock_validator_instance.validate_query = AsyncMock(return_value={"valid": True})
            
            response = await orchestrator.validate_query(request, mock_db)
            assert response.success is True
            assert response.data["valid"] is True

    @pytest.mark.asyncio
    async def test_explain_query_success(self, orchestrator, mock_db):
        request = Mock(spec=schemas.QueryExplanationRequest)
        request.sql_query = "SELECT * FROM users"
        request.provider = "groq"
        request.database_type = "postgresql"
        request.schema = {}
        
        with patch('app.apis.query_generation.services.orchestrator.get_nlp_client') as mock_get_client, \
             patch('app.apis.query_generation.services.orchestrator.QueryValidator') as MockValidator:
             
            mock_validator_instance = MockValidator.return_value
            mock_validator_instance.explain_query = AsyncMock(return_value={"explanation": "Gets users"})
            
            response = await orchestrator.explain_query(request, mock_db)
            assert response.success is True
            assert response.data["explanation"] == "Gets users"

    @pytest.mark.asyncio
    async def test_analyze_schema_success(self, orchestrator, mock_db):
        request = Mock(spec=schemas.SchemaAnalysisRequest)
        request.schema = {}
        request.database_type = "postgresql"
        
        with patch('app.apis.query_generation.services.orchestrator.SchemaAnalyzer') as MockAnalyzer:
            mock_instance = MockAnalyzer.return_value
            mock_instance.analyze_schema.return_value = {"insights": []}
            
            response = await orchestrator.analyze_schema(request, mock_db)
            assert response.success is True

