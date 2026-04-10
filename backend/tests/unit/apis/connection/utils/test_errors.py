"""
Unit tests for app.apis.connection.utils.errors module.

Tests database error parsing utilities.
"""

import pytest
from app.apis.connection.utils.errors import (
    parse_database_error,
    _parse_postgresql_error,
    _parse_mysql_error,
    _parse_sqlite_error,
    _parse_neo4j_error,
    _parse_elasticsearch_error,
)


@pytest.mark.unit
class TestDatabaseErrorParsing:
    """Unit tests for database error parsing functions."""

    def test_parse_postgresql_error_connection_refused(self):
        """Test PostgreSQL connection refused error."""
        error = "connection refused"
        result = _parse_postgresql_error(error)
        assert "PostgreSQL server is not running" in result

    def test_parse_postgresql_error_authentication_failed(self):
        """Test PostgreSQL authentication failed error."""
        error = "authentication failed for user"
        result = _parse_postgresql_error(error)
        assert "Invalid username or password" in result

    def test_parse_postgresql_error_database_not_exist(self):
        """Test PostgreSQL database does not exist error."""
        error = "database 'testdb' does not exist"
        result = _parse_postgresql_error(error)
        assert "Database does not exist" in result

    def test_parse_postgresql_error_role_not_exist(self):
        """Test PostgreSQL role does not exist error."""
        error = "role 'testuser' does not exist"
        result = _parse_postgresql_error(error)
        assert "User role does not exist" in result

    def test_parse_postgresql_error_unknown(self):
        """Test PostgreSQL unknown error."""
        error = "some unknown error"
        result = _parse_postgresql_error(error)
        assert result == "Check your connection parameters and try again"

    def test_parse_mysql_error_access_denied(self):
        """Test MySQL access denied error."""
        error = "access denied for user"
        result = _parse_mysql_error(error)
        assert "Invalid username or password" in result

    def test_parse_mysql_error_unknown_database(self):
        """Test MySQL unknown database error."""
        error = "unknown database 'testdb'"
        result = _parse_mysql_error(error)
        assert "Database does not exist" in result

    def test_parse_mysql_error_cant_connect(self):
        """Test MySQL can't connect error."""
        error = "can't connect to mysql server"
        result = _parse_mysql_error(error)
        assert "MySQL server is not running" in result

    def test_parse_mysql_error_unknown(self):
        """Test MySQL unknown error."""
        error = "some unknown error"
        result = _parse_mysql_error(error)
        assert result == "Check your connection parameters and try again"

    def test_parse_sqlite_error_unable_to_open(self):
        """Test SQLite unable to open database error."""
        error = "unable to open database file"
        result = _parse_sqlite_error(error)
        assert "Database file does not exist" in result

    def test_parse_sqlite_error_locked(self):
        """Test SQLite database locked error."""
        error = "database is locked"
        result = _parse_sqlite_error(error)
        assert "Database is locked" in result

    def test_parse_sqlite_error_unknown(self):
        """Test SQLite unknown error."""
        error = "some unknown error"
        result = _parse_sqlite_error(error)
        assert result == "Check your connection parameters and try again"

    def test_parse_neo4j_error_authentication(self):
        """Test Neo4j authentication error."""
        error = "authentication failed"
        result = _parse_neo4j_error(error)
        assert "Invalid Neo4j credentials" in result

    def test_parse_neo4j_error_service_unavailable(self):
        """Test Neo4j service unavailable error."""
        error = "service unavailable"
        result = _parse_neo4j_error(error)
        assert "Neo4j server is not running" in result

    def test_parse_neo4j_error_unknown(self):
        """Test Neo4j unknown error."""
        error = "some unknown error"
        result = _parse_neo4j_error(error)
        assert result == "Check your connection parameters and try again"

    def test_parse_elasticsearch_error_unauthorized(self):
        """Test Elasticsearch unauthorized error."""
        error = "unauthorized"
        result = _parse_elasticsearch_error(error)
        assert "Invalid Elasticsearch credentials" in result

    def test_parse_elasticsearch_error_401(self):
        """Test Elasticsearch 401 error."""
        error = "HTTP 401 Unauthorized"
        result = _parse_elasticsearch_error(error)
        assert "Invalid Elasticsearch credentials" in result

    def test_parse_elasticsearch_error_connection_refused(self):
        """Test Elasticsearch connection refused error."""
        error = "connection refused"
        result = _parse_elasticsearch_error(error)
        assert "Elasticsearch server is not running" in result

    def test_parse_elasticsearch_error_unknown(self):
        """Test Elasticsearch unknown error."""
        error = "some unknown error"
        result = _parse_elasticsearch_error(error)
        assert result == "Check your connection parameters and try again"

    def test_parse_database_error_postgresql(self):
        """Test parse_database_error with PostgreSQL."""
        error = Exception("connection refused")
        result = parse_database_error(error, "postgresql")

        assert result["error_type"] == "Exception"
        assert result["message"] == "connection refused"
        assert result["database_type"] == "postgresql"
        assert "PostgreSQL server is not running" in result["suggestion"]

    def test_parse_database_error_mysql(self):
        """Test parse_database_error with MySQL."""
        error = Exception("access denied")
        result = parse_database_error(error, "mysql")

        assert result["error_type"] == "Exception"
        assert result["message"] == "access denied"
        assert result["database_type"] == "mysql"
        assert "Invalid username or password" in result["suggestion"]

    def test_parse_database_error_sqlite(self):
        """Test parse_database_error with SQLite."""
        error = Exception("unable to open database")
        result = parse_database_error(error, "sqlite")

        assert result["error_type"] == "Exception"
        assert result["message"] == "unable to open database"
        assert result["database_type"] == "sqlite"
        assert "Database file does not exist" in result["suggestion"]

    def test_parse_database_error_neo4j(self):
        """Test parse_database_error with Neo4j."""
        error = Exception("authentication failed")
        result = parse_database_error(error, "neo4j")

        assert result["error_type"] == "Exception"
        assert result["message"] == "authentication failed"
        assert result["database_type"] == "neo4j"
        assert "Invalid Neo4j credentials" in result["suggestion"]

    def test_parse_database_error_elasticsearch(self):
        """Test parse_database_error with Elasticsearch."""
        error = Exception("unauthorized")
        result = parse_database_error(error, "elasticsearch")

        assert result["error_type"] == "Exception"
        assert result["message"] == "unauthorized"
        assert result["database_type"] == "elasticsearch"
        assert "Invalid Elasticsearch credentials" in result["suggestion"]

    def test_parse_database_error_unknown_type(self):
        """Test parse_database_error with unknown database type."""
        error = Exception("some error")
        result = parse_database_error(error, "unknown")

        assert result["error_type"] == "Exception"
        assert result["message"] == "some error"
        assert result["database_type"] == "unknown"
        assert result["suggestion"] == "Check your connection parameters and try again"