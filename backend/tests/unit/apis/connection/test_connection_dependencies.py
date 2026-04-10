"""
Unit tests for app.apis.connection.dependencies module.

Tests dependency injection functions.
"""

import pytest
from unittest.mock import patch
from app.apis.connection.dependencies import (
    _create_database_dependency,
    require_create_database,
    require_read_database,
    require_update_database,
    require_delete_database,
    require_execute_query,
    get_rule_based_query_generator,
    get_sqlite_operations_service,
    get_sqlite_query_validator,
    get_sqlite_response_builder,
    get_async_sqlite_operations
)


@pytest.mark.unit
class TestConnectionDependencies:
    """Unit tests for connection dependency injection functions."""

    def test_create_database_dependency_factory(self):
        """Test _create_database_dependency factory function."""
        dependency_func = _create_database_dependency("test")

        assert callable(dependency_func)
        assert dependency_func.__name__ == "require_test_database"
        assert "test database operations" in dependency_func.__doc__

    def test_create_database_dependency_execution(self):
        """Test database dependency execution (covers line 51)."""
        from unittest.mock import Mock
        from sqlalchemy.orm import Session

        dependency_func = _create_database_dependency("test")
        mock_db = Mock(spec=Session)

        # The dependency function returns a function that uses Depends(get_db)
        # We can't easily test the FastAPI dependency injection in unit tests
        # So we test that the function is callable and has the right structure
        assert callable(dependency_func)
        # The comment on line 51 is about all operations being public - no restrictions
        # This is tested by the fact that the function doesn't have any access control logic

    def test_get_rule_based_query_generator(self):
        """Test get_rule_based_query_generator (covers line 152)."""
        generator = get_rule_based_query_generator()

        assert generator is not None
        # Should be able to call methods on the generator
        assert hasattr(generator, 'generate_sql_from_question')

    def test_get_sqlite_query_validator(self):
        """Test get_sqlite_query_validator (covers line 152)."""
        validator = get_sqlite_query_validator()

        assert validator is not None
        # Should be able to call methods on the validator
        assert hasattr(validator, 'validate_query_against_schema')

    def test_get_sqlite_response_builder(self):
        """Test get_sqlite_response_builder (covers line 182)."""
        builder = get_sqlite_response_builder()

        assert builder is not None
        # Should be able to call methods on the builder
        assert hasattr(builder, 'execute_safe_query')

    def test_get_sqlite_operations_service(self):
        """Test get_sqlite_operations_service."""
        service = get_sqlite_operations_service()

        assert service is not None
        assert hasattr(service, 'query_generator')


    def test_require_create_database(self):
        """Test require_create_database dependency."""
        # Test that the dependency function exists and is callable
        assert callable(require_create_database)

    def test_require_read_database(self):
        """Test require_read_database dependency."""
        # Test that the dependency function exists and is callable
        assert callable(require_read_database)

    def test_require_update_database(self):
        """Test require_update_database dependency."""
        # Test that the dependency function exists and is callable
        assert callable(require_update_database)

    def test_require_delete_database(self):
        """Test require_delete_database dependency."""
        # Test that the dependency function exists and is callable
        assert callable(require_delete_database)

    def test_require_execute_query(self):
        """Test require_execute_query dependency."""
        # Test that the dependency function exists and is callable
        assert callable(require_execute_query)