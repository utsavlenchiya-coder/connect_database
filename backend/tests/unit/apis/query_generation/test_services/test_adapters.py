"""
Unit tests for app.apis.query_generation.services.adapters modules.

Tests StandardAdapter and SQLiteAdapter functionality.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from fastapi import UploadFile
from app.apis.query_generation.services.adapters.standard import StandardAdapter, extract_elasticsearch_index_from_question
from app.apis.query_generation.services.adapters.sqlite_adapter import SQLiteAdapter
from app.apis.query_generation import schemas
from app.apis.query_generation.schemas.internal import CoreWorkflowInput


@pytest.mark.unit
class TestStandardAdapter:
    """Unit tests for StandardAdapter."""

    def test_standard_adapter_initialization(self):
        """Test StandardAdapter initialization."""
        adapter = StandardAdapter()

        assert adapter is not None
        assert hasattr(adapter, 'config_extractor')
        assert hasattr(adapter, 'logger')

    def test_extract_elasticsearch_index_from_question_with_in(self):
        """Test extracting index from question with 'in' pattern."""
        question = "Find records in sample_products"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index == "sample_products"
        assert normalized_question == "Find records"

    def test_extract_elasticsearch_index_from_question_with_index(self):
        """Test extracting index from question with 'index' pattern."""
        question = "Search index my_index"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index == "my_index"
        assert normalized_question == "Search"

    def test_extract_elasticsearch_index_from_question_with_table(self):
        """Test extracting index from question with 'table' pattern."""
        question = "Query table user_data"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index == "user_data"
        assert normalized_question == "Query"

    def test_extract_elasticsearch_index_from_question_no_match(self):
        """Test extracting index when no pattern matches."""
        question = "Show all users"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index is None
        assert normalized_question == "Show all users"

    def test_extract_elasticsearch_index_from_question_common_word(self):
        """Test extracting index when potential match is a common word."""
        question = "Show data from the table"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index is None
        assert normalized_question == "Show data from the table"

    def test_extract_elasticsearch_index_from_question_short_word(self):
        """Test extracting index when potential match is too short."""
        question = "Show data from a"
        extracted_index, normalized_question = extract_elasticsearch_index_from_question(question)

        assert extracted_index is None
        assert normalized_question == "Show data from a"


@pytest.mark.unit
class TestSQLiteAdapter:
    """Unit tests for SQLiteAdapter."""

    def test_sqlite_adapter_initialization(self):
        """Test SQLiteAdapter initialization."""
        adapter = SQLiteAdapter()

        assert adapter is not None
        assert hasattr(adapter, 'config_extractor')
        assert hasattr(adapter, 'logger')

    @pytest.mark.asyncio
    async def test_adapt_success(self):
        """Test SQLiteAdapter adapt method success."""
        adapter = SQLiteAdapter()
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"

        request_id = "test_req"
        start_time = datetime.now(timezone.utc)

        mock_conn_request = MagicMock()
        mock_file_info = {"size": 1000, "filename": "test.db"}
        temp_file_path = "/tmp/test.db"
        mock_schema = {"tables": {}}

        with patch('app.apis.query_generation.services.adapters.sqlite_adapter.setup_sqlite_file_and_connection', new_callable=AsyncMock) as mock_setup, \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.fetch_sqlite_schema_helper', new_callable=AsyncMock) as mock_fetch_schema, \
             patch.object(adapter.config_extractor, 'extract_from_json_string', return_value=None), \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.ModelConfigExtractor.get_provider_with_fallback', return_value=schemas.NLPProvider.GROQ):

            mock_setup.return_value = (temp_file_path, mock_file_info, mock_conn_request)
            mock_fetch_schema.return_value = mock_schema

            result, returned_temp_path = await adapter.adapt(
                file=mock_file,
                question="Show all users",
                provider="groq",
                limit=10,
                model_config_str="{}",
                request_id=request_id,
                start_time=start_time
            )

            assert isinstance(result, CoreWorkflowInput)
            assert result.question == "Show all users"
            assert result.provider == schemas.NLPProvider.GROQ
            assert result.conn_request == mock_conn_request
            assert result.schema == mock_schema
            assert result.limit == 10
            assert result.request_id == request_id
            assert result.start_time == start_time
            assert result.temp_file_path == temp_file_path
            assert result.file_info == mock_file_info
            assert returned_temp_path == temp_file_path

    @pytest.mark.asyncio
    async def test_adapt_with_model_config(self):
        """Test SQLiteAdapter adapt method with model config."""
        adapter = SQLiteAdapter()
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"

        request_id = "test_req"
        start_time = datetime.now(timezone.utc)

        mock_conn_request = MagicMock()
        mock_file_info = {"size": 1000, "filename": "test.db"}
        temp_file_path = "/tmp/test.db"
        mock_schema = {"tables": {}}

        mock_model_config = MagicMock()
        mock_model_config.dict.return_value = {"model": "test"}
        mock_model_config.provider = "openai"

        with patch('app.apis.query_generation.services.adapters.sqlite_adapter.setup_sqlite_file_and_connection', new_callable=AsyncMock) as mock_setup, \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.fetch_sqlite_schema_helper', new_callable=AsyncMock) as mock_fetch_schema, \
             patch.object(adapter.config_extractor, 'extract_from_json_string', return_value=mock_model_config), \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.ModelConfigExtractor.get_provider_with_fallback', return_value=schemas.NLPProvider.OPENAI):

            mock_setup.return_value = (temp_file_path, mock_file_info, mock_conn_request)
            mock_fetch_schema.return_value = mock_schema

            result, returned_temp_path = await adapter.adapt(
                file=mock_file,
                question="Show all users",
                provider="groq",
                limit=10,
                model_config_str='{"provider": "openai"}',
                request_id=request_id,
                start_time=start_time
            )

            assert isinstance(result, CoreWorkflowInput)
            assert result.model_config == mock_model_config
            assert result.provider == schemas.NLPProvider.OPENAI

    @pytest.mark.asyncio
    async def test_adapt_provider_fallback(self):
        """Test SQLiteAdapter adapt method provider fallback."""
        adapter = SQLiteAdapter()
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "test.db"

        request_id = "test_req"
        start_time = datetime.now(timezone.utc)

        mock_conn_request = MagicMock()
        mock_file_info = {"size": 1000, "filename": "test.db"}
        temp_file_path = "/tmp/test.db"
        mock_schema = {"tables": {}}

        with patch('app.apis.query_generation.services.adapters.sqlite_adapter.setup_sqlite_file_and_connection', new_callable=AsyncMock) as mock_setup, \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.fetch_sqlite_schema_helper', new_callable=AsyncMock) as mock_fetch_schema, \
             patch.object(adapter.config_extractor, 'extract_from_json_string', return_value=None), \
             patch('app.apis.query_generation.services.adapters.sqlite_adapter.ModelConfigExtractor.get_provider_with_fallback', return_value=schemas.NLPProvider.GROQ) as mock_fallback:

            mock_setup.return_value = (temp_file_path, mock_file_info, mock_conn_request)
            mock_fetch_schema.return_value = mock_schema

            result, returned_temp_path = await adapter.adapt(
                file=mock_file,
                question="Show all users",
                provider=None,
                limit=10,
                model_config_str="{}",
                request_id=request_id,
                start_time=start_time
            )

            mock_fallback.assert_called_once_with(None, None)
            assert result.provider == schemas.NLPProvider.GROQ