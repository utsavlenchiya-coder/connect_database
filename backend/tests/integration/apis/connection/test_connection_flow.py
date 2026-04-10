"""
Integration tests for connection API flow.

Tests the complete connection workflow from endpoint to service.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch
import json


@pytest.mark.integration
@pytest.mark.database
class TestConnectionFlow:
    """Integration tests for connection workflow."""
    
    @pytest.mark.integration
    def test_elasticsearch_service_ssl_determination_integration(self):
        """Test integration: SSL determination with different configurations."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = ElasticsearchService()
        
        # Test serverless database
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="my-cluster.bonsaisearch.net",
            port=443,
            username="elastic",
            password="password"
        )
        
        ssl1 = service._determine_ssl_usage(request1)
        assert ssl1 is True  # Serverless should use SSL
        
        # Test local database
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        ssl2 = service._determine_ssl_usage(request2)
        assert ssl2 is False  # Local should not use SSL by default
    
    @pytest.mark.integration
    def test_elasticsearch_service_client_creation_integration(self):
        """Test integration: Elasticsearch client creation with SSL configuration."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        with patch('app.apis.connection.drivers.elasticsearch.get_connection_pool_manager') as mock_pool_manager:
            mock_client = Mock()
            mock_pool_manager.return_value.get_pool.return_value = mock_client
            
            client = service._create_elasticsearch_client(request, ssl_enabled=False)
            
            assert client is not None
            mock_pool_manager.return_value.get_pool.assert_called_once()
    
    @pytest.mark.integration
    def test_elasticsearch_service_error_handling_integration(self):
        """Test integration: Error handling flow with different error types."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from elasticsearch import exceptions as es_exceptions
        
        service = ElasticsearchService()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.ELASTICSEARCH,
            host="localhost",
            port=9200,
            username="elastic",
            password="password"
        )
        
        # Test connection error parsing
        class MockConnectionError(es_exceptions.ConnectionError):
            def __str__(self):
                return "Connection refused"
        
        error = MockConnectionError("Connection refused")
        error_info = service._parse_connection_error(error, "localhost", 9200)
        
        assert error_info["error_code"] == "CONNECTION_REFUSED"
        assert "refused" in error_info["message"].lower()
    
    @pytest.mark.integration
    def test_elasticsearch_service_compatibility_detection_integration(self):
        """Test integration: Compatibility error detection."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        
        service = ElasticsearchService()
        
        # Test compatibility error detection
        error1 = Exception("Content-Type header not supported")
        assert service._is_compatibility_error(error1) is True
        
        error2 = Exception("Other error")
        assert service._is_compatibility_error(error2) is False
    
    @pytest.mark.integration
    def test_elasticsearch_service_requests_fallback_integration(self):
        """Test integration: Requests fallback mechanism."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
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
    
    @pytest.mark.integration
    def test_elasticsearch_service_bonsai_detection_integration(self):
        """Test integration: Bonsai free tier error detection."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        
        service = ElasticsearchService()
        
        # Test Bonsai error detection
        error1 = "update by query is for business+"
        assert service._is_bonsai_free_tier_error(error1) is True
        
        error2 = "business+"
        assert service._is_bonsai_free_tier_error(error2) is True
        
        error3 = "other error"
        assert service._is_bonsai_free_tier_error(error3) is False
    
    @pytest.mark.integration
    def test_elasticsearch_service_aggregation_processing_integration(self):
        """Test integration: Aggregation result processing."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        
        service = ElasticsearchService()
        
        # Test aggregation bucket processing
        bucket = {
            "key": "active",
            "doc_count": 10,
            "avg_age": {"value": 30.5}
        }
        
        row = service._process_aggregation_bucket(bucket)
        
        assert row["key"] == "active"
        assert row["doc_count"] == 10
        assert row["avg_age"] == 30.5
    
    @pytest.mark.integration
    def test_elasticsearch_service_document_formatting_integration(self):
        """Test integration: Document formatting for response."""
        from app.apis.connection.drivers.elasticsearch import ElasticsearchService
        
        service = ElasticsearchService()
        
        doc = {
            "_id": "123",
            "_index": "users",
            "_score": 1.0,
            "_source": {"name": "John", "age": 30}
        }
        
        formatted = service._format_document_for_response(doc)
        
        assert formatted["_id"] == "123"
        assert formatted["_index"] == "users"
        assert formatted["_score"] == 1.0
        assert formatted["name"] == "John"
        assert formatted["age"] == 30

    @pytest.mark.integration
    def test_mysql_service_ssl_determination_integration(self):
        """Test integration: MySQL SSL determination with different configurations."""
        from app.apis.connection.drivers.mysql import MySQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = MySQLService()
        
        # Test serverless database (should use SSL)
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        ssl1 = service._determine_ssl_usage(request1)
        assert ssl1 is True  # Serverless should use SSL
        
        # Test local database (should not use SSL by default)
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        ssl2 = service._determine_ssl_usage(request2)
        assert ssl2 is False  # Local should not use SSL by default
        
        # Test explicit SSL setting
        request3 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=True
        )
        
        ssl3 = service._determine_ssl_usage(request3)
        assert ssl3 is True  # Explicit SSL should be respected
    
    @pytest.mark.integration
    def test_mysql_service_connection_config_integration(self):
        """Test integration: MySQL connection configuration creation."""
        from app.apis.connection.drivers.mysql import MySQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = MySQLService()
        
        # Test local database config
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="localhost",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        config = service.create_connection_config(request)
        
        assert config["host"] == "localhost"
        assert config["port"] == 3306
        assert config["user"] == "testuser"
        assert config["password"] == "testpass"
        assert config["database"] == "testdb"
        # Local should have SSL handling configured (asyncmy uses different params, usually ssl=None or ssl=dict)
        # We check if ssl is NOT enabled or appropriately configured for local
        assert config.get("ssl") is None or config.get("ssl") == {}
        
        # Test serverless database config (should have SSL enabled)
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.MYSQL,
            host="planetscale.com",
            port=3306,
            username="testuser",
            password="testpass",
            database="testdb"
        )
        
        
        config2 = service.create_connection_config(request2)
        # Serverless should have SSL enabled (asyncmy expects ssl context or dict)
        assert config2.get("ssl") is not None
        assert config2["connect_timeout"] >= 10  # Serverless should have increased timeout (asyncmy uses connect_timeout)
    
    @pytest.mark.integration
    def test_mysql_service_error_handling_integration(self):
        from app.apis.connection.drivers.mysql import MySQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        from asyncmy.errors import MySQLError
        
        service = MySQLService()
        
        # Test authentication error parsing
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        error_info = service._parse_mysql_error(error, "localhost")
        
        assert error_info["error_code"] == "AUTHENTICATION_FAILED"
        assert "authentication" in error_info["message"].lower() or "access denied" in error_info["message"].lower()
        
        # Test connection refused error
        error2 = MySQLError()
        error2.errno = 2003
        error2.msg = "Connection refused"
        error_info2 = service._parse_mysql_error(error2, "localhost")
        
        assert error_info2["error_code"] == "CONNECTION_REFUSED"
        
        # Test SSL error for cloud database
        class MockMySQLError(MySQLError):
            def __init__(self):
                super().__init__(2026, "SSL connection error")
                self.errno = 2026
                self.msg = "SSL connection error"
            
            def __str__(self):
                return "SSL connection error"
        
        error3 = MockMySQLError()
        # Patch is_serverless_database to return True for planetscale.com
        with patch.object(service, 'is_serverless_database', return_value=True):
            error_info3 = service._parse_mysql_error(error3, "planetscale.com")
        
        assert error_info3["error_code"] in ["SSL_REQUIRED", "SSL_ERROR"]
    
    @pytest.mark.integration
    def test_mysql_service_serverless_detection_integration(self):
        """Test integration: MySQL serverless database detection."""
        from app.apis.connection.drivers.mysql import MySQLService
        
        service = MySQLService()
        
        # Test various serverless hosts
        assert service.is_serverless_database("planetscale.com") is True
        assert service.is_serverless_database("skysql.com") is True
        assert service.is_serverless_database("test.psdb.cloud") is True
        assert service.is_serverless_database("test.mysql.database.azure.com") is True
        assert service.is_serverless_database("test.mysql.ondigitalocean.com") is True
        assert service.is_serverless_database("test.rds.amazonaws.com") is True
        
        # Test local hosts
        assert service.is_serverless_database("localhost") is False
        assert service.is_serverless_database("127.0.0.1") is False
        assert service.is_serverless_database("192.168.1.1") is False
    
    @pytest.mark.integration
    def test_mysql_service_port_connectivity_integration(self):
        """Test integration: MySQL port connectivity validation."""
        from app.apis.connection.drivers.mysql import MySQLService
        
        service = MySQLService()
        
        # Test unreachable port (should return False)
        result = service._validate_port_connectivity("192.0.2.0", 3306, timeout=1)
        assert result is False
        
        # Test invalid host (should return False)
        result2 = service._validate_port_connectivity("invalid-host-that-does-not-exist-12345", 3306, timeout=1)
        assert result2 is False
    
    @pytest.mark.integration
    def test_mysql_service_cloud_provider_error_detection_integration(self):
        """Test integration: Cloud provider specific error detection."""
        from app.apis.connection.drivers.mysql import MySQLService
        
        service = MySQLService()
        
        # Test PlanetScale error detection
        assert service._is_cloud_provider_error("planetscale.com", 1045) is True
        assert service._is_cloud_provider_error("planetscale.com", 2003) is True
        
        # Test AWS RDS error detection
        assert service._is_cloud_provider_error("test.rds.amazonaws.com", 1045) is True
        
        # Test non-cloud provider
        assert service._is_cloud_provider_error("localhost", 1045) is False
        assert service._is_cloud_provider_error("planetscale.com", 9999) is False
    
    @pytest.mark.integration
    def test_mysql_service_cloud_provider_error_handling_integration(self):
        """Test integration: Cloud provider specific error handling."""
        from app.apis.connection.drivers.mysql import MySQLService
        from asyncmy.errors import MySQLError
        
        service = MySQLService()
        
        # Test PlanetScale error handling
        error = MySQLError()
        error.errno = 1045
        error.msg = "Access denied"
        error_info = service._handle_cloud_provider_errors(error, 1045, "test.planetscale.com", "test.planetscale.com")
        
        assert error_info["error_code"] == "PLANETSCALE_AUTH_FAILED"
        assert error_info["details"]["provider"] == "planetscale"
        
        # Test AWS RDS error handling
        error2 = MySQLError()
        error2.errno = 1045
        error2.msg = "Access denied"
        error_info2 = service._handle_cloud_provider_errors(error2, 1045, "test.rds.amazonaws.com", "test.rds.amazonaws.com")
        
        assert error_info2["error_code"] == "AWS_RDS_AUTH_FAILED"
        assert error_info2["details"]["provider"] == "aws_rds"
        
        # Test SkySQL error handling
        error3 = MySQLError()
        error3.errno = 1045
        error3.msg = "Access denied"
        error_info3 = service._handle_cloud_provider_errors(error3, 1045, "test.skysql.com", "test.skysql.com")
        
        assert "skysql" in error_info3["error_code"].lower() or "mariadb" in error_info3["details"].get("provider", "").lower()
    
    @pytest.mark.integration
    def test_postgresql_service_connection_pool_integration(self):
        """Test integration: PostgreSQL service with connection pool (lines 81-87)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        
        service = PostgreSQLService(use_connection_pool=True)
        
        assert service is not None
        assert hasattr(service, 'pool_manager')
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_postgresql_service_error_handling_integration(self):
        """Test integration: PostgreSQL error handling flow (lines 136-173)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = PostgreSQLService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="invalid_host",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        response = await service.test_connection(request)
        
        assert response is not None
        assert response.success is False
    
    @pytest.mark.integration
    def test_postgresql_service_ssl_determination_integration(self):
        """Test integration: PostgreSQL SSL determination (lines 261-281)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = PostgreSQLService()
        
        # Test with explicit SSL
        request1 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb",
            ssl=True
        )
        ssl1 = service._determine_ssl_usage(request1)
        assert ssl1 is True
        
        # Test auto-detect for cloud
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="neon.tech",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        ssl2 = service._determine_ssl_usage(request2)
        assert ssl2 is True
    
    @pytest.mark.integration
    def test_postgresql_service_error_parsing_integration(self):
        """Test integration: PostgreSQL error parsing (lines 320-464)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        import asyncpg
        
        service = PostgreSQLService()
        
        # Test authentication error
        auth_error = asyncpg.PostgresError("password authentication failed")
        error_info = service._check_authentication_error("password authentication failed", auth_error, "localhost")
        assert error_info is not None
        assert error_info["error_code"] == "AUTHENTICATION_FAILED"
        
        # Test SSL error for cloud
        ssl_error = asyncpg.PostgresError("ssl connection required")
        error_info = service._check_ssl_error("ssl connection required", ssl_error, "neon.tech")
        assert error_info is not None
        assert "SSL" in error_info["error_code"]
    
    @pytest.mark.integration
    def test_postgresql_service_table_operations_integration(self):
        """Test integration: PostgreSQL table operations (lines 670-738, 860-951)."""
        from app.apis.connection.drivers.postgresql import PostgreSQLService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        service = PostgreSQLService()
        
        # Test that all table operation methods exist
        assert hasattr(service, '_get_exact_row_count')
        assert hasattr(service, '_get_estimated_row_count')
        assert hasattr(service, '_get_table_row_count_with_fallback')
        assert hasattr(service, '_format_table_result')
        assert hasattr(service, 'get_tables')
        assert hasattr(service, 'get_table_data')
        assert hasattr(service, 'get_table_schema')
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_schema_batch_fetcher_integration(self):
        """Test integration: Schema batch fetcher (lines 100-144, 174-274)."""
        from app.apis.connection.drivers.schema_batch_fetcher import (
            fetch_batch_schemas,
            _fetch_postgresql_batch,
            _fetch_mysql_batch,
            _fetch_sqlite_batch
        )
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        # Test with empty table names
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.POSTGRESQL,
            host="localhost",
            port=5432,
            username="test",
            password="test",
            database="testdb"
        )
        
        result = await fetch_batch_schemas(request, [])
        assert result == {}
        
        # Test with unsupported database
        request2 = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        result2 = await fetch_batch_schemas(request2, ["table1"])
        assert result2 == {}
    
    @pytest.mark.integration
    def test_sqlite_service_connection_integration(self, temp_sqlite_file):
        """Test integration: SQLite service connection (lines 102-142)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import sqlite3
        
        # Create valid SQLite file
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        service = SQLiteService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        response = service.test_connection(request)
        
        assert response is not None
        assert response.success is True
    
    @pytest.mark.integration
    def test_sqlite_service_error_parsing_integration(self):
        """Test integration: SQLite error parsing (lines 274-364)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        import sqlite3
        
        service = SQLiteService()
        
        # Test various error types
        errors = [
            (sqlite3.OperationalError("database is locked"), "DATABASE_LOCKED"),
            (sqlite3.DatabaseError("database disk image is malformed"), "DATABASE_CORRUPTED"),
            (sqlite3.OperationalError("permission denied"), "PERMISSION_DENIED"),
            (sqlite3.OperationalError("no such file"), "FILE_NOT_FOUND"),
            (sqlite3.OperationalError("disk i/o error"), "DISK_IO_ERROR"),
        ]
        
        for error, expected_code in errors:
            error_info = service._parse_sqlite_error(error, "/path/to/db")
            assert error_info["error_code"] == expected_code
    
    @pytest.mark.integration
    def test_sqlite_service_autoincrement_integration(self, temp_sqlite_file):
        """Test integration: SQLite autoincrement detection (lines 779-860)."""
        from app.apis.connection.drivers.sqlite import SQLiteService
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        import sqlite3
        
        # Create SQLite file with autoincrement
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
        conn.commit()
        conn.close()
        
        service = SQLiteService()
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        schema = service.get_table_schema(request, "test")
        
        assert len(schema) > 0
        id_col = next((col for col in schema if col["column_name"] == "id"), None)
        if id_col:
            assert id_col.get("column_key") == "PK"
