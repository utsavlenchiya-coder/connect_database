"""
Integration tests for schema analyzer service.

Tests integration with database services and schema analysis.
Following guidelines: Integration tests written SECOND.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_generation.services.analysis.schema_analyzer import SchemaAnalyzer
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.integration
class TestSchemaAnalyzerIntegration:
    """Integration tests for schema analyzer service."""
    
    @pytest.mark.asyncio
    async def test_schema_analyzer_integration_with_database_service(self, temp_sqlite_file):
        """Test integration with database service."""
        analyzer = SchemaAnalyzer()
        
        # Mock database service
        mock_service = Mock()
        mock_service.get_tables = Mock(return_value=[{"name": "users"}])
        mock_service.get_table_schema = Mock(return_value=[
            {"column_name": "id", "data_type": "INTEGER", "column_key": "PK"}
        ])
        mock_service.get_table_data = Mock(return_value=([], 0))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Analyze schema (integrates with database service)
        analysis = await analyzer.analyze_schema(mock_service, request)
        
        # Should integrate successfully
        assert analysis is not None
        assert "tables" in analysis
        mock_service.get_tables.assert_called_once()
    
    def test_schema_analyzer_integration_with_column_analysis(self):
        """Test integration with column analysis."""
        analyzer = SchemaAnalyzer()
        
        schema_data = [
            {"column_name": "id", "data_type": "INTEGER", "column_key": "PK", "is_nullable": False}
        ]
        
        # Analyze columns (integrates with analysis methods)
        columns = analyzer._analyze_columns(schema_data)
        
        # Should integrate successfully
        assert isinstance(columns, dict)
        assert "id" in columns

    @pytest.mark.asyncio
    async def test_schema_analyzer_integration_with_table_error_handling(self, temp_sqlite_file):
        """Test integration with table error handling (covers lines 152-154)."""
        analyzer = SchemaAnalyzer()
        
        # Mock database service
        mock_service = Mock()
        mock_service.get_tables = Mock(return_value=[{"name": "users"}])
        mock_service.get_table_schema = Mock(side_effect=Exception("Table schema error"))
        mock_service.get_table_data = Mock(return_value=([], 0))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Analyze schema - should handle table errors gracefully
        analysis = await analyzer.analyze_schema(mock_service, request)
        
        # Should return analysis with error in table data
        assert analysis is not None
        assert "tables" in analysis
        assert "users" in analysis["tables"]
        assert "error" in analysis["tables"]["users"]
    
    @pytest.mark.asyncio
    async def test_schema_analyzer_integration_with_statistics_error(self, temp_sqlite_file):
        """Test integration with statistics error handling (covers lines 424-426)."""
        analyzer = SchemaAnalyzer()
        
        # Mock database service
        mock_service = Mock()
        mock_service.get_tables = Mock(return_value=[{"name": "users"}])
        mock_service.get_table_schema = Mock(return_value=[
            {"column_name": "id", "data_type": "INTEGER", "column_key": "PK", "is_nullable": False}
        ])
        mock_service.get_table_data = Mock(side_effect=Exception("Statistics error"))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Analyze schema - should handle statistics errors gracefully
        analysis = await analyzer.analyze_schema(mock_service, request)
        
        # Should return analysis with error in statistics
        assert analysis is not None
        assert "tables" in analysis
        assert "users" in analysis["tables"]
        assert "statistics" in analysis["tables"]["users"]
        assert "error" in analysis["tables"]["users"]["statistics"]

