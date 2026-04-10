"""
Database Connection Manager Service

This module provides a unified interface for managing database connections
across different database types, acting as a factory and coordinator for
various database service implementations.

This is the refactored version - focused ONLY on database operations.
All NLP/AI functionality has been moved to the AI API.
"""

import asyncio
import inspect
import logging
from typing import Dict, Any, List

import app.apis.connection.drivers  # noqa: F401 - triggers driver registration
from app.apis.connection.drivers import BaseDatabaseService
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType
)
from app.apis.connection.registry import get_registered_driver_classes
from app.core.constants import (
    ERROR_UNSUPPORTED_DATABASE_TYPE,
    ERROR_CONNECTION_TEST_FAILED
)
from app.core.exceptions import DatabaseUnsupportedException
from starlette.concurrency import run_in_threadpool

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Connection manager for database services.
    
    Provides a unified interface for testing connections across different
    database types and manages service instances efficiently.
    
    This manager is focused ONLY on database connection operations.
    For NLP/AI features, use the AI API instead.
    """

    def __init__(self):
        """
        Initialize the connection manager with available database services.
        """
        self.logger = logger
        driver_classes = get_registered_driver_classes()
        self._services: Dict[DatabaseType, BaseDatabaseService] = {
            database_type: driver_class()
            for database_type, driver_class in driver_classes.items()
        }

    async def test_connection(
            self,
            request: DatabaseConnectionRequest
    ) -> DatabaseConnectionResponse:
        """
        Test database connection using the appropriate service.
        
        Args:
            request: Database connection request
            
        Returns:
            DatabaseConnectionResponse: Connection test result
            
        Raises:
            DatabaseUnsupportedException: If database type is not supported
        """
        # Validate database type
        if request.database_type not in self._services:
            supported_types = list(self._services.keys())
            supported_types_str = ', '.join([t.value for t in supported_types])
            raise DatabaseUnsupportedException(
                ERROR_UNSUPPORTED_DATABASE_TYPE.format(
                    database_type=request.database_type,
                    supported_types=supported_types_str
                ),
                {
                    "requested_type": request.database_type,
                    "supported_types": [t.value for t in supported_types]
                }
            )

        # Get appropriate service
        service = self._services[request.database_type]

        # Log connection attempt
        self.logger.info(
            f"Testing {request.database_type} connection to {request.host}:{request.port}"
        )

        # Test connection
        try:
            # Check if service.test_connection is async (coroutine function)
            if asyncio.iscoroutinefunction(service.test_connection):
                # Direct async call for async drivers (MySQL, Elasticsearch, etc.)
                response = await service.test_connection(request)
            else:
                # Use run_in_threadpool for synchronous drivers
                response = await run_in_threadpool(service.test_connection, request)

            # Log result
            status = "SUCCESS" if response.success else "FAILED"
            self.logger.info(
                f"Connection test {status} for {request.database_type} "
                f"to {request.host}:{request.port} - {response.message}"
            )

            return response

        except Exception as e:
            self.logger.error(
                ERROR_CONNECTION_TEST_FAILED.format(
                    database_type=request.database_type,
                    host=request.host,
                    port=request.port,
                    error=str(e)
                )
            )
            raise

    async def get_tables(
            self,
            request: DatabaseConnectionRequest,
            include_row_counts: bool = True
    ) -> List[str]:
        """
        Get list of tables from a database.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            include_row_counts (bool): If False, skips COUNT(*) queries for performance (saves 5-15s).
    
        Returns:
            List[str]: List of table names or table metadata.
            
        Raises:
            DatabaseUnsupportedException: If database type is not supported.
        """
        service = self.get_service(request.database_type)
        # Pass through include_row_counts if service supports it
        try:
            # Check if method signature includes include_row_counts parameter
            sig = inspect.signature(service.get_tables)
            
            # Check if service.get_tables is async
            if asyncio.iscoroutinefunction(service.get_tables):
                # Direct async call
                if 'include_row_counts' in sig.parameters:
                    return await service.get_tables(request, include_row_counts=include_row_counts)
                else:
                    return await service.get_tables(request)
            else:
                # Synchronous call
                if 'include_row_counts' in sig.parameters:
                    return service.get_tables(request, include_row_counts=include_row_counts)
                else:
                    return service.get_tables(request)
        except Exception:
            # Fallback: try without include_row_counts
            if asyncio.iscoroutinefunction(service.get_tables):
                return await service.get_tables(request)
            else:
                return service.get_tables(request)

    async def get_table_schema(
            self,
            request: DatabaseConnectionRequest,
            table_name: str
    ) -> Dict[str, Any]:
        """
        Get schema information for a specific table.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            table_name (str): Name of the table.
    
        Returns:
            Dict[str, Any]: Schema information dictionary.
            
        Raises:
            DatabaseUnsupportedException: If database type is not supported
        """
        service = self.get_service(request.database_type)
        
        # Check if service.get_table_schema is async
        if asyncio.iscoroutinefunction(service.get_table_schema):
            return await service.get_table_schema(request, table_name)
        else:
            # Use run_in_threadpool for synchronous drivers
            return await run_in_threadpool(service.get_table_schema, request, table_name)

    def get_supported_databases(self) -> List[DatabaseType]:
        """
        Get list of supported database types.
        
        Returns:
            List[DatabaseType]: List of supported database types
        """
        return list(self._services.keys())

    def get_service(self, database_type: DatabaseType) -> BaseDatabaseService:
        """
        Get database service instance for the specified type.
        
        Args:
            database_type (DatabaseType): Database type.
    
        Returns:
            BaseDatabaseService: Database service instance.
            
        Raises:
            DatabaseUnsupportedException: If database type is not supported
        """
        if database_type not in self._services:
            supported_types = list(self._services.keys())
            supported_types_str = ', '.join([t.value for t in supported_types])
            raise DatabaseUnsupportedException(
                ERROR_UNSUPPORTED_DATABASE_TYPE.format(
                    database_type=database_type,
                    supported_types=supported_types_str
                ),
                {
                    "requested_type": database_type,
                    "supported_types": [t.value for t in supported_types]
                }
            )

        return self._services[database_type]

    def is_database_supported(self, database_type: DatabaseType) -> bool:
        """
        Check if a database type is supported.
        
        Args:
            database_type (DatabaseType): Database type to check.
    
        Returns:
            bool: True if supported, False otherwise.
        """
        return database_type in self._services

    def get_connection_info(
            self,
            request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """
        Get connection information for a database request.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
    
        Returns:
            Dict[str, Any]: Dict containing connection information.
        """
        service = self.get_service(request.database_type)

        return {
            "database_type": request.database_type,
            "host": request.host,
            "port": request.port,
            "database": request.database,
            "username": request.username,
            "ssl_enabled": service._determine_ssl_usage(request),
            "is_serverless": service.is_serverless_database(request.host),
            "timeout": request.timeout or service.default_timeout,
            "connection_string": service.create_connection_string(request)
        }

    def get_service_statistics(self) -> Dict[str, Any]:
        """
        Get database service statistics.
        
        Returns:
            Dict[str, Any]: Service statistics
        """
        return {
            "database_services": {
                "supported_types": [db_type.value for db_type in self._services.keys()],
                "service_count": len(self._services)
            }
        }


# Global instance
connection_manager = ConnectionManager()

__all__ = ['ConnectionManager', 'connection_manager']
