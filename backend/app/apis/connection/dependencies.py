"""
Database API Dependencies

This module provides FastAPI dependencies for database endpoints.
All endpoints are now public - no authentication required.
"""

# Service dependencies
from app.apis.connection.services.rule_based_query_generator import RuleBasedQueryGenerator
from app.apis.connection.services.sqlite import (
    SQLiteOperationsService,
    SQLiteQueryValidator,
    SQLiteResponseBuilder,
)
from app.apis.connection.services.sqlite.async_wrapper import AsyncSQLiteOperations
from app.database import get_db
from fastapi import Depends
from sqlalchemy.orm import Session


# Simple dependencies - no auth required
# All database access dependencies use a shared implementation to reduce duplication
def _create_database_dependency(operation: str):
    """
    Factory function to create database access dependencies.
    
    Creates a dependency function for a specific database operation. All operations
    currently have the same implementation (public access), but this factory allows
    for future extensibility (e.g., operation-specific logging, permissions).
    
    Args:
        operation (str): Type of operation (create, read, update, delete, execute).
            Used for documentation and potential future operation-specific logic.
    
    Returns:
        Callable: A dependency function that takes a database session and returns it.
    """

    def dependency(db: Session = Depends(get_db)) -> Session:
        """
        Database access dependency - public access.
        
        Args:
            db (Session): SQLAlchemy database session.
        
        Returns:
            Session: Database session for the specified operation.
        """
        # Currently all operations are public - no restrictions
        # Future: Can add operation-specific logic here (logging, permissions, etc.)
        return db

    # Set function name and docstring for better introspection
    dependency.__name__ = f"require_{operation}_database"
    dependency.__doc__ = f"""
    Dependency for {operation} database operations - public access.
    
    Args:
        db (Session): SQLAlchemy database session.
    
    Returns:
        Session: Database session for {operation} operations.
    """

    return dependency


# Create specific dependency functions using the factory
require_create_database = _create_database_dependency("create")
require_read_database = _create_database_dependency("read")
require_update_database = _create_database_dependency("update")
require_delete_database = _create_database_dependency("delete")
require_execute_query = _create_database_dependency("execute")


# Service factory dependencies (for dependency injection)
def get_rule_based_query_generator() -> RuleBasedQueryGenerator:
    """Dependency factory for RuleBasedQueryGenerator.
    
    Creates a new instance of the rule-based query generator. This factory
    is used by FastAPI's dependency injection system to provide query
    generation services to endpoints.
    
    The generator loads patterns from YAML configuration and provides
    fallback patterns if the config file is missing.
    
    Returns:
        RuleBasedQueryGenerator: A new instance of the query generator
            with patterns loaded from configuration or defaults.
    
    Example:
        Used automatically by FastAPI when an endpoint declares:
        ```python
        def my_endpoint(
            generator: RuleBasedQueryGenerator = Depends(get_rule_based_query_generator)
        ):
            ...
        ```
    """
    return RuleBasedQueryGenerator()


def get_sqlite_operations_service(
        query_generator: RuleBasedQueryGenerator = Depends(get_rule_based_query_generator)
) -> SQLiteOperationsService:
    """Dependency factory for SQLiteOperationsService.
    
    Creates a new instance of the SQLite operations service with an
    injected query generator. This factory demonstrates dependency
    injection: the query generator is automatically provided by FastAPI.
    
    Args:
        query_generator (RuleBasedQueryGenerator): Injected query generator
            instance. FastAPI automatically resolves this dependency by
            calling get_rule_based_query_generator().
    
    Returns:
        SQLiteOperationsService: A new instance of the operations service
            with the query generator injected.
    
    Example:
        Used automatically by FastAPI when an endpoint declares:
        ```python
        def my_endpoint(
            ops: SQLiteOperationsService = Depends(get_sqlite_operations_service)
        ):
            ...
        ```
    """
    return SQLiteOperationsService(query_generator=query_generator)


def get_sqlite_query_validator() -> SQLiteQueryValidator:
    """Dependency factory for SQLiteQueryValidator.
    
    Creates a new instance of the SQLite query validator. This service
    validates SQL queries against database schemas before execution,
    providing helpful error messages when tables or columns don't exist.
    
    Returns:
        SQLiteQueryValidator: A new instance of the query validator.
    
    Example:
        Used automatically by FastAPI when an endpoint declares:
        ```python
        def my_endpoint(
            validator: SQLiteQueryValidator = Depends(get_sqlite_query_validator)
        ):
            ...
        ```
    """
    return SQLiteQueryValidator()


def get_sqlite_response_builder(
        validator: SQLiteQueryValidator = Depends(get_sqlite_query_validator)
) -> SQLiteResponseBuilder:
    """Dependency factory for SQLiteResponseBuilder.
    
    Creates a new instance of the SQLite response builder with an
    injected query validator. The response builder constructs standardized
    response objects for query execution results.
    
    Args:
        validator (SQLiteQueryValidator): Injected query validator instance.
            FastAPI automatically resolves this dependency by calling
            get_sqlite_query_validator().
    
    Returns:
        SQLiteResponseBuilder: A new instance of the response builder
            with the validator injected.
    
    Example:
        Used automatically by FastAPI when an endpoint declares:
        ```python
        def my_endpoint(
            builder: SQLiteResponseBuilder = Depends(get_sqlite_response_builder)
        ):
            ...
        ```
    """
    return SQLiteResponseBuilder(validator=validator)


def get_async_sqlite_operations(
        operations_service: SQLiteOperationsService = Depends(get_sqlite_operations_service)
) -> AsyncSQLiteOperations:
    """Dependency factory for AsyncSQLiteOperations.
    
    Creates a new async wrapper for SQLite operations. This wrapper
    prevents blocking the event loop by running database operations
    in separate threads. Essential for production use with FastAPI.
    
    Args:
        operations_service (SQLiteOperationsService): Injected synchronous
            operations service. FastAPI automatically resolves this dependency
            by calling get_sqlite_operations_service().
    
    Returns:
        AsyncSQLiteOperations: An async wrapper that delegates to the
            synchronous operations service, running all operations in
            a thread pool to avoid blocking the event loop.
    
    Example:
        Used automatically by FastAPI when an endpoint declares:
        ```python
        async def my_endpoint(
            async_ops: AsyncSQLiteOperations = Depends(get_async_sqlite_operations)
        ):
            result = await async_ops.execute_insert_query(...)
        ```
    
    Note:
        Always use this async wrapper in FastAPI endpoints. Using the
        synchronous SQLiteOperationsService directly will block the
        entire server, preventing it from handling other requests.
    """
    return AsyncSQLiteOperations(operations_service)


__all__ = [
    'require_create_database',
    'require_read_database',
    'require_update_database',
    'require_delete_database',
    'require_execute_query',
    'get_rule_based_query_generator',
    'get_sqlite_operations_service',
    'get_sqlite_query_validator',
    'get_sqlite_response_builder',
    'get_async_sqlite_operations',
]
