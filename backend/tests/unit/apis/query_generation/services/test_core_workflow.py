import sys
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone

from app.apis.query_generation.services.core_workflow import CoreWorkflow
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.analysis.intent import IntentType
from app.apis.query_generation.services.strategies.exceptions import StrategyExecutionError
from app.core.schemas import DetailedResponse
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation.utils.model_config import AIModelConfig
from fastapi.exceptions import HTTPException

# Helper to get module to avoid shadowing issues
def get_cw_module():
    return sys.modules["app.apis.query_generation.services.core_workflow"]

@pytest.fixture
def core_workflow_instance():
    intent_detector = Mock()
    intent_detector.detect_intent = AsyncMock()
    
    query_validator = Mock()
    query_validator.validate_query = AsyncMock()
    
    schema_analyzer = Mock()
    schema_analyzer.analyze_schema = AsyncMock()
    
    error_handler = Mock()
    # handle_critical_error is sync or async? It is called as non-async in process() line 143: return self.error_handler.handle_critical_error(...)
    # wait, process is async. line 143 return ...
    # ErrorHandler.handle_critical_error might be sync.
    # But checking usage in process exception handler: it just returns the result.
    
    return CoreWorkflow(
        intent_detector=intent_detector,
        query_validator=query_validator,
        schema_analyzer=schema_analyzer,
        error_handler=error_handler
    )

@pytest.fixture
def mock_db():
    return Mock()

@pytest.fixture
def workflow_input():
    return CoreWorkflowInput(
        request_id="test-req-id",
        question="Select all users",
        provider="gemini",
        limit=100,
        conn_request=DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="user",
            password="pw",
            database="db"
        ),
        schema={"tables": {"users": []}},
        model_config=AIModelConfig(provider="gemini", api_key="valid-test-api-key", model_name="gemini-pro"),
        start_time=datetime.now(timezone.utc)
    )

@pytest.fixture
def mock_get_nlp_client():
    with patch.object(get_cw_module(), "get_nlp_client") as mock:
        yield mock

@pytest.fixture
def mock_get_strategy_global():
    with patch.object(get_cw_module(), "get_strategy") as mock:
        yield mock

@pytest.fixture
def mock_strategy():
    strategy = Mock()
    strategy.fix_query_format.return_value = "SELECT * FROM users"
    strategy.check_safety_restrictions = AsyncMock(return_value=None)
    strategy.execute_query = AsyncMock(return_value=DetailedResponse(success=True, message="Success"))
    return strategy

@pytest.mark.asyncio
class TestCoreWorkflow:

    async def test_detect_and_handle_intent_query(self, core_workflow_instance, workflow_input, mock_db):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = None # QUERY_EXECUTION
        
        result = await core_workflow_instance._detect_and_handle_intent(workflow_input, mock_db)
        
        assert result is None

    async def test_process_ask_user_intent(self, core_workflow_instance, workflow_input, mock_db, mock_get_nlp_client):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = IntentType.ASK_USER
        
        result = await core_workflow_instance.process(workflow_input, mock_db)
        
        assert result.success is True
        assert result.data["intent"] == "ask_user"

    async def test_process_relationship_explanation_intent(self, core_workflow_instance, workflow_input, mock_db, mock_get_nlp_client):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = IntentType.RELATIONSHIP_EXPLANATION
        
        with patch.object(get_cw_module(), "handle_relationship_explanation", new_callable=AsyncMock) as mock_handle:
            mock_handle.return_value = DetailedResponse(success=True, message="Explained")
            
            result = await core_workflow_instance.process(workflow_input, mock_db)
            
            assert result.success is True
            mock_handle.assert_called_once()

    async def test_process_query_execution_success(self, core_workflow_instance, workflow_input, mock_db, mock_strategy):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = None
        
        with patch.object(get_cw_module(), "generate_sql_query", new_callable=AsyncMock) as mock_gen_query:
            mock_gen_query.return_value = ("SELECT * FROM users", "Explanation", None)
            
            with patch.object(get_cw_module(), "get_strategy", return_value=mock_strategy):
                result = await core_workflow_instance.process(workflow_input, mock_db)
                
                assert result.success is True
                mock_strategy.execute_query.assert_called_once()

    def test_process_create_table_error_message(self, core_workflow_instance, workflow_input):
        query = "Create table operations are not supported"
        result = core_workflow_instance._check_create_table_error(query, workflow_input)
        
        assert result is not None
        assert result.success is False
        assert result.error_code == "CREATE_TABLE_ERROR"

    async def test_process_safety_restriction_failure(self, core_workflow_instance, workflow_input, mock_db, mock_strategy):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = None
        mock_strategy.check_safety_restrictions.return_value = DetailedResponse(success=False, message="Unsafe")
        
        with patch.object(core_workflow_instance, "_generate_query", new_callable=AsyncMock) as mock_gen_query:
            mock_gen_query.return_value = ("DROP TABLE users", "Exp", None)
            
            with patch.object(get_cw_module(), "get_strategy", return_value=mock_strategy):
                result = await core_workflow_instance.process(workflow_input, mock_db)
                
                assert result.success is False
                assert result.message == "Unsafe"

    async def test_process_strategy_execution_error(self, core_workflow_instance, workflow_input, mock_db, mock_strategy):
        core_workflow_instance._intent_detector_class.detect_intent.return_value = None
        mock_strategy.execute_query.side_effect = StrategyExecutionError("Execution failed", "EXEC_ERR")
        core_workflow_instance.error_handler.build_error_response.return_value = DetailedResponse(success=False, message="Error Handled")

        with patch.object(core_workflow_instance, "_generate_query", new_callable=AsyncMock) as mock_gen_query:
            mock_gen_query.return_value = ("SELECT * FROM users", "Exp", None)
            
            with patch.object(get_cw_module(), "get_strategy", return_value=mock_strategy):
                result = await core_workflow_instance.process(workflow_input, mock_db)
                
                core_workflow_instance.error_handler.build_error_response.assert_called_once()
                assert result.message == "Error Handled"

    async def test_process_general_exception(self, core_workflow_instance, workflow_input, mock_db):
        core_workflow_instance._intent_detector_class.detect_intent.side_effect = Exception("General Error")
        core_workflow_instance.error_handler.handle_critical_error.return_value = DetailedResponse(success=False, message="Critical Error")

        result = await core_workflow_instance.process(workflow_input, mock_db)
        
        core_workflow_instance.error_handler.handle_critical_error.assert_called_once()
        assert result.message == "Critical Error"

    async def test_detect_and_handle_intent_default_detector(self, workflow_input, mock_db, mock_get_strategy_global):
        workflow = CoreWorkflow() 
        
        with patch.object(get_cw_module(), "IntentDetector") as MockDetectorClass:
            mock_svc = AsyncMock()
            mock_svc.detect_intent.return_value = IntentType.ASK_USER
            MockDetectorClass.return_value = mock_svc
            
            with patch.object(get_cw_module(), "get_nlp_client"):
                result = await workflow._detect_and_handle_intent(workflow_input, mock_db)
                
                assert result.data["intent"] == "ask_user"

    async def test_generate_query_standard(self, core_workflow_instance, workflow_input, mock_db, mock_get_nlp_client):
        workflow_input.temp_file_path = None
        
        with patch.object(get_cw_module(), "generate_sql_query", new_callable=AsyncMock) as mock_fn:
            mock_fn.return_value = ("SELECT 1", "Exp", None)
            
            q, e, w = await core_workflow_instance._generate_query(workflow_input, mock_db)
            
            assert q == "SELECT 1"
            mock_fn.assert_called_once()

    async def test_generate_query_sqlite_file(self, core_workflow_instance, workflow_input, mock_db):
        workflow_input.temp_file_path = "/tmp/db.sqlite"
        workflow_input.conn_request.database_type = DatabaseType.SQLITE
        
        with patch.object(get_cw_module(), "generate_sqlite_query_helper", new_callable=AsyncMock) as mock_helper:
            mock_helper.return_value = ("SELECT 1", "Exp")
            
            with patch("app.apis.query_generation.services.generation.engine._maybe_generate_insert_warning_safe", new_callable=AsyncMock) as mock_warn:
                mock_warn.return_value = None
                
                q, e, w = await core_workflow_instance._generate_query(workflow_input, mock_db)
                
                assert q == "SELECT 1"
                mock_helper.assert_called_once()
