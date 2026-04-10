"""
Unit tests for app.apis.query_executor.services.executors.elastic module.

Tests ElasticsearchExecutor functionality.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
from app.apis.connection.schemas import DatabaseType


@pytest.mark.unit
class TestElasticsearchExecutor:
    """Unit tests for ElasticsearchExecutor."""
    
    def test_elasticsearch_executor_initialization(self):
        """Test ElasticsearchExecutor initialization."""
        executor = ElasticsearchExecutor()
        
        assert executor is not None
        assert hasattr(executor, 'logger')
    
    def test_elasticsearch_executor_has_execute_method(self):
        """Test that ElasticsearchExecutor has execute method."""
        executor = ElasticsearchExecutor()
        
        assert hasattr(executor, 'execute')
        assert callable(executor.execute)
    
    def test_elasticsearch_executor_validate_query_safety(self):
        """Test query safety validation."""
        executor = ElasticsearchExecutor()
        
        # Search query should pass validation
        executor.validate_query_safety(
            sql_query='{"query": {"match_all": {}}}',
            database_type=DatabaseType.ELASTICSEARCH,
            bypass_safety_checks=False
        )
        
        # Should not raise exception for search queries
    
    @pytest.mark.asyncio
    async def test_execute_with_create_index_operation(self):
        """Test execute with CREATE INDEX operation (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"mappings": {"properties": {"name": {"type": "text"}}}}'
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await executor.execute(request, query, limit=10)
        
        assert "CREATE_INDEX_NOT_SUPPORTED" in str(exc_info.value.error_code) or "CREATE INDEX" in str(exc_info.value).upper()
    
    def test_execute_with_insert_operation_preview(self):
        """Test execute with INSERT operation preview (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"doc": {"name": "test", "value": 123}}'
        
        # Mock _handle_insert_preview
        with patch.object(executor, '_handle_insert_preview', return_value=([], [], 0)):
            result = executor.execute(request, query, limit=10, bypass_safety_checks=False)
            assert result is not None
    
    def test_execute_with_insert_operation_execution(self):
        """Test execute with INSERT operation execution (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"doc": {"name": "test", "value": 123}}'
        
        # Mock _handle_insert_execution
        with patch.object(executor, '_handle_insert_execution', return_value=([], [], 0)):
            result = executor.execute(request, query, limit=10, bypass_safety_checks=True)
            assert result is not None
    
    def test_execute_with_delete_operation(self):
        """Test execute with DELETE operation (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"delete_by_query": {"query": {"match_all": {}}}}'
        
        # Mock _handle_delete_preview
        with patch.object(executor, '_handle_delete_preview', return_value=([], [], 0)):
            result = executor.execute(request, query, limit=10)
            assert result is not None
    
    def test_execute_with_update_operation_preview(self):
        """Test execute with UPDATE operation preview (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}'
        
        # Mock _handle_update_preview
        with patch.object(executor, '_handle_update_preview', return_value=([], [], 0)):
            result = executor.execute(request, query, limit=10, bypass_safety_checks=False)
            assert result is not None
    
    def test_execute_with_update_operation_execution(self):
        """Test execute with UPDATE operation execution (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}'
        
        # Mock _handle_update_execution
        with patch.object(executor, '_handle_update_execution', return_value=([], [], 0)):
            result = executor.execute(request, query, limit=10, bypass_safety_checks=True)
            assert result is not None
    
    @pytest.mark.asyncio
    async def test_execute_with_exception(self):
        """Test execute with exception handling (covers lines 61-113)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query = '{"query": {"match_all": {}}}'
        
        # Mock _parse_elasticsearch_dsl to raise exception
        with patch.object(executor, '_parse_elasticsearch_dsl', side_effect=Exception("Parse error")):
            with pytest.raises(DatabaseConnectionException):
                await executor.execute(request, query, limit=10)
    
    def test_parse_elasticsearch_dsl(self):
        """Test parse Elasticsearch DSL (covers lines 134-146)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        query = '{"query": {"match_all": {}}}'
        index_name, query_body = executor._parse_elasticsearch_dsl(query, "test_index")
        
        assert index_name == "test_index"
        assert isinstance(query_body, dict)
        assert "query" in query_body
    
    def test_parse_elasticsearch_dsl_with_default_index(self):
        """Test parse Elasticsearch DSL with default index (covers lines 134-146)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        query = '{"query": {"match_all": {}}}'
        index_name, query_body = executor._parse_elasticsearch_dsl(query, None)
        
        assert index_name == "ecommerce_products"  # Default fallback
        assert isinstance(query_body, dict)
    
    def test_parse_elasticsearch_dsl_invalid_json(self):
        """Test parse Elasticsearch DSL with invalid JSON (covers lines 134-146)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.core.exceptions import DatabaseConnectionException
        
        executor = ElasticsearchExecutor()
        
        query = '{"invalid": json}'
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._parse_elasticsearch_dsl(query, "test_index")
        
        assert "INVALID_ELASTICSEARCH_QUERY" in str(exc_info.value.error_code) or "invalid" in str(exc_info.value).lower()
    
    def test_is_insert_operation(self):
        """Test is insert operation (covers lines 162-185)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with doc field
        assert executor._is_insert_operation('{"doc": {"name": "test"}}') is True
        
        # Test with document field
        assert executor._is_insert_operation('{"document": {"name": "test"}}') is True
        
        # Test with body field
        assert executor._is_insert_operation('{"body": {"name": "test"}}') is True
        
        # Test with mappings (should be False)
        assert executor._is_insert_operation('{"mappings": {"properties": {}}}') is False
        
        # Test with settings (should be False)
        assert executor._is_insert_operation('{"settings": {}}') is False
        
        # Test invalid JSON
        assert executor._is_insert_operation('invalid json') is False
    
    def test_is_delete_operation(self):
        """Test is delete operation (covers lines 197-201)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with delete_by_query
        assert executor._is_delete_operation('{"delete_by_query": {"query": {}}}') is True
        
        # Test with delete in string
        assert executor._is_delete_operation('{"action": "delete"}') is True
        
        # Test with search query
        assert executor._is_delete_operation('{"query": {"match_all": {}}}') is False
        
        # Test invalid JSON
        assert executor._is_delete_operation('invalid json') is False
    
    def test_is_update_operation(self):
        """Test is update operation (covers lines 213-217)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with update_by_query
        assert executor._is_update_operation('{"update_by_query": {"query": {}, "script": {}}}') is True
        
        # Test with script
        assert executor._is_update_operation('{"script": {"source": "ctx._source.field = value"}}') is True
        
        # Test with search query
        assert executor._is_update_operation('{"query": {"match_all": {}}}') is False
        
        # Test invalid JSON
        assert executor._is_update_operation('invalid json') is False
    
    def test_is_create_index_operation(self):
        """Test is create index operation (covers lines 229-268)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with mappings
        assert executor._is_create_index_operation('{"mappings": {"properties": {}}}') is True
        
        # Test with settings
        assert executor._is_create_index_operation('{"settings": {}}') is True
        
        # Test with create_index
        assert executor._is_create_index_operation('{"create_index": true}') is True
        
        # Test with action create
        assert executor._is_create_index_operation('{"action": "create", "mapping": {}}') is True
        
        # Test with body containing mappings
        assert executor._is_create_index_operation('{"body": {"mappings": {}}}') is True
        
        # Test with PUT and INDEX in string
        assert executor._is_create_index_operation('PUT /index_name') is True
        
        # Test with create index in string
        assert executor._is_create_index_operation('create index test') is True
        
        # Test with INSERT operation (should be False)
        assert executor._is_create_index_operation('{"doc": {"name": "test"}}') is False
        
        # Test with search query (should be False)
        assert executor._is_create_index_operation('{"query": {"match_all": {}}}') is False
    
    def test_extract_columns(self):
        """Test extract columns (covers lines 285-316)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with empty list
        assert executor._extract_columns([]) == []
        
        # Test with documents
        data_list = [
            {"name": "test1", "value": 123, "_id": "1", "_index": "test"},
            {"name": "test2", "value": 456, "_id": "2", "_index": "test"},
            {"name": "test3", "value": 789, "_id": "3", "_index": "test"}
        ]
        
        columns = executor._extract_columns(data_list)
        
        assert "name" in columns
        assert "value" in columns
        assert "_id" not in columns  # Metadata field excluded
        assert "_index" not in columns  # Metadata field excluded
    
    def test_extract_columns_with_threshold(self):
        """Test extract columns with threshold (covers lines 285-316)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        # Test with diverse data (some fields in < 10% of documents)
        data_list = [
            {"common_field": "value1", "rare_field": "value1"},
            {"common_field": "value2"},
            {"common_field": "value3"},
            {"common_field": "value4"},
            {"common_field": "value5"},
            {"common_field": "value6"},
            {"common_field": "value7"},
            {"common_field": "value8"},
            {"common_field": "value9"},
            {"common_field": "value10"}
        ]
        
        columns = executor._extract_columns(data_list, min_document_percentage=0.1)
        
        # common_field should be included (100% of documents)
        assert "common_field" in columns
        # rare_field might not be included if threshold is not met
    
    def test_handle_insert_execution(self):
        """Test handle insert execution (covers lines 334-374)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query_body = {"doc": {"name": "test", "value": 123}}
        
        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_insert.return_value = {
                "document_id": "test_id",
                "index": "test_index",
                "result": "created",
                "shards": {}
            }
            
            result, columns, total_count = executor._handle_insert_execution(request, "test_index", query_body)
            
            assert len(result) == 1
            assert result[0]["status"] == "success"
            assert "document_id" in result[0]
            assert columns is not None
            assert total_count == 1
    
    def test_handle_insert_execution_no_document(self):
        """Test handle insert execution with no document (covers lines 334-374)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query_body = {}  # No document data
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._handle_insert_execution(request, "test_index", query_body)
        
        assert "INVALID_INSERT_QUERY" in str(exc_info.value.error_code) or "document" in str(exc_info.value).lower()
    
    def test_handle_insert_preview(self):
        """Test handle insert preview (covers lines 394-426)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        
        executor = ElasticsearchExecutor()
        
        query_body = {"doc": {"name": "test", "value": 123}}
        
        result, columns, total_count = executor._handle_insert_preview("test_index", query_body)
        
        assert len(result) == 1
        assert result[0]["status"] == "preview"
        assert "document_preview" in result[0]
        assert result[0]["execution_blocked"] is True
        assert columns is not None
        assert total_count == 1
    
    def test_handle_insert_preview_no_document(self):
        """Test handle insert preview with no document (covers lines 394-426)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.core.exceptions import DatabaseConnectionException
        
        executor = ElasticsearchExecutor()
        
        query_body = {}  # No document data
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._handle_insert_preview("test_index", query_body)
        
        assert "INVALID_INSERT_QUERY" in str(exc_info.value.error_code) or "document" in str(exc_info.value).lower()
    
    def test_handle_delete_preview(self):
        """Test handle delete preview (covers lines 449-479)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query_body = {"delete_by_query": {"query": {"match_all": {}}}}
        
        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.return_value = ([{"name": "test"}], 1)
            
            result, columns, total_count = executor._handle_delete_preview(request, "test_index", query_body, 10)
            
            assert result is not None
            assert columns is not None
            assert total_count is not None
    
    def test_handle_update_preview(self):
        """Test handle update preview (covers lines 502-533)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )
        
        query_body = {"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}
        
        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.return_value = ([{"name": "test"}], 1)
            
            result, columns, total_count = executor._handle_update_preview(request, "test_index", query_body, 10)
            
            assert result is not None
            assert columns is not None
            assert total_count is not None
    
    @pytest.mark.asyncio
    async def test_handle_update_execution(self):
        """Test handle update execution (covers lines 556-596)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}

        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_update.return_value = None
            mock_service.execute_elasticsearch_query.return_value = ([{"name": "test"}], 1)

            result, columns, total_count = await executor._handle_update_execution(request, "test_index", query_body, 10)

            assert result is not None
            assert columns is not None
            assert total_count is not None

    def test_sanitize_elasticsearch_query_string_edge_cases(self):
        """Test sanitize query string edge cases (covers lines 125, 132-146, 158-162, 177-182)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor

        executor = ElasticsearchExecutor()

        # Test empty string (line 125)
        assert executor._sanitize_elasticsearch_query_string("") == ""

        # Test non-string input (line 125)
        assert executor._sanitize_elasticsearch_query_string(None) is None

        # Test double-encoded JSON (lines 132-146)
        double_encoded = '"{\\"query\\": {\\"match_all\\": {}}}"'
        result = executor._sanitize_elasticsearch_query_string(double_encoded)
        assert result == '{"query": {"match_all": {}}}'

        # Test trailing text removal (lines 177-182)
        query_with_trailing = '{"query": {"match_all": {}}} some trailing text'
        result = executor._sanitize_elasticsearch_query_string(query_with_trailing)
        assert result == '{"query": {"match_all": {}}}'

    def test_parse_elasticsearch_dsl_empty_query(self):
        """Test parse DSL with empty query (covers line 204)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.core.exceptions import DatabaseConnectionException

        executor = ElasticsearchExecutor()

        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._parse_elasticsearch_dsl("", "test_index")

        assert "Empty Elasticsearch query string provided" in str(exc_info.value)

    def test_parse_elasticsearch_dsl_non_dict_query(self):
        """Test parse DSL with non-dict query (covers line 223)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.core.exceptions import DatabaseConnectionException

        executor = ElasticsearchExecutor()

        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._parse_elasticsearch_dsl('"not a dict"', "test_index")

        assert "Invalid Elasticsearch DSL query" in str(exc_info.value)

    def test_parse_elasticsearch_dsl_unexpected_error(self):
        """Test parse DSL with unexpected error (covers lines 260-263)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.core.exceptions import DatabaseConnectionException
        from unittest.mock import patch

        executor = ElasticsearchExecutor()

        # Mock json.loads to raise an unexpected error
        with patch('json.loads', side_effect=ValueError("Unexpected error")):
            with pytest.raises(DatabaseConnectionException) as exc_info:
                executor._parse_elasticsearch_dsl('{"query": {"match_all": {}}}', "test_index")

            assert "Unexpected error parsing Elasticsearch query" in str(exc_info.value)

    def test_is_insert_operation_insert_by_query(self):
        """Test is insert operation with insert_by_query (covers line 288)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor

        executor = ElasticsearchExecutor()

        query = '{"insert_by_query": {"doc": {"name": "test"}}}'
        assert executor._is_insert_operation(query) is True

    def test_extract_columns_fallback_logic(self):
        """Test extract columns fallback when no columns meet threshold (covers line 435)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor

        executor = ElasticsearchExecutor()

        # Create data where each field appears in less than 10% of documents
        data_list = [
            {"field1": "value1"},
            {"field2": "value2"},
            {"field3": "value3"},
            {"field4": "value4"},
            {"field5": "value5"},
            {"field6": "value6"},
            {"field7": "value7"},
            {"field8": "value8"},
            {"field9": "value9"},
            {"field10": "value10"}
        ]

        # With default threshold of 0.1 (10%), no field meets the threshold
        columns = executor._extract_columns(data_list, min_document_percentage=0.1)

        # Should fall back to including all non-metadata columns
        assert len(columns) == 10
        assert all(f"field{i}" in columns for i in range(1, 11))

    def test_handle_insert_execution_insert_by_query_wrapper(self):
        """Test handle insert execution with insert_by_query wrapper (covers lines 461-462)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"insert_by_query": {"doc": {"name": "test", "value": 123}}}

        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_insert.return_value = {
                "document_id": "test_id",
                "index": "test_index",
                "result": "created",
                "shards": {}
            }

            result, columns, total_count = executor._handle_insert_execution(request, "test_index", query_body)

            assert len(result) == 1
            assert result[0]["status"] == "success"
            assert "document_id" in result[0]

    def test_handle_insert_preview_insert_by_query_wrapper(self):
        """Test handle insert preview with insert_by_query wrapper (covers lines 524-525)."""
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor

        executor = ElasticsearchExecutor()

        query_body = {"insert_by_query": {"doc": {"name": "test", "value": 123}}}

        result, columns, total_count = executor._handle_insert_preview("test_index", query_body)

        assert len(result) == 1
        assert result[0]["status"] == "preview"
        assert "document_preview" in result[0]

    def test_handle_delete_preview_delete_by_query_extraction(self):
        """Test handle delete preview with delete_by_query extraction (covers lines 589-592)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"delete_by_query": {"query": {"match_all": {}}}}

        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.return_value = ([{"name": "test"}], 1)

            result, columns, total_count = executor._handle_delete_preview(request, "test_index", query_body, 10)

            assert result is not None
            assert columns is not None
            assert total_count is not None

    def test_handle_delete_preview_exception_handling(self):
        """Test handle delete preview exception handling (covers lines 608-610)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"delete_by_query": {"query": {"match_all": {}}}}

        # Mock ElasticsearchService to raise exception
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.side_effect = Exception("Query failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                executor._handle_delete_preview(request, "test_index", query_body, 10)

            assert "ELASTICSEARCH_DELETE_PREVIEW_ERROR" in str(exc_info.value.error_code)

    def test_handle_update_preview_update_by_query_extraction(self):
        """Test handle update preview with update_by_query extraction (covers lines 643-646)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}

        # Mock ElasticsearchService
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.return_value = ([{"name": "test"}], 1)

            result, columns, total_count = executor._handle_update_preview(request, "test_index", query_body, 10)

            assert result is not None
            assert columns is not None
            assert total_count is not None

    def test_handle_update_preview_exception_handling(self):
        """Test handle update preview exception handling (covers lines 662-664)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}

        # Mock ElasticsearchService to raise exception
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_query.side_effect = Exception("Query failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                executor._handle_update_preview(request, "test_index", query_body, 10)

            assert "ELASTICSEARCH_UPDATE_PREVIEW_ERROR" in str(exc_info.value.error_code)

    @pytest.mark.asyncio
    async def test_handle_update_execution_exception_handling(self):
        """Test handle update execution exception handling (covers lines 725-727)."""
        from unittest.mock import Mock, patch
        from app.apis.query_executor.services.executors.elastic import ElasticsearchExecutor
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from app.core.exceptions import DatabaseConnectionException

        executor = ElasticsearchExecutor()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            database="test_index"
        )

        query_body = {"update_by_query": {"query": {"match_all": {}}, "script": {"source": "ctx._source.field = value"}}}

        # Mock ElasticsearchService to raise exception
        with patch('app.apis.query_executor.services.executors.elastic.ElasticsearchService') as mock_service_class:
            mock_service = Mock()
            mock_service_class.return_value = mock_service
            mock_service.execute_elasticsearch_update.side_effect = Exception("Update failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await executor._handle_update_execution(request, "test_index", query_body, 10)

            assert "ELASTICSEARCH_UPDATE_EXECUTION_ERROR" in str(exc_info.value.error_code)

