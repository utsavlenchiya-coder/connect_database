"""
Functional tests for schema analyzer workflow.

Tests complete end-to-end schema analysis workflows.
Following guidelines: Functional tests written FIRST.
"""

import pytest
from unittest.mock import Mock, AsyncMock
from app.apis.query_generation.services.analysis.schema_analyzer import SchemaAnalyzer
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.mark.functional
class TestSchemaAnalyzerWorkflow:
    """Functional tests for schema analyzer workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_schema_analysis_workflow(self, temp_sqlite_file):
        """Test complete schema analysis workflow."""
        analyzer = SchemaAnalyzer()
        
        # Create SQLite file
        import sqlite3
        conn = sqlite3.connect(temp_sqlite_file)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER)")
        conn.commit()
        conn.close()
        
        # Mock database service
        mock_service = Mock()
        mock_service.get_tables = Mock(return_value=[
            {"name": "users"},
            {"name": "orders"}
        ])
        mock_service.get_table_schema = Mock(return_value=[
            {"column_name": "id", "data_type": "INTEGER", "column_key": "PK", "is_nullable": False},
            {"column_name": "name", "data_type": "TEXT", "is_nullable": True}
        ])
        mock_service.get_table_data = Mock(return_value=([], 0))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Analyze schema
        analysis = await analyzer.analyze_schema(mock_service, request)
        
        # Should return analysis
        assert analysis is not None
        assert "tables" in analysis
        assert "relationships" in analysis
        assert "summary" in analysis
    
    def test_complete_data_type_analysis_workflow(self):
        """Test complete data type analysis workflow."""
        analyzer = SchemaAnalyzer()
        
        # Analyze different data types
        int_analysis = analyzer._analyze_data_type("INTEGER")
        text_analysis = analyzer._analyze_data_type("VARCHAR(255)")
        decimal_analysis = analyzer._analyze_data_type("DECIMAL(10,2)")
        
        # Should analyze correctly
        assert int_analysis["category"] == "integer"
        assert text_analysis["category"] == "text"
        assert decimal_analysis["category"] == "decimal"
    
    def test_complete_constraint_analysis_workflow(self):
        """Test complete constraint analysis workflow."""
        analyzer = SchemaAnalyzer()
        
        schema_data = [
            {"column_name": "id", "column_key": "PK", "is_nullable": False},
            {"column_name": "user_id", "column_key": "FK", "is_nullable": False},
            {"column_name": "email", "column_key": "UNI", "is_nullable": True}
        ]
        
        constraints = analyzer._analyze_constraints(schema_data)
        
        # Should analyze constraints
        assert "primary_keys" in constraints
        assert "foreign_keys" in constraints
        assert "unique_constraints" in constraints

    @pytest.mark.asyncio
    async def test_analyze_schema_error_handling_workflow(self, temp_sqlite_file):
        """Test analyze_schema error handling workflow (covers lines 97-99)."""
        analyzer = SchemaAnalyzer()
        
        # Mock database service that raises exception
        mock_service = Mock()
        mock_service.get_tables = Mock(side_effect=Exception("Database connection failed"))
        
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.SQLITE,
            host=temp_sqlite_file
        )
        
        # Should raise DatabaseConnectionException
        from app.core.exceptions import DatabaseConnectionException
        with pytest.raises(DatabaseConnectionException) as exc_info:
            await analyzer.analyze_schema(mock_service, request)
        
        assert exc_info.value.error_code == "SCHEMA_ANALYSIS_ERROR"

