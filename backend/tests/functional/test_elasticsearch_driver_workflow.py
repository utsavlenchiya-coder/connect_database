"""
Functional tests for Elasticsearch driver workflow.

Tests the complete workflow of Elasticsearch connection, data retrieval,
and operations as used in the application. Defines expected user-facing behavior.
"""

import pytest
from unittest.mock import Mock, patch
from app.apis.connection.drivers.elasticsearch import ElasticsearchService, BonsaiFreeTierLimitation
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException
from elasticsearch import exceptions as es_exceptions
from elastic_transport import ApiResponseMeta


@pytest.mark.functional
class TestElasticsearchDriverWorkflow:
    """Functional tests for Elasticsearch driver workflow."""
    
    def test_test_connection_success_workflow(self):
        """Test workflow: Successful Elasticsearch connection (lines 153-173)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                            mock_client = Mock()
                            mock_client.info.return_value = {"cluster_name": "test-cluster", "version": {"number": "8.0.0"}}
                            mock_pool_manager.return_value.get_pool.return_value = mock_client
                            
                            with patch.object(service, '_test_elasticsearch_connection', return_value={"cluster_name": "test-cluster"}):
                                with patch.object(service, '_measure_connection_time', return_value=100.0):
                                    with patch.object(service, '_create_success_message', return_value="Connected"):
                                        with patch.object(service, '_log_connection_result'):
                                            with patch.object(service, '_create_success_response') as mock_response:
                                                mock_response.return_value = Mock(success=True)
                                                result = service.test_connection(request)
                                                
                                                assert result.success is True
    
    def test_test_connection_authentication_error_workflow(self):
        """Test workflow: Authentication error handling (lines 175-176)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="wrong",
            password="wrong"
        )
        
        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                            mock_client = Mock()
                            mock_pool_manager.return_value.get_pool.return_value = mock_client
                            
                            meta = ApiResponseMeta(status=401, http_version='1.1', headers={}, duration=0.0, node=None)
                            
                            with patch.object(service, '_handle_authentication_error') as mock_handler:
                                mock_handler.return_value = Mock(success=False, error_code="AUTHENTICATION_FAILED")
                                
                                # Simulate auth error during client usage or creation
                                with patch.object(service, '_create_elasticsearch_client', side_effect=es_exceptions.AuthenticationException("Auth failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Auth failed"}})):
                                    result = service.test_connection(request)
                                
                                assert result.success is False
                                mock_handler.assert_called_once()
    
    def test_test_connection_connection_error_workflow(self):
        """Test workflow: Connection error handling (lines 177-178)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="invalid-host",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_create.side_effect = es_exceptions.ConnectionError("Connection refused")
                            
                            with patch.object(service, '_handle_connection_error') as mock_handler:
                                mock_handler.return_value = Mock(success=False, error_code="CONNECTION_ERROR")
                                result = service.test_connection(request)
                                
                                assert result.success is False
                                mock_handler.assert_called_once()
    
    def test_test_connection_timeout_error_workflow(self):
        """Test workflow: Timeout error handling (lines 179-180)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            timeout=1
        )
        
        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_create.side_effect = es_exceptions.ConnectionTimeout("Timeout")
                            
                            with patch.object(service, '_handle_timeout_error') as mock_handler:
                                mock_handler.return_value = Mock(success=False, error_code="CONNECTION_TIMEOUT")
                                result = service.test_connection(request)
                                
                                assert result.success is False
                                mock_handler.assert_called_once()
    
    def test_test_connection_does_not_close_shared_client_workflow(self):
        """Test workflow: Shared client is NOT closed in finally block."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                            mock_client = Mock()
                            mock_client.close = Mock()  # Mock close method
                            mock_pool_manager.return_value.get_pool.return_value = mock_client
                            
                            with patch.object(service, '_test_elasticsearch_connection', side_effect=Exception("Test error")):
                                with patch.object(service, '_handle_unexpected_error', return_value=Mock(success=False)):
                                    service.test_connection(request)
                                    
                                    # Client should NOT be closed because it's shared
                                    mock_client.close.assert_not_called()
    
    def test_get_tables_workflow(self):
        """Test workflow: Get list of indices (lines 886-953)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.cat.indices.return_value = [
                    {"index": "users", "docs.count": "100", "store.size": "1kb", "health": "green", "status": "open"},
                    {"index": ".system", "docs.count": "10", "store.size": "100b", "health": "green", "status": "open"}
                ]
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                indices = service.get_tables(request)
                
                assert len(indices) == 1  # System indices should be filtered
                assert indices[0]["name"] == "users"
                assert indices[0]["type"] == "index"
                mock_client.close.assert_not_called()
    
    def test_get_tables_error_workflow(self):
        """Test workflow: Get tables error handling (lines 940-953)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.cat.indices.side_effect = Exception("Connection error")
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_tables(request)
                
                assert exc_info.value.error_code == "INDEX_FETCH_ERROR"
                mock_client.close.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_get_table_data_workflow(self):
        """Test workflow: Get table data with pagination (lines 1060-1163)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.count.return_value = {"count": 100}
                mock_client.search.return_value = {
                    "hits": {
                        "hits": [
                            {"_id": "1", "_index": "users", "_score": 1.0, "_source": {"name": "John"}},
                            {"_id": "2", "_index": "users", "_score": 1.0, "_source": {"name": "Jane"}}
                        ]
                    }
                }
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                documents, total_count = await service.get_table_data(request, "users", limit=10, offset=0)
                
                assert total_count == 100
                assert len(documents) == 2
                assert documents[0]["name"] == "John"
                mock_client.close.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_get_table_data_compatibility_fallback_workflow(self):
        """Test workflow: Get table data with compatibility fallback (lines 1102-1106, 1117-1121)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.count.side_effect = Exception("Content-Type header not supported")
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_is_compatibility_error', return_value=True):
                    from unittest.mock import AsyncMock
                    with patch.object(service, '_get_table_data_with_requests', new_callable=AsyncMock, return_value=([], 0)) as mock_fallback:
                        documents, total_count = await service.get_table_data(request, "users", limit=10, offset=0)
                        
                        mock_fallback.assert_called_once()
                        mock_client.close.assert_not_called()
    
    def test_get_table_schema_workflow(self):
        """Test workflow: Get table schema/mapping (lines 1165-1237)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.indices.get_mapping.return_value = {
                    "users": {
                        "mappings": {
                            "properties": {
                                "name": {"type": "text"},
                                "age": {"type": "integer"}
                            }
                        }
                    }
                }
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                schema = service.get_table_schema(request, "users")
                
                assert len(schema) == 2
                assert schema[0]["field_name"] == "name"
                assert schema[0]["field_type"] == "text"
                assert schema[1]["field_name"] == "age"
                assert schema[1]["field_type"] == "integer"
                mock_client.close.assert_not_called()
    
    def test_execute_elasticsearch_query_document_workflow(self):
        """Test workflow: Execute document query (lines 1239-1328)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        query_body = {
            "query": {
                "match": {
                    "name": "John"
                }
            }
        }
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.search.return_value = {
                    "hits": {
                        "total": {"value": 10},
                        "hits": [
                            {"_id": "1", "_index": "users", "_score": 1.0, "_source": {"name": "John"}}
                        ]
                    }
                }
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_build_search_body', return_value=query_body):
                    with patch.object(service, '_format_document_for_response', return_value={"name": "John", "_id": "1"}):
                        data_list, total_count = service.execute_elasticsearch_query(request, "users", query_body, page=1, limit=10)
                        
                        assert total_count == 10
                        assert len(data_list) == 1
    
    def test_execute_elasticsearch_query_aggregation_workflow(self):
        """Test workflow: Execute aggregation query (lines 1302-1306)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        query_body = {
            "size": 0,
            "aggs": {
                "by_status": {
                    "terms": {
                        "field": "status"
                    }
                }
            }
        }
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.search.return_value = {
                    "aggregations": {
                        "by_status": {
                            "buckets": [
                                {"key": "active", "doc_count": 10},
                                {"key": "inactive", "doc_count": 5}
                            ]
                        }
                    }
                }
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_build_search_body', return_value=query_body):
                    with patch.object(service, '_extract_aggregation_results', return_value=([{"key": "active", "doc_count": 10}], 2)):
                        data_list, total_count = service.execute_elasticsearch_query(request, "users", query_body, page=1, limit=10)
                        
                        assert total_count == 2
                        assert len(data_list) > 0
    
    def test_execute_elasticsearch_insert_workflow(self):
        """Test workflow: Insert document (lines 2171-2276)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John", "age": 30}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.index.return_value = {
                    "_id": "123",
                    "_index": "users",
                    "result": "created",
                    "_shards": {"total": 1, "successful": 1, "failed": 0}
                }
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                result = service.execute_elasticsearch_insert(request, "users", document)
                
                assert result["document_id"] == "123"
                assert result["index"] == "users"
                assert result["result"] == "created"
                mock_client.close.assert_not_called()
    
    def test_execute_elasticsearch_insert_compatibility_fallback_workflow(self):
        """Test workflow: Insert with compatibility fallback (lines 2238-2253)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John", "age": 30}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                meta = ApiResponseMeta(status=400, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.index.side_effect = es_exceptions.ApiError("Content-Type header not supported", meta=meta, body={"error": {"type": "ApiError", "reason": "Content-Type header not supported"}})
                mock_client.close = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_insert_with_requests', return_value={"document_id": "123", "index": "users", "result": "created", "shards": {}}) as mock_fallback:
                    result = service.execute_elasticsearch_insert(request, "users", document)
                    
                    assert result["document_id"] == "123"
                    mock_fallback.assert_called_once()
                    mock_client.close.assert_not_called()
    
    def test_execute_elasticsearch_update_workflow(self):
        """Test workflow: Update documents (lines 1698-1755)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        script = {"source": "ctx._source.status = 'active'", "lang": "painless"}
        query = {"term": {"status": "inactive"}}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_perform_update_by_query', return_value={"updated": 5, "total": 5}) as mock_update:
                    result = service.execute_elasticsearch_update(request, "users", script, query)
                    
                    assert result["updated"] == 5
                    assert result["total"] == 5
                    mock_update.assert_called_once()
    
    def test_execute_elasticsearch_update_bonsai_fallback_workflow(self):
        """Test workflow: Update with Bonsai free tier fallback (lines 1731-1747)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        script = {"source": "ctx._source.status = 'active'", "lang": "painless"}
        query = {"term": {"status": "inactive"}}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                        result = service.execute_elasticsearch_update(request, "users", script, query)
                        
                        assert result["updated"] == 3
                        assert result["total"] == 5
                        mock_individual.assert_called_once()
    
    def test_get_elasticsearch_data_workflow(self):
        """Test workflow: Get Elasticsearch data with pagination (lines 1386-1493)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
                mock_client = Mock()
                mock_client.search.return_value = {
                    "hits": {
                        "total": {"value": 100},
                        "hits": [
                            {"_id": "1", "_index": "users", "_score": 1.0, "_source": {"name": "John"}}
                        ]
                    }
                }
                mock_pool_manager.return_value.get_pool.return_value = mock_client
                
                data_list, total_count = service.get_elasticsearch_data(request, "users", page=1, limit=10)
                
                assert total_count == 100
                assert len(data_list) == 1
                assert data_list[0]["name"] == "John"
                assert data_list[0]["_id"] == "1"

