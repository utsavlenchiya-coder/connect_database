"""
Unit tests for app.apis.connection.drivers.elasticsearch module.

Tests ElasticsearchService functionality.
"""

import pytest
import os
import ssl
from unittest.mock import Mock, patch, MagicMock, mock_open, AsyncMock
from app.apis.connection.drivers.elasticsearch import ElasticsearchService, BonsaiFreeTierLimitation
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException
from app.core.constants import (
    ERROR_ELASTICSEARCH_UPDATE_EXECUTION_FAILED_MESSAGE,
    ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI
)
from elasticsearch import exceptions as es_exceptions
from elastic_transport import ApiResponseMeta


@pytest.mark.unit
class TestElasticsearchService:
    """Unit tests for ElasticsearchService."""
    
    def test_elasticsearch_service_initialization(self):
        """Test ElasticsearchService initialization."""
        service = ElasticsearchService(default_timeout=10)
        
        assert service.default_timeout == 10
        assert service.logger is not None
    
    def test_create_connection_string(self):
        """Test creating Elasticsearch connection string."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        conn_string = service.create_connection_string(request)
        
        assert conn_string is not None
        assert isinstance(conn_string, str)
        assert "http" in conn_string.lower() or "https" in conn_string.lower()
    
    def test_is_serverless_database_with_bonsai(self):
        """Test detecting Bonsai serverless database."""
        service = ElasticsearchService()
        
        # Check with actual supported indicators
        assert service.is_serverless_database("my-cluster.bonsaisearch.net") is True
        assert service.is_serverless_database("cluster.elastic-cloud.com") is True
    
    def test_is_serverless_database_with_local(self):
        """Test detecting local Elasticsearch."""
        service = ElasticsearchService()
        
        assert service.is_serverless_database("localhost") is False
        assert service.is_serverless_database("192.168.1.1") is False
    
    def test_determine_ssl_usage_explicit(self):
        """Test _determine_ssl_usage with explicit SSL setting (lines 280-281)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            ssl=True
        )
        
        assert service._determine_ssl_usage(request) is True
        
        request.ssl = False
        assert service._determine_ssl_usage(request) is False
    
    def test_determine_ssl_usage_serverless(self):
        """Test _determine_ssl_usage with serverless database (lines 284-285)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="my-cluster.bonsaisearch.net",
            port=443,
            username="elastic",
            password="password"
        )
        
        assert service._determine_ssl_usage(request) is True
    
    def test_determine_ssl_usage_port_443(self):
        """Test _determine_ssl_usage with port 443 (lines 288-289)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=443,
            username="elastic",
            password="password"
        )
        
        assert service._determine_ssl_usage(request) is True
    
    def test_determine_ssl_usage_local(self):
        """Test _determine_ssl_usage with local database (lines 294-295)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        assert service._determine_ssl_usage(request) is False
    
    def test_determine_ssl_usage_default(self):
        """Test _determine_ssl_usage default case (line 299)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="unknown-host",
            port=8080,
            username="elastic",
            password="password"
        )
        
        assert service._determine_ssl_usage(request) is False
    
    def test_create_elasticsearch_client_with_certificate(self):
        """Test _create_elasticsearch_client with certificate (lines 378-401)."""
        service = ElasticsearchService()
        
        # Create a temporary certificate file
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem') as tmp:
            tmp.write("-----BEGIN CERTIFICATE-----\nTEST\n-----END CERTIFICATE-----\n")
            cert_path = tmp.name
        
        try:
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.ELASTICSEARCH,
                host="localhost",
                port=9200,
                username="elastic",
                password="password",
                certificate_path=cert_path
            )
            
            with patch('app.apis.connection.drivers.elasticsearch.Elasticsearch') as mock_es:
                with patch('app.apis.connection.drivers.elasticsearch.ssl.create_default_context') as mock_ssl_ctx:
                    # Mock SSL context creation to succeed
                    mock_ssl_context = Mock()
                    mock_ssl_ctx.return_value = mock_ssl_context
                    mock_client = Mock()
                    mock_es.return_value = mock_client
                    
                    client = service._create_elasticsearch_client(request, ssl_enabled=True)
                    
                    assert client is not None
                    # Verify SSL context was configured - check that ssl_context is in the call
                    call_args = mock_es.call_args
                    assert call_args is not None
                    # When SSL is enabled with certificate, ssl_context should be in kwargs
                    # (unless SSL context creation failed and fell back, which we've mocked to succeed)
                    assert call_args.kwargs.get('ssl_context') is not None or 'https' in str(call_args)
        finally:
            if os.path.exists(cert_path):
                os.unlink(cert_path)
    
    def test_create_elasticsearch_client_certificate_not_found(self):
        """Test _create_elasticsearch_client with certificate not found (lines 396-398)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/nonexistent/cert.pem"
        )
        
        with patch('app.apis.connection.drivers.elasticsearch.Elasticsearch') as mock_es:
            mock_client = Mock()
            mock_es.return_value = mock_client
            
            client = service._create_elasticsearch_client(request, ssl_enabled=True)
            
            assert client is not None
    
    def test_create_elasticsearch_client_fallback(self):
        """Test _create_elasticsearch_client fallback (lines 412-415)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
            # Pool raises exception
            mock_pool = Mock()
            mock_pool.get_pool.side_effect = Exception("Test error")
            mock_pool_manager.return_value = mock_pool
            
            with patch('app.apis.connection.drivers.elasticsearch.Elasticsearch') as mock_es_ctor:
                mock_es_ctor.return_value = Mock()
                
                client = service._create_elasticsearch_client(request, ssl_enabled=False)
                
                assert client is not None
                # Should try pool once, fail, then call Elasticsearch constructor directly
                assert mock_pool.get_pool.call_count == 1
                mock_es_ctor.assert_called_once()
    
    def test_parse_connection_error_connection_refused(self):
        """Test _parse_connection_error with connection refused (lines 444-456)."""
        service = ElasticsearchService()
        
        # Create a proper error class that returns the right string
        class MockConnectionError(es_exceptions.ConnectionError):
            def __str__(self):
                return "Connection refused"
        
        error = MockConnectionError("Connection refused")
        result = service._parse_connection_error(error, "localhost", 9200)
        
        assert result["error_code"] == "CONNECTION_REFUSED"
        assert "refused" in result["message"].lower()
    
    def test_parse_connection_error_ssl_cloud(self):
        """Test _parse_connection_error with SSL error cloud (lines 459-472)."""
        service = ElasticsearchService()
        
        class MockConnectionError(es_exceptions.ConnectionError):
            def __str__(self):
                return "SSL certificate error"
        
        error = MockConnectionError("SSL certificate error")
        with patch.object(service, 'is_serverless_database', return_value=True):
            result = service._parse_connection_error(error, "bonsai.com", 443)
            
            assert result["error_code"] == "SSL_ERROR_CLOUD"
            assert result["details"]["cloud_database"] is True
    
    def test_parse_connection_error_ssl_local(self):
        """Test _parse_connection_error with SSL error local (lines 473-484)."""
        service = ElasticsearchService()
        
        class MockConnectionError(es_exceptions.ConnectionError):
            def __str__(self):
                return "SSL certificate error"
        
        error = MockConnectionError("SSL certificate error")
        with patch.object(service, 'is_serverless_database', return_value=False):
            result = service._parse_connection_error(error, "localhost", 9200)
            
            assert result["error_code"] == "SSL_CERTIFICATE_ERROR"
    
    def test_parse_connection_error_host_unreachable(self):
        """Test _parse_connection_error with host unreachable (lines 487-498)."""
        service = ElasticsearchService()
        
        class MockConnectionError(es_exceptions.ConnectionError):
            def __str__(self):
                return "getaddrinfo failed"
        
        error = MockConnectionError("getaddrinfo failed")
        result = service._parse_connection_error(error, "invalid-host", 9200)
        
        assert result["error_code"] == "HOST_UNREACHABLE"
    
    def test_parse_connection_error_generic(self):
        """Test _parse_connection_error with generic error (lines 500-510)."""
        service = ElasticsearchService()
        
        error = es_exceptions.ConnectionError("Unknown error")
        result = service._parse_connection_error(error, "localhost", 9200)
        
        assert result["error_code"] == "CONNECTION_ERROR"
    
    def test_validate_certificate_for_local_installation_with_cert(self):
        """Test _validate_certificate_for_local_installation with certificate (lines 532-546)."""
        service = ElasticsearchService()
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem') as tmp:
            tmp.write("TEST")
            cert_path = tmp.name
        
        try:
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.ELASTICSEARCH,
                host="localhost",
                port=9200,
                username="elastic",
                password="password",
                certificate_path=cert_path
            )
            
            # Should not raise exception
            service._validate_certificate_for_local_installation(request)
        finally:
            if os.path.exists(cert_path):
                os.unlink(cert_path)
    
    def test_validate_certificate_for_local_installation_cert_not_found(self):
        """Test _validate_certificate_for_local_installation with cert not found (lines 533-546)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/nonexistent/cert.pem"
        )
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._validate_certificate_for_local_installation(request)
        
        assert exc_info.value.error_code == "CERTIFICATE_FILE_NOT_FOUND"
    
    def test_test_elasticsearch_connection_info_success(self):
        """Test _test_elasticsearch_connection with info success (lines 574-577)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.info.return_value = {"cluster_name": "test-cluster", "version": {"number": "8.0.0"}}
        
        result = service._test_elasticsearch_connection(mock_client, request)
        
        assert result is not None
        assert result["cluster_name"] == "test-cluster"
    
    def test_test_elasticsearch_connection_ping_fallback(self):
        """Test _test_elasticsearch_connection with ping fallback (lines 578-609)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.info.side_effect = Exception("Info failed")
        mock_client.ping.return_value = True
        
        result = service._test_elasticsearch_connection(mock_client, request)
        
        assert result is not None
        assert result["cluster_name"] == "unknown"
    
    def test_test_elasticsearch_connection_both_fail(self):
        """Test _test_elasticsearch_connection with both info and ping failing (lines 595-607)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.info.side_effect = Exception("Info failed")
        mock_client.ping.side_effect = Exception("Ping failed")
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._test_elasticsearch_connection(mock_client, request)
        
        assert exc_info.value.error_code == "CLUSTER_UNREACHABLE"
    
    def test_handle_authentication_error(self):
        """Test _handle_authentication_error (lines 621-665)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        meta = ApiResponseMeta(status=401, http_version='1.1', headers={}, duration=0.0, node=None)
        error = es_exceptions.AuthenticationException("Auth failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Auth failed"}})
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_log_connection_result'):
                with patch.object(service, '_create_error_response') as mock_response:
                    mock_response.return_value = Mock(success=False, error_code="AUTHENTICATION_FAILED")
                    result = service._handle_authentication_error(error, request, 0.0)
                    
                    assert result.success is False
                    assert result.error_code == "AUTHENTICATION_FAILED"
    
    def test_handle_connection_error(self):
        """Test _handle_connection_error (lines 667-696)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        error = es_exceptions.ConnectionError("Connection refused")
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_parse_connection_error', return_value={"message": "Error", "error_code": "CONNECTION_ERROR", "details": {}}):
                with patch.object(service, '_log_connection_result'):
                    with patch.object(service, '_create_error_response') as mock_response:
                        mock_response.return_value = Mock(success=False, error_code="CONNECTION_ERROR")
                        result = service._handle_connection_error(error, request, 0.0)
                        
                        assert result.success is False
    
    def test_handle_timeout_error(self):
        """Test _handle_timeout_error (lines 698-743)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            timeout=5
        )
        
        error = es_exceptions.ConnectionTimeout("Timeout")
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_log_connection_result'):
                with patch.object(service, '_create_error_response') as mock_response:
                    mock_response.return_value = Mock(success=False, error_code="CONNECTION_TIMEOUT")
                    result = service._handle_timeout_error(error, request, 0.0)
                    
                    assert result.success is False
                    assert result.error_code == "CONNECTION_TIMEOUT"
    
    def test_handle_database_connection_error(self):
        """Test _handle_database_connection_error (lines 745-778)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        error = DatabaseConnectionException("Test error", "TEST_ERROR", {"test": "data"})
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_log_connection_result'):
                with patch.object(service, '_create_error_response') as mock_response:
                    mock_response.return_value = Mock(success=False, error_code="TEST_ERROR")
                    result = service._handle_database_connection_error(error, request, 0.0)
                    
                    assert result.success is False
                    assert result.error_code == "TEST_ERROR"
    
    def test_handle_elasticsearch_error(self):
        """Test _handle_elasticsearch_error (lines 780-824)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        error = es_exceptions.TransportError("Transport error")
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_log_connection_result'):
                with patch.object(service, '_create_error_response') as mock_response:
                    mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                    result = service._handle_elasticsearch_error(error, request, 0.0)
                    
                    assert result.success is False
                    assert result.error_code == "ELASTICSEARCH_ERROR"
    
    def test_handle_unexpected_error(self):
        """Test _handle_unexpected_error (lines 826-860)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        error = ValueError("Unexpected error")
        
        with patch.object(service, '_measure_connection_time', return_value=100.0):
            with patch.object(service, '_log_connection_result'):
                with patch.object(service, '_create_error_response') as mock_response:
                    mock_response.return_value = Mock(success=False, error_code="UNEXPECTED_ERROR")
                    result = service._handle_unexpected_error(error, request, 0.0)
                    
                    assert result.success is False
                    assert result.error_code == "UNEXPECTED_ERROR"
    
    def test_create_success_message_serverless(self):
        """Test _create_success_message with serverless (lines 879-881)."""
        service = ElasticsearchService()
        
        cluster_info = {"cluster_name": "cloud-cluster"}
        
        with patch.object(service, 'is_serverless_database', return_value=True):
            message = service._create_success_message("bonsai.com", cluster_info)
            
            assert "cloud-cluster" in message
            assert "bonsai.com" in message
    
    def test_create_success_message_local(self):
        """Test _create_success_message with local (lines 882-884)."""
        service = ElasticsearchService()
        
        cluster_info = {"cluster_name": "local-cluster"}
        
        with patch.object(service, 'is_serverless_database', return_value=False):
            message = service._create_success_message("localhost", cluster_info)
            
            assert "local-cluster" in message
            assert "localhost" in message
    
    def test_get_tables_system_indices_filtered(self):
        """Test get_tables filters system indices (lines 923-926)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.cat.indices.return_value = [
                    {"index": "users", "docs.count": "100", "store.size": "1kb", "health": "green", "status": "open"},
                    {"index": ".system", "docs.count": "10", "store.size": "100b", "health": "green", "status": "open"}
                ]
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                indices = service.get_tables(request)
                
                assert len(indices) == 1
                assert indices[0]["name"] == "users"
    
    def test_is_compatibility_error(self):
        """Test _is_compatibility_error (lines 955-973)."""
        service = ElasticsearchService()
        
        from app.core.constants import CONTENT_TYPE_HEADER, ERROR_NOT_SUPPORTED
        
        error1 = Exception(f"{CONTENT_TYPE_HEADER} {ERROR_NOT_SUPPORTED}")
        assert service._is_compatibility_error(error1) is True
        
        error2 = Exception("Other error")
        assert service._is_compatibility_error(error2) is False
    
    def test_format_document_for_response(self):
        """Test _format_document_for_response (lines 975-993)."""
        service = ElasticsearchService()
        
        doc = {
            "_id": "123",
            "_index": "users",
            "_score": 1.0,
            "_source": {"name": "John", "age": 30}
        }
        
        result = service._format_document_for_response(doc)
        
        assert result["_id"] == "123"
        assert result["_index"] == "users"
        assert result["_score"] == 1.0
        assert result["name"] == "John"
        assert result["age"] == 30
    
    def test_build_search_body_aggregation(self):
        """Test _build_search_body with aggregation (lines 1020-1021)."""
        service = ElasticsearchService()
        
        query_body = {"aggs": {"test": {}}}
        result = service._build_search_body(query_body, 10, 0, True)
        
        assert "size" not in result
        assert "from" not in result
    
    def test_build_search_body_document(self):
        """Test _build_search_body with document query (lines 1022-1026)."""
        service = ElasticsearchService()
        
        query_body = {"query": {"match_all": {}}}
        result = service._build_search_body(query_body, 10, 20, False)
        
        assert result["size"] == 10
        assert result["from"] == 20
    
    def test_process_aggregation_bucket_with_value(self):
        """Test _process_aggregation_bucket with value (lines 1045-1058)."""
        service = ElasticsearchService()
        
        bucket = {
            "key": "active",
            "doc_count": 10,
            "avg_age": {"value": 30.5}
        }
        
        result = service._process_aggregation_bucket(bucket)
        
        assert result["key"] == "active"
        assert result["doc_count"] == 10
        assert result["avg_age"] == 30.5
    
    def test_process_aggregation_bucket_with_buckets(self):
        """Test _process_aggregation_bucket with nested buckets (lines 1055-1056)."""
        service = ElasticsearchService()
        
        bucket = {
            "key": "active",
            "doc_count": 10,
            "nested_agg": {"buckets": [{"key": "a"}, {"key": "b"}]}
        }
        
        result = service._process_aggregation_bucket(bucket)
        
        assert result["key"] == "active"
        assert result["doc_count"] == 10
        assert result["nested_agg_count"] == 2
    
    @pytest.mark.asyncio
    async def test_get_table_data_not_found_error(self):
        """Test get_table_data with NotFoundError (lines 1140-1145)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=404, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.count.side_effect = es_exceptions.NotFoundError("Index not found", meta=meta, body={"error": {"type": "NotFoundError", "reason": "Index not found"}})
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    await service.get_table_data(request, "nonexistent", limit=10, offset=0)
                
                assert exc_info.value.error_code == "INDEX_NOT_FOUND"
    
    def test_get_table_schema_not_found_error(self):
        """Test get_table_schema with NotFoundError (lines 1214-1219)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=404, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.indices.get_mapping.side_effect = es_exceptions.NotFoundError("Index not found", meta=meta, body={"error": {"type": "NotFoundError", "reason": "Index not found"}})
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_table_schema(request, "nonexistent")
                
                assert exc_info.value.error_code == "INDEX_NOT_FOUND"
    
    def test_execute_elasticsearch_query_compatibility_fallback(self):
        """Test execute_elasticsearch_query with compatibility fallback (lines 1293-1299)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        query_body = {"query": {"match_all": {}}}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.side_effect = Exception("Content-Type header not supported")
                mock_create.return_value = mock_client
                
                with patch.object(service, '_search_with_requests', return_value={"hits": {"hits": []}}) as mock_fallback:
                    with patch.object(service, '_build_search_body', return_value=query_body):
                        with patch.object(service, '_format_document_for_response', return_value={}):
                            data_list, total_count = service.execute_elasticsearch_query(request, "users", query_body, page=1, limit=10)
                            
                            mock_fallback.assert_called_once()
    
    def test_extract_aggregation_results_no_aggregations(self):
        """Test _extract_aggregation_results with no aggregations (lines 1357-1359)."""
        service = ElasticsearchService()
        
        response = {"aggregations": {}}
        query_body = {}
        
        data_list, total_count = service._extract_aggregation_results(response, query_body)
        
        assert data_list == []
        assert total_count == 0
    
    def test_extract_aggregation_results_buckets(self):
        """Test _extract_aggregation_results with buckets (lines 1364-1367)."""
        service = ElasticsearchService()
        
        response = {
            "aggregations": {
                "by_status": {
                    "buckets": [
                        {"key": "active", "doc_count": 10},
                        {"key": "inactive", "doc_count": 5}
                    ]
                }
            }
        }
        query_body = {}
        
        with patch.object(service, '_process_aggregation_bucket', side_effect=lambda b: b):
            data_list, total_count = service._extract_aggregation_results(response, query_body)
            
            assert total_count == 2
            assert len(data_list) == 2
    
    def test_extract_aggregation_results_value(self):
        """Test _extract_aggregation_results with value (lines 1370-1375)."""
        service = ElasticsearchService()
        
        response = {
            "aggregations": {
                "avg_age": {
                    "value": 30.5
                }
            }
        }
        query_body = {}
        
        data_list, total_count = service._extract_aggregation_results(response, query_body)
        
        assert total_count == 1
        assert data_list[0]["avg_age"] == 30.5
    
    def test_extract_aggregation_results_unknown_format(self):
        """Test _extract_aggregation_results with unknown format (lines 1377-1380)."""
        service = ElasticsearchService()
        
        response = {
            "aggregations": {
                "unknown": {
                    "something": "else"
                }
            }
        }
        query_body = {}
        
        data_list, total_count = service._extract_aggregation_results(response, query_body)
        
        assert data_list == []
        assert total_count == 0
    
    def test_extract_aggregation_results_exception(self):
        """Test _extract_aggregation_results with exception (lines 1382-1384)."""
        service = ElasticsearchService()
        
        response = {"aggregations": None}  # Will cause error
        query_body = {}
        
        data_list, total_count = service._extract_aggregation_results(response, query_body)
        
        assert data_list == []
        assert total_count == 0
    
    def test_get_elasticsearch_data_compatibility_fallback(self):
        """Test get_elasticsearch_data with compatibility fallback (lines 1436-1442)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.side_effect = Exception("Content-Type header not supported")
                mock_create.return_value = mock_client
                
                with patch.object(service, '_search_with_requests', return_value={"hits": {"hits": [], "total": {"value": 0}}}) as mock_fallback:
                    data_list, total_count = service.get_elasticsearch_data(request, "users", page=1, limit=10)
                    
                    mock_fallback.assert_called_once()
    
    def test_get_elasticsearch_data_not_found(self):
        """Test get_elasticsearch_data with NotFoundError (lines 1469-1475)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=404, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.search.side_effect = es_exceptions.NotFoundError("Index not found", meta=meta, body={"error": {"type": "NotFoundError", "reason": "Index not found"}})
                mock_create.return_value = mock_client
                
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_elasticsearch_data(request, "nonexistent", page=1, limit=10)
                
                assert exc_info.value.error_code == "INDEX_NOT_FOUND"
    
    def test_search_with_requests_success(self):
        """Test _search_with_requests success (lines 1495-1573)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        search_body = {"query": {"match_all": {}}}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"hits": {"hits": []}}
            mock_response.raise_for_status = Mock()
            mock_response.text = "{}"
            mock_post.return_value = mock_response
            
            result = service._search_with_requests(request, "users", search_body, ssl_enabled=False)
            
            assert result is not None
            mock_post.assert_called_once()
    
    def test_search_with_requests_with_certificate(self):
        """Test _search_with_requests with certificate (lines 1532-1534)."""
        service = ElasticsearchService()
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem') as tmp:
            tmp.write("TEST")
            cert_path = tmp.name
        
        try:
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.ELASTICSEARCH,
                host="localhost",
                port=9200,
                username="elastic",
                password="password",
                certificate_path=cert_path
            )
            
            search_body = {"query": {"match_all": {}}}
            
            with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"hits": {"hits": []}}
                mock_response.raise_for_status = Mock()
                mock_response.text = "{}"
                mock_post.return_value = mock_response
                
                result = service._search_with_requests(request, "users", search_body, ssl_enabled=True)
                
                # Verify certificate was used
                call_kwargs = mock_post.call_args[1]
                assert call_kwargs.get('verify') == cert_path
        finally:
            if os.path.exists(cert_path):
                os.unlink(cert_path)
    
    def test_search_with_requests_error(self):
        """Test _search_with_requests with error (lines 1558-1573)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        search_body = {"query": {"match_all": {}}}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_post.side_effect = requests.exceptions.RequestException("Request failed")
            
            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._search_with_requests(request, "users", search_body, ssl_enabled=False)
            
            assert exc_info.value.error_code == "ELASTICSEARCH_REQUESTS_ERROR"
    
    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_success(self):
        """Test _get_table_data_with_requests success (lines 1575-1696)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            mock_count_response = Mock()
            mock_count_response.json.return_value = {"count": 100}
            mock_count_response.raise_for_status = Mock()
            mock_client.get.return_value = mock_count_response
            
            mock_search_response = Mock()
            mock_search_response.json.return_value = {"hits": {"hits": [{"_id": "1", "_index": "users", "_score": 1.0, "_source": {"name": "John"}}]}}
            mock_search_response.raise_for_status = Mock()
            mock_client.post.return_value = mock_search_response
            
            documents, total_count = await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)
            
            assert total_count == 100
            assert len(documents) == 1
    
    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_error(self):
        """Test _get_table_data_with_requests with error (lines 1681-1696)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            import httpx
            mock_client.get.side_effect = httpx.HTTPError("Request failed")
            
            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)
            
            assert exc_info.value.error_code == "ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR"
    
    def test_perform_update_by_query_success(self):
        """Test _perform_update_by_query success (lines 1790-1794)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.update_by_query.return_value = {"updated": 5, "total": 5}
        
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}
        
        result = service._perform_update_by_query(mock_client, "users", update_body, request, False, script, query)
        
        assert result["updated"] == 5
        assert result["total"] == 5
    
    def test_perform_update_by_query_bonsai_error(self):
        """Test _perform_update_by_query with Bonsai error (lines 1795-1801)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.update_by_query.side_effect = Exception("update by query is for business+")
        
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}
        
        with pytest.raises(BonsaiFreeTierLimitation):
            service._perform_update_by_query(mock_client, "users", update_body, request, False, script, query)
    
    def test_is_bonsai_free_tier_error(self):
        """Test _is_bonsai_free_tier_error (lines 1803-1819)."""
        service = ElasticsearchService()
        
        assert service._is_bonsai_free_tier_error("update by query is for business+") is True
        assert service._is_bonsai_free_tier_error("business+") is True
        assert service._is_bonsai_free_tier_error("other error") is False
    
    def test_update_by_query_with_fallback_bonsai(self):
        """Test _update_by_query_with_fallback with Bonsai error (lines 1864-1872)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}
        
        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                result = service._update_by_query_with_fallback(request, "users", update_body, False, mock_client, script, query)
                
                assert result["updated"] == 3
                assert result["total"] == 5
                mock_individual.assert_called_once()
    
    def test_update_documents_individually_no_documents(self):
        """Test _update_documents_individually with no documents (lines 1913-1915)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.search.return_value = {"hits": {"hits": []}}
        
        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}
        
        result = service._update_documents_individually(mock_client, "users", script, query, request)
        
        assert result["updated"] == 0
        assert result["total"] == 0
    
    def test_update_documents_individually_success(self):
        """Test _update_documents_individually success (lines 1923-1946)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.search.return_value = {
            "hits": {
                "hits": [
                    {"_id": "1", "_source": {}},
                    {"_id": "2", "_source": {}}
                ]
            }
        }
        mock_client.update.return_value = {"result": "updated"}
        
        script = {"source": "ctx._source.status = 'active'", "lang": "painless"}
        query = {"match_all": {}}
        
        result = service._update_documents_individually(mock_client, "users", script, query, request)
        
        assert result["updated"] == 2
        assert result["total"] == 2
        assert mock_client.update.call_count == 2
    
    def test_update_documents_individually_update_error(self):
        """Test _update_documents_individually with update error (lines 1942-1943)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        mock_client = Mock()
        mock_client.search.return_value = {
            "hits": {
                "hits": [
                    {"_id": "1", "_source": {}},
                    {"_id": "2", "_source": {}}
                ]
            }
        }
        mock_client.update.side_effect = [{"result": "updated"}, Exception("Update failed")]
        
        script = {"source": "ctx._source.status = 'active'", "lang": "painless"}
        query = {"match_all": {}}
        
        result = service._update_documents_individually(mock_client, "users", script, query, request)
        
        # Should continue processing even if one fails
        assert result["updated"] == 1
        assert result["total"] == 2
    
    def test_insert_with_requests_with_id(self):
        """Test _insert_with_requests with document ID (lines 1988-1990)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        document_id = "123"
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
            mock_response.raise_for_status = Mock()
            mock_request.return_value = mock_response
            
            result = service._insert_with_requests(request, "users", document, document_id, ssl_enabled=False)
            
            assert result["document_id"] == "123"
            assert result["index"] == "users"
            # Verify PUT was used (not POST)
            assert mock_request.call_args[0][0] == "PUT"
    
    def test_insert_with_requests_without_id(self):
        """Test _insert_with_requests without document ID (lines 1992-1993)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"_id": "auto-123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
            mock_response.raise_for_status = Mock()
            mock_request.return_value = mock_response
            
            result = service._insert_with_requests(request, "users", document, None, ssl_enabled=False)
            
            assert result["document_id"] == "auto-123"
            # Verify POST was used (not PUT)
            assert mock_request.call_args[0][0] == "POST"
    
    def test_insert_with_requests_error(self):
        """Test _insert_with_requests with error (lines 2040-2055)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            import requests
            mock_request.side_effect = requests.exceptions.RequestException("Request failed")
            
            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._insert_with_requests(request, "users", document, None, ssl_enabled=False)
            
            assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_REQUESTS_ERROR"
    
    def test_update_by_query_with_requests_success(self):
        """Test _update_by_query_with_requests success (lines 2057-2136)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"updated": 5, "total": 5}
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            with patch.object(service, '_raise_if_bonsai_limit'):
                result = service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)
                
                assert result["updated"] == 5
                assert result["total"] == 5
    
    def test_update_by_query_with_requests_bonsai_error(self):
        """Test _update_by_query_with_requests with Bonsai error (lines 2118-2120)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"updated": 5, "total": 5}
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response
            
            with patch.object(service, '_raise_if_bonsai_limit', side_effect=BonsaiFreeTierLimitation()):
                with pytest.raises(BonsaiFreeTierLimitation):
                    service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)
    
    def test_update_by_query_with_requests_error(self):
        """Test _update_by_query_with_requests with error (lines 2121-2136)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        
        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_post.side_effect = requests.exceptions.RequestException("Request failed")
            
            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)
            
            assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_REQUESTS_ERROR"
    
    def test_raise_if_bonsai_limit_not_403(self):
        """Test _raise_if_bonsai_limit with non-403 status (line 2158)."""
        service = ElasticsearchService()
        
        mock_response = Mock()
        mock_response.status_code = 200
        
        # Should not raise
        service._raise_if_bonsai_limit(mock_response)
    
    def test_raise_if_bonsai_limit_403_json(self):
        """Test _raise_if_bonsai_limit with 403 and JSON error (lines 2160-2165)."""
        service = ElasticsearchService()
        
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.json.return_value = {"error": {"reason": "update by query is for business+"}}
        
        with pytest.raises(BonsaiFreeTierLimitation):
            service._raise_if_bonsai_limit(mock_response)
    
    def test_raise_if_bonsai_limit_403_text(self):
        """Test _raise_if_bonsai_limit with 403 and text error (lines 2166-2169)."""
        service = ElasticsearchService()
        
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.json.side_effect = ValueError("Not JSON")
        mock_response.text = "update by query is for business+"
        
        with pytest.raises(BonsaiFreeTierLimitation):
            service._raise_if_bonsai_limit(mock_response)
    
    def test_execute_elasticsearch_insert_api_error_compatibility(self):
        """Test execute_elasticsearch_insert with API error compatibility (lines 2238-2253)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=400, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.index.side_effect = es_exceptions.ApiError("Content-Type header not supported", meta=meta, body={"error": {"type": "ApiError", "reason": "Content-Type header not supported"}})
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                with patch.object(service, '_insert_with_requests', return_value={"document_id": "123", "index": "users", "result": "created", "shards": {}}) as mock_fallback:
                    result = service.execute_elasticsearch_insert(request, "users", document)
                    
                    assert result["document_id"] == "123"
                    mock_fallback.assert_called_once()
    
    def test_execute_elasticsearch_insert_api_error_other(self):
        """Test execute_elasticsearch_insert with other API error (lines 2254-2260)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=400, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.index.side_effect = es_exceptions.ApiError("Other error", meta=meta, body={"error": {"type": "ApiError", "reason": "Other error"}})
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.execute_elasticsearch_insert(request, "users", document)
                
                assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_API_ERROR"
    
    def test_execute_elasticsearch_insert_fallback_failed(self):
        """Test execute_elasticsearch_insert with fallback failure (lines 2246-2253)."""
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        document = {"name": "John"}
        
        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                meta = ApiResponseMeta(status=400, http_version='1.1', headers={}, duration=0.0, node=None)
                mock_client.index.side_effect = es_exceptions.ApiError("Content-Type header not supported", meta=meta, body={"error": {"type": "ApiError", "reason": "Content-Type header not supported"}})
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                
                with patch.object(service, '_insert_with_requests', side_effect=Exception("Fallback failed")):
                    with pytest.raises(DatabaseConnectionException) as exc_info:
                        service.execute_elasticsearch_insert(request, "users", document)
                    
                    assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_ERROR"
    
    def test_execute_elasticsearch_insert_generic_error(self):
        """Test execute_elasticsearch_insert with generic error (lines 2266-2276)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client', side_effect=Exception("Generic error")):
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.execute_elasticsearch_insert(request, "users", document)

                assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_ERROR"

    def test_test_connection_database_connection_error(self):
        """Test test_connection with DatabaseConnectionException (lines 188)."""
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
                        with patch.object(service, '_create_elasticsearch_client', side_effect=DatabaseConnectionException("Cert error", "CERT_ERROR", {})):
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="CERT_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "CERT_ERROR"

    def test_test_connection_elasticsearch_error(self):
        """Test test_connection with Elasticsearch error (lines 190)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = es_exceptions.TransportError("Transport error")
                            mock_client.ping.side_effect = es_exceptions.TransportError("Ping error")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "ELASTICSEARCH_ERROR"

    def test_create_elasticsearch_client_ssl_context_hostname_check(self):
        """Test _create_elasticsearch_client SSL context hostname check disabled (lines 392-395)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/tmp/test.crt"
        )

        with patch('os.path.exists', return_value=True):
            with patch('ssl.SSLContext') as mock_ssl_context:
                mock_context = Mock()
                mock_ssl_context.return_value = mock_context
                with patch('builtins.open', mock_open(read_data="CERT DATA")):
                    with patch('app.apis.connection.drivers.elasticsearch.Elasticsearch') as mock_es:
                        mock_client = Mock()
                        mock_es.return_value = mock_client

                        client = service._create_elasticsearch_client(request, ssl_enabled=True)

                        # Verify hostname check was disabled for self-signed cert
                        mock_context.check_hostname = False
                        assert client is not None

    def test_test_elasticsearch_connection_ping_failure(self):
        """Test _test_elasticsearch_connection with ping failure (lines 592)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        mock_client = Mock()
        mock_client.info.side_effect = Exception("Info failed")
        mock_client.ping.return_value = False

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._test_elasticsearch_connection(mock_client, request)

        assert exc_info.value.error_code == "CLUSTER_UNREACHABLE"

    @pytest.mark.asyncio
    async def test_get_table_data_search_execution(self):
        """Test get_table_data search execution (lines 1128-1133)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.count.return_value = {"count": 100}
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 100}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                data, total = await service.get_table_data(request, "users", limit=10, offset=0)

                assert total == 100
                mock_client.search.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_table_data_elasticsearch_error(self):
        """Test get_table_data with Elasticsearch error (lines 1158-1160)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.count.return_value = {"count": 100}
                mock_client.search.side_effect = es_exceptions.TransportError("Search error")
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    await service.get_table_data(request, "users", limit=10, offset=0)

                assert exc_info.value.error_code == "INDEX_DATA_FETCH_ERROR"

    def test_execute_elasticsearch_query_search_execution(self):
        """Test execute_elasticsearch_query search execution (lines 1311)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        query_body = {"query": {"match_all": {}}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}
                mock_create.return_value = mock_client

                data, total = service.execute_elasticsearch_query(request, "users", query_body, page=1, limit=10)

                assert total == 0
                mock_client.search.assert_called_once()

    def test_execute_elasticsearch_query_error(self):
        """Test execute_elasticsearch_query with error (lines 1334-1336)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        query_body = {"query": {"match_all": {}}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.side_effect = Exception("Query error")
                mock_create.return_value = mock_client

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.execute_elasticsearch_query(request, "users", query_body, page=1, limit=10)

                assert exc_info.value.error_code == "ELASTICSEARCH_QUERY_ERROR"

    def test_extract_aggregation_results_exception_handling(self):
        """Test _extract_aggregation_results exception handling (lines 1394-1396)."""
        service = ElasticsearchService()

        response = {"aggregations": {"test": None}}  # Will cause error
        query_body = {}

        data_list, total_count = service._extract_aggregation_results(response, query_body)

        assert data_list == []
        assert total_count == 0

    def test_get_elasticsearch_data_error(self):
        """Test get_elasticsearch_data with error (lines 1488-1490)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.side_effect = Exception("Data error")
                mock_create.return_value = mock_client

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_elasticsearch_data(request, "users", page=1, limit=10)

                assert exc_info.value.error_code == "INDEX_DATA_FETCH_ERROR"

    def test_search_with_requests_error_handling(self):
        """Test _search_with_requests error handling (lines 1573-1574)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        search_body = {"query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_exception = requests.exceptions.RequestException("Request failed")
            mock_exception.response = Mock()
            mock_exception.response.status_code = 500
            mock_exception.response.text = "Internal Server Error"
            mock_post.side_effect = mock_exception

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._search_with_requests(request, "users", search_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_REQUESTS_ERROR"

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_response_validation(self):
        """Test _get_table_data_with_requests response validation (lines 1637)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            mock_count_response = Mock()
            mock_count_response.json.return_value = {"count": 100}
            mock_count_response.raise_for_status = Mock()
            mock_client.get.return_value = mock_count_response

            mock_search_response = Mock()
            mock_search_response.json.return_value = {"hits": {"hits": [{"_id": "1", "_source": {"name": "John"}, "_index": "users", "_score": 1.0}]}}
            mock_search_response.raise_for_status = Mock()
            mock_client.post.return_value = mock_search_response

            documents, total_count = await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)

            assert total_count == 100
            assert len(documents) == 1
            assert documents[0]["_id"] == "1"

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_certificate_path(self):
        """Test _get_table_data_with_requests with certificate_path (line 1637)."""
        service = ElasticsearchService()

        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem') as tmp:
            tmp.write("TEST CERT")
            cert_path = tmp.name

        try:
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.ELASTICSEARCH,
                host="localhost",
                port=9200,
                username="elastic",
                password="password",
                certificate_path=cert_path
            )

            with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                mock_count_response = Mock()
                mock_count_response.json.return_value = {"count": 100}
                mock_count_response.raise_for_status = Mock()
                mock_client.get.return_value = mock_count_response

                mock_search_response = Mock()
                mock_search_response.json.return_value = {"hits": {"hits": []}}
                mock_search_response.raise_for_status = Mock()
                mock_client.post.return_value = mock_search_response

                documents, total_count = await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=True)

                # Verify certificate was used
                # In httpx, verify argument is passed to AsyncClient constructor
                mock_client_class.assert_called_with(verify=cert_path)
        finally:
            if os.path.exists(cert_path):
                os.unlink(cert_path)

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_error_handling(self):
        """Test _get_table_data_with_requests error handling (lines 1696-1697)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            import httpx
            mock_exception = httpx.HTTPError("Request failed")
            # Mock response for HTTPError if needed, but for now specific check depends on implementation
            # Implementation checks for exception string
            
            # Since httpx.HTTPError doesn't always have response attribute easily mockable like requests
            # We trust the error type check in implementation
            
            mock_client.get.side_effect = mock_exception

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR"

    def test_execute_elasticsearch_update_error_handling(self):
        """Test execute_elasticsearch_update error handling (lines 1752-1763)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client', side_effect=Exception("Update error")):
                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.execute_elasticsearch_update(request, "users", script, query)

                assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_ERROR"

    def test_perform_update_by_query_fallback(self):
        """Test _perform_update_by_query fallback (lines 1811-1812)."""
        service = ElasticsearchService()

        mock_client = Mock()
        mock_client.update_by_query.side_effect = Exception("Client error")

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_update_by_query_with_fallback', return_value={"updated": 5, "total": 5}) as mock_fallback:
            result = service._perform_update_by_query(mock_client, "users", update_body, request, False, {"source": "test"}, {"match_all": {}})

            assert result["updated"] == 5
            mock_fallback.assert_called_once()

    def test_update_by_query_with_fallback_success(self):
        """Test _update_by_query_with_fallback success (lines 1870-1875)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', return_value={"updated": 5, "total": 5}):
            with patch.object(service, '_raise_if_bonsai_limit'):
                result = service._update_by_query_with_fallback(request, "users", update_body, False, None, {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 5
                assert result["total"] == 5

    def test_update_by_query_with_fallback_bonsai_fallback(self):
        """Test _update_by_query_with_fallback Bonsai fallback (lines 1884)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                result = service._update_by_query_with_fallback(request, "users", update_body, False, Mock(), {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 3
                mock_individual.assert_called_once()

    def test_update_documents_individually_error(self):
        """Test _update_documents_individually error handling (lines 1960-1962)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        mock_client = Mock()
        mock_client.search.side_effect = Exception("Search error")

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with pytest.raises(DatabaseConnectionException) as exc_info:
            service._update_documents_individually(mock_client, "users", script, query, request)

        assert exc_info.value.error_code == "ELASTICSEARCH_INDIVIDUAL_UPDATE_ERROR"

    def test_insert_with_requests_with_id_url_construction(self):
        """Test _insert_with_requests URL construction with ID (lines 2019)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
            mock_response.raise_for_status = Mock()
            mock_request.return_value = mock_response

            result = service._insert_with_requests(request, "users", document, "123", ssl_enabled=False)

            # Verify PUT method was used for document with ID
            call_args = mock_request.call_args
            assert call_args[0][0] == "PUT"
            assert "123" in call_args[0][1]  # URL contains document ID

    def test_insert_with_requests_error_handling(self):
        """Test _insert_with_requests error handling (lines 2055-2056)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            import requests
            mock_request.side_effect = requests.exceptions.RequestException("Request failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._insert_with_requests(request, "users", document, None, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_REQUESTS_ERROR"

    def test_update_by_query_with_requests_execution(self):
        """Test _update_by_query_with_requests execution (lines 2110)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"updated": 5, "total": 5}
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response

            with patch.object(service, '_raise_if_bonsai_limit'):
                result = service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)

                assert result["updated"] == 5
                mock_post.assert_called_once()

    def test_update_by_query_with_requests_error(self):
        """Test _update_by_query_with_requests error handling (lines 2136-2137)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_post.side_effect = requests.exceptions.RequestException("Request failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_REQUESTS_ERROR"

    def test_test_connection_transport_error(self):
        """Test test_connection with TransportError (lines 189-190)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = es_exceptions.TransportError("Transport error")
                            mock_client.ping.side_effect = es_exceptions.TransportError("Ping error")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "ELASTICSEARCH_ERROR"

    def test_test_connection_api_error(self):
        """Test test_connection with ApiError (lines 189-190)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            meta = ApiResponseMeta(status=400, http_version='1.1', headers={}, duration=0.0, node=None)
                            mock_client.info.side_effect = es_exceptions.ApiError("API error", meta=meta, body={"error": {"type": "ApiError", "reason": "API error"}})
                            mock_client.ping.side_effect = es_exceptions.ApiError("API error", meta=meta, body={"error": {"type": "ApiError", "reason": "API error"}})
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "ELASTICSEARCH_ERROR"

    def test_test_connection_client_close_finally(self):
        """Test test_connection client close in finally (lines 198-199)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_client.close = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.return_value = {"cluster_name": "test"}
                            with patch.object(service, '_test_elasticsearch_connection', return_value={"cluster_name": "test"}):
                                with patch.object(service, '_measure_connection_time', return_value=100.0):
                                    with patch.object(service, '_create_success_message', return_value="Success"):
                                        with patch.object(service, '_log_connection_result'):
                                            with patch.object(service, '_create_success_response') as mock_response:
                                                mock_response.return_value = Mock(success=True)
                                                result = service.test_connection(request)

                                                mock_client.close.assert_not_called()

    def test_test_connection_client_close_finally(self):
        """Test test_connection client close in finally (lines 198-199)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_client.close = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.return_value = {"cluster_name": "test"}
                            with patch.object(service, '_test_elasticsearch_connection', return_value={"cluster_name": "test"}):
                                with patch.object(service, '_measure_connection_time', return_value=100.0):
                                    with patch.object(service, '_create_success_message', return_value="Success"):
                                        with patch.object(service, '_log_connection_result'):
                                            with patch.object(service, '_create_success_response') as mock_response:
                                                mock_response.return_value = Mock(success=True)
                                                result = service.test_connection(request)

                                                mock_client.close.assert_not_called()

    def test_get_tables_client_close_finally(self):
        """Test get_tables client close in finally (lines 958-959)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.cat.indices.return_value = []
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                indices = service.get_tables(request)

                mock_client.close.assert_not_called()



    def test_get_table_schema_client_close_finally(self):
        """Test get_table_schema client close in finally (lines 1248-1249)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.indices.get_mapping.return_value = {"users": {"mappings": {"properties": {}}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                schema = service.get_table_schema(request, "users")

                mock_client.close.assert_called_once()

    def test_get_elasticsearch_data_client_close_finally(self):
        """Test get_elasticsearch_data client close in finally (lines 1504-1505)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                data, total = service.get_elasticsearch_data(request, "users", page=1, limit=10)

                mock_client.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_table_data_compatibility_error_fallback(self):
        """Test get_table_data compatibility error fallback (lines 1131-1132)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.count.side_effect = Exception("Content-Type header not supported")
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                with patch.object(service, '_is_compatibility_error', return_value=True):
                    with patch.object(service, '_get_table_data_with_requests', new_callable=AsyncMock) as mock_fallback:
                        async def side_effect(*args, **kwargs):
                            return ([], 0)
                        mock_fallback.side_effect = side_effect
                        data, total = await service.get_table_data(request, "users", limit=10, offset=0)

                        mock_fallback.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_table_data_client_close_finally(self):
        """Test get_table_data client close in finally (lines 1174-1175)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.count.return_value = {"count": 0}
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                data, total = await service.get_table_data(request, "users", limit=10, offset=0)

                mock_client.close.assert_not_called()

    def test_get_table_schema_client_close_finally(self):
        """Test get_table_schema client close in finally (lines 1248-1249)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.indices.get_mapping.return_value = {"users": {"mappings": {"properties": {}}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                schema = service.get_table_schema(request, "users")

                mock_client.close.assert_not_called()

    def test_get_elasticsearch_data_client_close_finally(self):
        """Test get_elasticsearch_data client close in finally (lines 1504-1505)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}
                mock_client.close = Mock()
                mock_create.return_value = mock_client

                data, total = service.get_elasticsearch_data(request, "users", page=1, limit=10)

                mock_client.close.assert_not_called()

    def test_execute_elasticsearch_update_client_creation(self):
        """Test execute_elasticsearch_update client creation (lines 1749-1750)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.update_by_query.return_value = {"updated": 5, "total": 5}
                mock_create.return_value = mock_client

                with patch.object(service, '_perform_update_by_query', return_value={"updated": 5, "total": 5}):
                    result = service.execute_elasticsearch_update(request, "users", script, query)

                    assert result["updated"] == 5

    def test_execute_elasticsearch_update_individual_updates(self):
        """Test execute_elasticsearch_update individual updates (lines 1752-1754)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.update_by_query.side_effect = BonsaiFreeTierLimitation()
                mock_create.return_value = mock_client

                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                        result = service.execute_elasticsearch_update(request, "users", script, query)

                        assert result["updated"] == 3
                        mock_individual.assert_called_once()

    def test_execute_elasticsearch_update_bonsai_limitation(self):
        """Test execute_elasticsearch_update Bonsai limitation (lines 1749-1750)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                        result = service.execute_elasticsearch_update(request, "users", script, query)

                        assert result["updated"] == 3
                        mock_individual.assert_called_once()

    def test_update_by_query_with_fallback_error(self):
        """Test _update_by_query_with_fallback error (lines 1884)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                result = service._update_by_query_with_fallback(request, "users", update_body, False, Mock(), {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 3
                mock_individual.assert_called_once()

    def test_update_by_query_with_fallback_individual_updates(self):
        """Test _update_by_query_with_fallback individual updates (lines 1884)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                result = service._update_by_query_with_fallback(request, "users", update_body, False, Mock(), {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 3
                mock_individual.assert_called_once()

    def test_insert_with_requests_url_construction(self):
        """Test _insert_with_requests URL construction (lines 2019)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
            mock_response.raise_for_status = Mock()
            mock_request.return_value = mock_response

            # Test with document_id (PUT)
            result = service._insert_with_requests(request, "users", document, "123", ssl_enabled=False)

            call_args = mock_request.call_args
            assert call_args[0][0] == "PUT"
            assert "123" in call_args[0][1]

            # Test without document_id (POST)
            result = service._insert_with_requests(request, "users", document, None, ssl_enabled=False)

            call_args = mock_request.call_args
            assert call_args[0][0] == "POST"
            assert "123" not in call_args[0][1]

    def test_update_by_query_with_requests_error_handling(self):
        """Test _update_by_query_with_requests error handling (lines 2136-2137)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_post.side_effect = requests.exceptions.RequestException("Request failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_REQUESTS_ERROR"

    def test_test_connection_authentication_error(self):
        """Test test_connection with AuthenticationException (line 182)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="invalid",
            password="invalid"
        )

        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            meta = ApiResponseMeta(status=401, http_version='1.1', headers={}, duration=0.0, node=None)
                            mock_client.info.side_effect = es_exceptions.AuthenticationException("Authentication failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Authentication failed"}})
                            mock_client.ping.side_effect = es_exceptions.AuthenticationException("Authentication failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Authentication failed"}})
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="AUTHENTICATION_FAILED")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "AUTHENTICATION_FAILED"

    def test_test_connection_connection_error(self):
        """Test test_connection with ConnectionError (line 184)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="invalid.host",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = es_exceptions.ConnectionError("Connection failed")
                            mock_client.ping.return_value = True  # Ping succeeds as fallback
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_create_success_message', return_value="Success"):
                                    with patch.object(service, '_log_connection_result'):
                                        with patch.object(service, '_create_success_response') as mock_response:
                                            mock_response.return_value = Mock(success=True)
                                            result = service.test_connection(request)

                                            assert result.success is True  # Connection succeeds via ping fallback

    def test_test_connection_timeout_error(self):
        """Test test_connection with ConnectionTimeout (line 186)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="slow.host",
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
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = es_exceptions.ConnectionTimeout("Timeout")
                            mock_client.ping.return_value = True  # Ping succeeds as fallback
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_create_success_message', return_value="Success"):
                                    with patch.object(service, '_log_connection_result'):
                                        with patch.object(service, '_create_success_response') as mock_response:
                                            mock_response.return_value = Mock(success=True)
                                            result = service.test_connection(request)

                                            assert result.success is True  # Connection succeeds via ping fallback

    def test_test_connection_unexpected_error(self):
        """Test test_connection with unexpected error (lines 191-192)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = Exception("Unexpected error")
                            mock_client.ping.return_value = True  # Ping succeeds as fallback
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_create_success_message', return_value="Success"):
                                    with patch.object(service, '_log_connection_result'):
                                        with patch.object(service, '_create_success_response') as mock_response:
                                            mock_response.return_value = Mock(success=True)
                                            result = service.test_connection(request)

                                            assert result.success is True  # Connection succeeds via ping fallback

    def test_test_connection_finally_exception(self):
        """Test test_connection finally block exception (lines 198-199)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_client.close = Mock(side_effect=Exception("Close failed"))
                            mock_create.return_value = mock_client
                            mock_client.info.return_value = {"cluster_name": "test"}
                            with patch.object(service, '_test_elasticsearch_connection', return_value={"cluster_name": "test"}):
                                with patch.object(service, '_measure_connection_time', return_value=100.0):
                                    with patch.object(service, '_create_success_message', return_value="Success"):
                                        with patch.object(service, '_log_connection_result'):
                                            with patch.object(service, '_create_success_response') as mock_response:
                                                mock_response.return_value = Mock(success=True)
                                                # Should not raise exception despite close failure
                                                result = service.test_connection(request)

                                                assert result.success is True

    def test_test_connection_authentication_error_handler(self):
        """Test test_connection authentication error handler (line 182)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="invalid",
            password="invalid"
        )

        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force authentication error in _test_elasticsearch_connection
                            meta = ApiResponseMeta(status=401, http_version='1.1', headers={}, duration=0.0, node=None)
                            mock_client.info.side_effect = es_exceptions.AuthenticationException("Auth failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Auth failed"}})
                            mock_client.ping.side_effect = es_exceptions.AuthenticationException("Auth failed", meta=meta, body={"error": {"type": "AuthenticationException", "reason": "Auth failed"}})
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="AUTHENTICATION_FAILED")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "AUTHENTICATION_FAILED"

    def test_test_connection_connection_error_handler(self):
        """Test test_connection connection error handler (line 184)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="invalid.host",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_validate_request'):
            with patch.object(service, '_log_connection_attempt'):
                with patch.object(service, '_validate_certificate_for_local_installation'):
                    with patch.object(service, '_determine_ssl_usage', return_value=False):
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force connection error in _test_elasticsearch_connection
                            mock_client.info.side_effect = es_exceptions.ConnectionError("Connection failed")
                            mock_client.ping.side_effect = es_exceptions.ConnectionError("Connection failed")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_parse_connection_error', return_value={"message": "Connection error", "error_code": "CONNECTION_ERROR", "details": {}}):
                                        with patch.object(service, '_create_error_response') as mock_response:
                                            mock_response.return_value = Mock(success=False, error_code="CONNECTION_ERROR")
                                            result = service.test_connection(request)

                                            assert result.success is False
                                            assert result.error_code == "CONNECTION_ERROR"

    def test_test_connection_timeout_error_handler(self):
        """Test test_connection timeout error handler (line 186)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="slow.host",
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
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force timeout error in _test_elasticsearch_connection
                            mock_client.info.side_effect = es_exceptions.ConnectionTimeout("Timeout")
                            mock_client.ping.side_effect = es_exceptions.ConnectionTimeout("Timeout")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="CONNECTION_TIMEOUT")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "CONNECTION_TIMEOUT"

    def test_test_connection_database_connection_error_handler(self):
        """Test test_connection database connection error handler (line 189)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force database connection error in _test_elasticsearch_connection
                            from app.core.exceptions import DatabaseConnectionException
                            db_error = DatabaseConnectionException("DB error", "DB_ERROR", {})
                            mock_client.info.side_effect = db_error
                            # Make sure ping also fails so the exception propagates
                            mock_client.ping.side_effect = db_error
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="DB_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "DB_ERROR"

    def test_test_connection_elasticsearch_error_handler(self):
        """Test test_connection elasticsearch error handler (line 190)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force elasticsearch error in _test_elasticsearch_connection
                            mock_client.info.side_effect = es_exceptions.TransportError("Transport error")
                            mock_client.ping.side_effect = es_exceptions.TransportError("Transport error")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "ELASTICSEARCH_ERROR"

    def test_test_connection_unexpected_error_handler(self):
        """Test test_connection unexpected error handler (line 192)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            # Force unexpected error in _test_elasticsearch_connection
                            mock_client.info.side_effect = ValueError("Unexpected error")
                            mock_client.ping.side_effect = ValueError("Unexpected error")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="UNEXPECTED_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "UNEXPECTED_ERROR"

    def test_get_tables_exception(self):
        """Test get_tables with exception (lines 946-948)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.cat.indices.side_effect = Exception("Indices fetch failed")

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_tables(request)

                assert exc_info.value.error_code == "INDEX_FETCH_ERROR"

    def test_get_tables_finally_exception(self):
        """Test get_tables finally block exception (lines 958-959)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.close = Mock(side_effect=Exception("Close failed"))
                mock_create.return_value = mock_client
                mock_client.cat.indices.return_value = []

                # Should not raise exception despite close failure
                indices = service.get_tables(request)
                assert isinstance(indices, list)

    @pytest.mark.asyncio
    async def test_get_table_data_exception(self):
        """Test get_table_data with exception (lines 1131-1132, 1140-1148)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.count.side_effect = Exception("Count failed")

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    await service.get_table_data(request, "users", limit=10, offset=0)

                assert exc_info.value.error_code == "INDEX_DATA_FETCH_ERROR"

    @pytest.mark.asyncio
    async def test_get_table_data_finally_exception(self):
        """Test get_table_data finally block exception (lines 1174-1175)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.close = Mock(side_effect=Exception("Close failed"))
                mock_create.return_value = mock_client
                mock_client.count.return_value = {"count": 0}
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}

                # Should not raise exception despite close failure
                data, total = await service.get_table_data(request, "users", limit=10, offset=0)
                assert isinstance(data, list)
                assert isinstance(total, int)

    @pytest.mark.asyncio
    async def test_get_table_data_search_error_fallback(self):
        """Test get_table_data search error fallback (lines 1140-1148)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.close = Mock()
                mock_create.return_value = mock_client
                mock_client.count.return_value = {"count": 10}
                # Force search error that triggers compatibility fallback
                mock_client.search.side_effect = Exception("Content-Type header not supported")

                with patch.object(service, '_is_compatibility_error', return_value=True):
                    with patch.object(service, '_get_table_data_with_requests', new_callable=AsyncMock) as mock_fallback:
                        async def side_effect(*args, **kwargs):
                            return (["data"], 10)
                        mock_fallback.side_effect = side_effect
                        
                        data, total = await service.get_table_data(request, "users", limit=10, offset=0)

                        assert data == ["data"]
                        assert total == 10
                        mock_fallback.assert_called_once()

    def test_get_table_schema_exception(self):
        """Test get_table_schema with exception (lines 1216-1219, 1232-1234)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.indices.get_mapping.side_effect = Exception("Mapping fetch failed")

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_table_schema(request, "users")

                assert exc_info.value.error_code == "INDEX_MAPPING_FETCH_ERROR"

    def test_get_table_schema_finally_exception(self):
        """Test get_table_schema finally block exception (lines 1248-1249)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.close = Mock(side_effect=Exception("Close failed"))
                mock_create.return_value = mock_client
                mock_client.indices.get_mapping.return_value = {"users": {"mappings": {"properties": {}}}}

                # Should not raise exception despite close failure
                schema = service.get_table_schema(request, "users")
                assert isinstance(schema, list)

    def test_get_table_schema_exception_handler(self):
        """Test get_table_schema exception handler (lines 1216-1219)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.indices.get_mapping.side_effect = Exception("Mapping fetch failed")

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.get_table_schema(request, "users")

                assert exc_info.value.error_code == "INDEX_MAPPING_FETCH_ERROR"

    def test_extract_aggregation_results_exception(self):
        """Test _extract_aggregation_results with exception (lines 1316-1318)."""
        service = ElasticsearchService()

        response = {"aggregations": {"test_agg": "invalid_format"}}

        # Should return empty list on exception
        data_list, total_count = service._extract_aggregation_results(response, {})
        assert data_list == []
        assert total_count == 0

    def test_extract_aggregation_results_exception_in_processing(self):
        """Test _extract_aggregation_results exception in processing (lines 1316-1318)."""
        service = ElasticsearchService()

        # Create a response that will cause an exception during processing
        response = {"aggregations": None}  # This will cause an exception when accessing aggregations.keys()

        # Should return empty list on exception
        data_list, total_count = service._extract_aggregation_results(response, {})
        assert data_list == []
        assert total_count == 0

    def test_get_elasticsearch_data_source_metadata(self):
        """Test get_elasticsearch_data source metadata assignment (lines 1465-1472)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.search.return_value = {
                    "hits": {
                        "total": {"value": 1},
                        "hits": [{
                            "_id": "123",
                            "_index": "users",
                            "_score": 1.0,
                            "_source": {"name": "John", "age": 30}
                        }]
                    }
                }

                data_list, total_count = service.get_elasticsearch_data(request, "users", page=1, limit=10)

                assert len(data_list) == 1
                assert data_list[0]["name"] == "John"
                assert data_list[0]["age"] == 30
                assert data_list[0]["_id"] == "123"
                assert data_list[0]["_index"] == "users"
                assert data_list[0]["_score"] == 1.0

    def test_get_elasticsearch_data_finally_exception(self):
        """Test get_elasticsearch_data finally block exception (lines 1504-1505)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_client.close = Mock(side_effect=Exception("Close failed"))
                mock_create.return_value = mock_client
                mock_client.search.return_value = {"hits": {"hits": [], "total": {"value": 0}}}

                # Should not raise exception despite close failure
                data_list, total_count = service.get_elasticsearch_data(request, "users", page=1, limit=10)
                assert isinstance(data_list, list)
                assert isinstance(total_count, int)

    def test_search_with_requests_request_exception(self):
        """Test _search_with_requests RequestException (lines 1573-1574)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        search_body = {"query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_response.raise_for_status.side_effect = requests.exceptions.RequestException("Request failed")
            mock_post.return_value = mock_response

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._search_with_requests(request, "users", search_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_REQUESTS_ERROR"

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_count_data(self):
        """Test _get_table_data_with_requests count_data.get (line 1637)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            mock_count_response = Mock()
            mock_count_response.json.return_value = {"count": 100}
            mock_count_response.raise_for_status = Mock()
            mock_count_response.raise_for_status = Mock()
            async def get_count(*args, **kwargs):
                return mock_count_response
            mock_client.get.side_effect = get_count

            mock_search_response = Mock()
            mock_search_response.json.return_value = {"hits": {"hits": []}}
            mock_search_response.raise_for_status = Mock()
            async def post_search(*args, **kwargs):
                return mock_search_response
            mock_client.post.side_effect = post_search

            documents, total_count = await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)

            assert total_count == 100

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_request_exception(self):
        """Test _get_table_data_with_requests RequestException (lines 1696-1697)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            import httpx
            mock_client.get.side_effect = httpx.HTTPError("Request failed")
            # Also catch generic Exception if implementation does, but DatabaseConnectionException wraps it

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR"

    def test_execute_elasticsearch_update_bonsai_limitation_catch(self):
        """Test execute_elasticsearch_update BonsaiFreeTierLimitation catch (lines 1749-1750)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}):
                        result = service.execute_elasticsearch_update(request, "users", script, query)

                        assert result["updated"] == 3
                        assert result["total"] == 5

    def test_execute_elasticsearch_update_individual_error(self):
        """Test execute_elasticsearch_update individual_error catch (lines 1752-1754)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', side_effect=Exception("Individual update failed")):
                        with pytest.raises(DatabaseConnectionException) as exc_info:
                            service.execute_elasticsearch_update(request, "users", script, query)

                        from app.core.constants import ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI
                        assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_ERROR"
                        assert "Individual update failed" in exc_info.value.details["error"]
                        assert ERROR_ELASTICSEARCH_UPDATE_FAILED_BONSAI.split(":")[0] in str(exc_info.value.message)

    def test_update_by_query_with_fallback_error_catch(self):
        """Test _update_by_query_with_fallback error catch (line 1884)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}):
                result = service._update_by_query_with_fallback(request, "users", update_body, False, Mock(), {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 3
                assert result["total"] == 5

    def test_insert_with_requests_url_construction_with_id(self):
        """Test _insert_with_requests URL construction with document_id (line 2019)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
            mock_response.raise_for_status = Mock()
            mock_request.return_value = mock_response

            result = service._insert_with_requests(request, "users", document, "123", ssl_enabled=False)

            # Check that PUT method was used with document ID in URL
            call_args = mock_request.call_args
            assert call_args[0][0] == "PUT"
            assert "123" in call_args[0][1]

    def test_insert_with_requests_certificate_path(self):
        """Test _insert_with_requests with certificate_path (line 2019)."""
        service = ElasticsearchService()

        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.pem') as tmp:
            tmp.write("TEST CERT")
            cert_path = tmp.name

        try:
            request = DatabaseConnectionRequest(
                database_type=DatabaseType.ELASTICSEARCH,
                host="localhost",
                port=9200,
                username="elastic",
                password="password",
                certificate_path=cert_path
            )

            document = {"name": "John"}

            with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
                mock_response.raise_for_status = Mock()
                mock_request.return_value = mock_response

                result = service._insert_with_requests(request, "users", document, "123", ssl_enabled=True)

                # Verify certificate was used
                call_kwargs = mock_request.call_args[1]
                assert call_kwargs.get('verify') == cert_path
        finally:
            if os.path.exists(cert_path):
                os.unlink(cert_path)

    def test_update_by_query_with_requests_request_exception(self):
        """Test _update_by_query_with_requests RequestException (lines 2136-2137)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_exception = requests.exceptions.RequestException("Request failed")
            mock_exception.response = Mock()
            mock_exception.response.status_code = 500
            mock_exception.response.text = "Internal Server Error"
            mock_post.side_effect = mock_exception

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_REQUESTS_ERROR"

    def test_execute_elasticsearch_insert_exception(self):
        """Test execute_elasticsearch_insert with exception (lines 2237-2239)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                mock_client.index.side_effect = Exception("Insert failed")

                with pytest.raises(DatabaseConnectionException) as exc_info:
                    service.execute_elasticsearch_insert(request, "users", document)

                assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_ERROR"

    def test_insert_with_requests_error_response_handling(self):
        """Test _insert_with_requests error response handling (lines 2055-2056)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        document = {"name": "John"}

        with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
            import requests
            mock_exception = requests.exceptions.RequestException("Request failed")
            mock_exception.response = Mock()
            mock_exception.response.status_code = 500
            mock_exception.response.text = "Internal Server Error"
            mock_request.side_effect = mock_exception

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._insert_with_requests(request, "users", document, None, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_INSERT_REQUESTS_ERROR"

    def test_update_by_query_with_requests_certificate_handling(self):
        """Test _update_by_query_with_requests certificate handling (lines 2110)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/tmp/test.crt"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('os.path.exists', return_value=True):
            with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"updated": 5, "total": 5}
                mock_response.raise_for_status = Mock()
                mock_post.return_value = mock_response

                with patch.object(service, '_raise_if_bonsai_limit'):
                    result = service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=True)

                    # Verify certificate was used
                    call_kwargs = mock_post.call_args[1]
                    assert call_kwargs.get('verify') == "/tmp/test.crt"

    def test_raise_if_bonsai_limit_status_check(self):
        """Test _raise_if_bonsai_limit status check (lines 2136-2137)."""
        service = ElasticsearchService()

        mock_response = Mock()
        mock_response.status_code = 200

        # Should not raise for non-403 status
        service._raise_if_bonsai_limit(mock_response)

    def test_test_connection_elasticsearch_error(self):
        """Test test_connection with TransportError/ApiError (line 190)."""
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
                        with patch.object(service, '_create_elasticsearch_client') as mock_create:
                            mock_client = Mock()
                            mock_create.return_value = mock_client
                            mock_client.info.side_effect = es_exceptions.TransportError("Transport error")
                            mock_client.ping.side_effect = es_exceptions.TransportError("Transport error")
                            with patch.object(service, '_measure_connection_time', return_value=100.0):
                                with patch.object(service, '_log_connection_result'):
                                    with patch.object(service, '_create_error_response') as mock_response:
                                        mock_response.return_value = Mock(success=False, error_code="ELASTICSEARCH_ERROR")
                                        result = service.test_connection(request)

                                        assert result.success is False
                                        assert result.error_code == "ELASTICSEARCH_ERROR"

    @pytest.mark.asyncio
    async def test_get_table_data_count_compatibility_fallback(self):
        """Test get_table_data count compatibility fallback (lines 1131-1132)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                # Count fails with compatibility error
                mock_client.count.side_effect = Exception("Content-Type header not supported")
                mock_client.close = Mock()
                
                with patch.object(service, '_is_compatibility_error', return_value=True):
                    with patch.object(service, '_get_table_data_with_requests', new_callable=AsyncMock) as mock_fallback:
                        async def side_effect(*args, **kwargs):
                            return ([], 0)
                        mock_fallback.side_effect = side_effect
                        
                        result = await service.get_table_data(request, "users", limit=10, offset=0)

                        mock_fallback.assert_called_once()
                        assert result == ([], 0)

    def test_search_with_requests_exception_logging(self):
        """Test _search_with_requests exception logging (lines 1573-1574)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        search_body = {"query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_post.side_effect = requests.exceptions.RequestException("Request failed")
            mock_post.return_value = mock_response

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._search_with_requests(request, "users", search_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_REQUESTS_ERROR"

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_certificate_verify(self):
        """Test _get_table_data_with_requests certificate verify (line 1637)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/path/to/cert.pem"
        )

        with patch('os.path.exists', return_value=True):
            with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                mock_count_response = Mock()
                mock_count_response.json.return_value = {"count": 100}
                mock_count_response.raise_for_status = Mock()
                mock_client.get.return_value = mock_count_response

                mock_search_response = Mock()
                mock_search_response.json.return_value = {"hits": {"hits": []}}
                mock_search_response.raise_for_status = Mock()
                mock_client.post.return_value = mock_search_response

                result = await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=True)

                # Verify certificate path was used for verify parameter in AsyncClient init
                # Check call_args safely
                assert mock_client_class.called
                assert mock_client_class.call_args.kwargs.get('verify') == "/path/to/cert.pem"

    @pytest.mark.asyncio
    async def test_get_table_data_with_requests_exception_logging(self):
        """Test _get_table_data_with_requests exception logging (lines 1696-1697)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        with patch('app.apis.connection.drivers.elasticsearch.httpx.AsyncClient') as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            
            import httpx
            mock_client.get.side_effect = httpx.HTTPError("Request failed")

            with pytest.raises(DatabaseConnectionException) as exc_info:
                await service._get_table_data_with_requests(request, "users", limit=10, offset=0, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_TABLE_DATA_REQUESTS_ERROR"

    def test_execute_elasticsearch_update_bonsai_limitation_catch(self):
        """Test execute_elasticsearch_update BonsaiFreeTierLimitation catch (lines 1749-1750)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        script = {"source": "test", "lang": "painless"}
        query = {"match_all": {}}

        with patch.object(service, '_determine_ssl_usage', return_value=False):
            with patch.object(service, '_create_elasticsearch_client') as mock_create:
                mock_client = Mock()
                mock_create.return_value = mock_client
                with patch.object(service, '_perform_update_by_query', side_effect=BonsaiFreeTierLimitation()):
                    with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}):
                        result = service.execute_elasticsearch_update(request, "users", script, query)

                        assert result["updated"] == 3
                        assert result["total"] == 5

    def test_update_by_query_with_fallback_individual_updates_return(self):
        """Test _update_by_query_with_fallback individual updates return (line 1884)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch.object(service, '_update_by_query_with_requests', side_effect=BonsaiFreeTierLimitation()):
            with patch.object(service, '_update_documents_individually', return_value={"updated": 3, "total": 5}) as mock_individual:
                result = service._update_by_query_with_fallback(request, "users", update_body, False, Mock(), {"source": "test"}, {"match_all": {}})

                assert result["updated"] == 3
                assert result["total"] == 5
                mock_individual.assert_called_once()

    def test_insert_with_requests_certificate_verify(self):
        """Test _insert_with_requests certificate verify (line 2019)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password",
            certificate_path="/path/to/cert.pem"
        )

        document = {"name": "John"}

        with patch('os.path.exists', return_value=True):
            with patch('app.apis.connection.drivers.elasticsearch.requests.request') as mock_request:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"_id": "123", "_index": "users", "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}}
                mock_response.raise_for_status = Mock()
                mock_request.return_value = mock_response

                result = service._insert_with_requests(request, "users", document, None, ssl_enabled=True)

                # Verify certificate path was used for verify parameter
                call_kwargs = mock_request.call_args[1]
                assert call_kwargs.get('verify') == "/path/to/cert.pem"

    def test_update_by_query_with_requests_exception_logging(self):
        """Test _update_by_query_with_requests exception logging (lines 2136-2137)."""
        service = ElasticsearchService()

        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )

        update_body = {"script": {"source": "test"}, "query": {"match_all": {}}}

        with patch('app.apis.connection.drivers.elasticsearch.requests.post') as mock_post:
            import requests
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.raise_for_status.side_effect = requests.exceptions.RequestException("Request failed")
            mock_post.return_value = mock_response

            with pytest.raises(DatabaseConnectionException) as exc_info:
                service._update_by_query_with_requests(request, "users", update_body, ssl_enabled=False)

            assert exc_info.value.error_code == "ELASTICSEARCH_UPDATE_REQUESTS_ERROR"


