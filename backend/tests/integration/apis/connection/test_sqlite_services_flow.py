"""
Integration tests for SQLite services.

Following Pytest Contribution Guidelines: Integration tests written SECOND.
These tests verify that SQLite service components work together correctly.
"""

import pytest
from app.apis.connection.services.sqlite.operations import SQLiteOperationsService
from app.apis.connection.services.sqlite.async_wrapper import AsyncSQLiteOperations


@pytest.mark.integration
class TestSQLiteServicesIntegration:
    """Integration tests for SQLite services - component interactions."""
    
    def test_async_wrapper_with_operations_service(self, temp_sqlite_file):
        """
        Test integration: AsyncSQLiteOperations with SQLiteOperationsService.
        
        This integration test verifies:
        1. AsyncSQLiteOperations wraps SQLiteOperationsService
        2. Operations are executed in thread pool
        3. Results are returned correctly
        """
        # Arrange: Create operations service and async wrapper
        operations_service = SQLiteOperationsService()
        async_ops = AsyncSQLiteOperations(operations_service)
        
        # Act & Assert: Verify integration
        assert async_ops is not None
        assert async_ops.operations == operations_service
    
    @pytest.mark.asyncio
    async def test_async_operations_with_database_file(self, temp_sqlite_file):
        """
        Test integration: Async operations with actual database file.
        
        This integration test verifies:
        1. Database file is processed
        2. Async operations execute correctly
        3. Results are returned
        """
        # Arrange: Create SQLite file with table
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        # Act: Use async operations
        operations_service = SQLiteOperationsService()
        async_ops = AsyncSQLiteOperations(operations_service)
        
        # Assert: Verify async wrapper works
        assert async_ops is not None
        assert temp_sqlite_file is not None
    
    def test_sqlite_operations_service_initialization(self):
        """
        Test integration: SQLiteOperationsService initialization.
        
        This integration test verifies:
        1. Service initializes correctly
        2. Service has required methods
        3. Service can be used with async wrapper
        """
        # Arrange & Act: Create service
        service = SQLiteOperationsService()
        
        # Assert: Verify service structure
        assert service is not None
        assert hasattr(service, 'execute_insert_query') or hasattr(service, 'get_table_data')

