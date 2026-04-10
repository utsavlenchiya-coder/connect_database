"""
Integration tests for response builder flow.

Tests integration between response builder, schema fetching,
and database connections.
"""

import pytest
from app.apis.query_generation.services.execution.response import ResponseBuilder
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
class TestResponseBuilderFlow:
    """Integration tests for response builder."""
    
    @pytest.mark.asyncio
    async def test_response_builder_with_schema_cache(self, temp_sqlite_file):
        """Test response builder integration with schema cache."""
        builder = ResponseBuilder()
        
        # Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE test (id INTEGER)")
        conn.commit()
        conn.close()
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Test with cache enabled
        schema = await builder.fetch_database_schema(request, use_cache=True)
        
        assert schema is not None
        assert builder is not None

