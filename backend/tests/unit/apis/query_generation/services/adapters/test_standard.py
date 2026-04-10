
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone
from app.apis.query_generation.services.adapters.standard import (
    StandardAdapter,
    extract_elasticsearch_index_from_question
)
from app.apis.query_generation import schemas
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.apis.query_generation.schemas.internal import CoreWorkflowInput

class TestExtractElasticsearchIndex:
    @pytest.mark.parametrize("question, expected_index, expected_question", [
        ("show me data from test_index", "test_index", "show me data"),
        ("records in my-index-001", "my-index-001", "records"),
        ("index custom_index describe", "custom_index", "describe"),
        ("table analytics_data", "analytics_data", ""), # "table" pattern removes everything
        ("no index here", "here", "no"), # "here" extracted, "index here" removed -> "no " -> "no"
        ("from the table", None, "from the table"), # "the" is a common word
        ("in a house", None, "in a house"), # "a" is a common word
    ])
    def test_extract_elasticsearch_index(self, question, expected_index, expected_question):
        extracted, normalized = extract_elasticsearch_index_from_question(question)
        assert extracted == expected_index
        assert normalized == expected_question

@pytest.mark.asyncio
class TestStandardAdapter:
    @pytest.fixture
    def adapter(self):
        return StandardAdapter()

    @pytest.fixture
    def mock_request(self):
        req = Mock(spec=schemas.GenerateQueryRequest)
        req.question = "show users"
        req.limit = 10
        req.provider = "openai"
        req.database = ""  # Default empty string instead of None
        # Mocking config_extractor.extract_from_request result
        req.model_config = None 
        return req

    @pytest.fixture
    def mock_conn_request(self):
        return DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            username="test_user",
            password="test_password",
            database="test_db"
        )

    async def test_adapt_standard_flow(self, adapter, mock_request, mock_conn_request):
        request_id = "req-123"
        start_time = datetime.now(timezone.utc)
        
        with patch("app.apis.query_generation.services.adapters.standard.fetch_and_validate_schema", new_callable=AsyncMock) as mock_fetch, \
             patch("app.apis.query_generation.services.adapters.standard.model_config_extractor") as mock_extractor, \
             patch("app.apis.query_generation.services.adapters.standard.ModelConfigExtractor.get_provider_with_fallback") as mock_get_provider:
            
            mock_fetch.return_value = {"tables": {}}
            mock_extractor.extract_from_request.return_value = None
            mock_get_provider.return_value = "openai"
            
            result = await adapter.adapt(mock_request, mock_conn_request, request_id, start_time)
            
            assert isinstance(result, CoreWorkflowInput)
            assert result.question == "show users"
            assert result.schema == {"tables": {}}
            assert result.conn_request == mock_conn_request

    async def test_adapt_elasticsearch_override(self, adapter, mock_request):
        request_id = "req-es"
        start_time = datetime.now(timezone.utc)
        
        mock_request.question = "from logs_index show failures"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            database="default_index",
            username="es_user",
            password="es_password"
        )
        
        with patch("app.apis.query_generation.services.adapters.standard.fetch_and_validate_schema", new_callable=AsyncMock) as mock_fetch, \
             patch("app.apis.query_generation.services.adapters.standard.model_config_extractor"), \
             patch("app.apis.query_generation.services.adapters.standard.ModelConfigExtractor.get_provider_with_fallback"):
            
            mock_fetch.return_value = {"mapping": {}}
            
            result = await adapter.adapt(mock_request, conn_request, request_id, start_time)
            
            assert result.conn_request.database == "logs_index"
            assert result.question == "show failures"

    async def test_adapt_database_override_from_request(self, adapter, mock_request, mock_conn_request):
        request_id = "req-db"
        start_time = datetime.now(timezone.utc)
        
        mock_request.database = "target_db"
        
        with patch("app.apis.query_generation.services.adapters.standard.fetch_and_validate_schema", new_callable=AsyncMock) as mock_fetch, \
             patch("app.apis.query_generation.services.adapters.standard.model_config_extractor"), \
             patch("app.apis.query_generation.services.adapters.standard.ModelConfigExtractor.get_provider_with_fallback"):
            
            mock_fetch.return_value = {}
            
            result = await adapter.adapt(mock_request, mock_conn_request, request_id, start_time)
            
            assert result.conn_request.database == "target_db"
            assert mock_conn_request.database == "target_db"

    async def test_adapt_elasticsearch_no_index_in_question(self, adapter, mock_request):
        request_id = "req-es-def"
        start_time = datetime.now(timezone.utc)
        
        mock_request.question = "show failures"
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            database="default_index",
            username="es_user",
            password="es_password"
        )
        
        with patch("app.apis.query_generation.services.adapters.standard.fetch_and_validate_schema", new_callable=AsyncMock) as mock_fetch, \
             patch("app.apis.query_generation.services.adapters.standard.model_config_extractor"), \
             patch("app.apis.query_generation.services.adapters.standard.ModelConfigExtractor.get_provider_with_fallback"):
            
            mock_fetch.return_value = {}
            
            result = await adapter.adapt(mock_request, conn_request, request_id, start_time)
            
            assert result.conn_request.database == "default_index"
            assert result.question == "show failures"
            
    async def test_adapt_elasticsearch_no_index_at_all(self, adapter, mock_request):
        request_id = "req-es-none"
        start_time = datetime.now(timezone.utc)
        
        mock_request.question = "show failures"
        # Database cannot be None, must be empty string if not provided
        conn_request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            database="", 
            username="es_user",
            password="es_password"
        )
        
        with patch("app.apis.query_generation.services.adapters.standard.fetch_and_validate_schema", new_callable=AsyncMock) as mock_fetch, \
             patch("app.apis.query_generation.services.adapters.standard.model_config_extractor"), \
             patch("app.apis.query_generation.services.adapters.standard.ModelConfigExtractor.get_provider_with_fallback"):
            
            mock_fetch.return_value = {}
            
            result = await adapter.adapt(mock_request, conn_request, request_id, start_time)
            
            # Should basically proceed with empty or None database, and log warning
            # The adapter doesn't set a default if none is found, it just logs
            assert result.conn_request.database == ""

    async def test_extract_elasticsearch_index_case_insensitive(self):
        # Additional coverage for regex
        question = "FROM MyIndex show data"
        extracted, normalized = extract_elasticsearch_index_from_question(question)
        assert extracted == "MyIndex"
        assert normalized == "show data"

    def test_extract_elasticsearch_index_multiple_matches(self):
        # Should pick the first one
        question = "from index1 and in index2"
        extracted, normalized = extract_elasticsearch_index_from_question(question)
        assert extracted == "index1"
        assert "in index2" in normalized # 'in index2' remains because we break after first match? 
        # Actually logic says: return extracted_index without looping further?
        # Yes, line 66: break
