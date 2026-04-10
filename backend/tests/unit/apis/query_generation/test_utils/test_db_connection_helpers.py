"""
Unit tests for app.apis.query_generation.utils.db_connection_helpers module.

Tests database connection helper utilities.
"""

import pytest
from app.apis.query_generation.utils.db_connection_helpers import (
    create_connection_request,
    is_insert_query,
    validate_database_type_for_insert
)
from app.apis.connection.schemas import DatabaseType


@pytest.mark.unit
class TestDBConnectionHelpers:
    """Unit tests for database connection helpers."""
    
    def test_create_connection_request(self):
        """Test creating connection request from dict."""
        connection_dict = {
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "test",
            "password": "test",
            "database": "testdb"
        }
        
        request = create_connection_request(connection_dict)
        
        assert request is not None
        assert request.database_type == DatabaseType.POSTGRESQL
        assert request.host == "localhost"
    
    def test_is_insert_query_true(self):
        """Test detecting INSERT query."""
        query = "INSERT INTO users VALUES (1, 'Test')"
        
        result = is_insert_query(query)
        
        assert result is True
    
    def test_is_insert_query_false(self):
        """Test detecting non-INSERT query."""
        query = "SELECT * FROM users"
        
        result = is_insert_query(query)
        
        assert result is False
    
    def test_validate_database_type_for_insert_postgresql(self):
        """Test validating PostgreSQL for INSERT."""
        # Should not raise exception for PostgreSQL
        result = validate_database_type_for_insert(DatabaseType.POSTGRESQL.value)
        
        # Function returns None on success
        assert result is None
    
    def test_validate_database_type_for_insert_sqlite(self):
        """Test validating SQLite for INSERT."""
        # SQLite should raise HTTPException as it's not allowed
        from fastapi import HTTPException
        with pytest.raises(HTTPException):
            validate_database_type_for_insert(DatabaseType.SQLITE.value)
    
    def test_validate_database_type_for_insert_neo4j(self):
        """Test validating Neo4j for INSERT."""
        # Neo4j should raise HTTPException as it's not allowed
        from fastapi import HTTPException
        with pytest.raises(HTTPException):
            validate_database_type_for_insert(DatabaseType.NEO4J.value)

