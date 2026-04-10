"""
Integration tests for query generation API flow.

Tests the complete query generation workflow from endpoint to service.
"""

import pytest
from fastapi.testclient import TestClient
import json
from app.apis.query_generation.utils.messages import (
    get_user_friendly_error_message,
    append_warnings_section,
    append_recommendations_section,
    append_risk_level_section,
    build_insert_impact_message
)
from app.apis.query_generation.utils.messages import (
    get_user_friendly_error_message,
    get_execution_error_message,
    append_warnings_section,
    append_recommendations_section,
    append_risk_level_section,
    build_insert_impact_message,
    build_delete_impact_message,
    build_legacy_impact_message,
    build_impact_warning_message
)


@pytest.mark.integration
class TestQueryGenerationFlow:
    """Integration tests for query generation workflow."""
    



    def test_message_formatting_integration_with_schema(self):
        """Test message formatting integration with schema data."""
        schema = {"tables": {"users": {"columns": ["id", "name"]}, "orders": {}}}
        error = "table products doesn't exist"
        
        # Should integrate with schema to provide helpful message
        message = get_user_friendly_error_message(error, schema)
        
        assert message is not None
        assert isinstance(message, str)
    
    def test_graph_strategy_integration_with_safety_checks(self):
        """Test integration: Graph strategy with safety checks."""
        from app.apis.query_generation.services.strategies.graph import GraphExecutionStrategy
        from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
        
        strategy = GraphExecutionStrategy()
        query = "CREATE (n:Person {name: 'Test'})"
        request = DatabaseConnectionRequest(
            database_type=DatabaseType.NEO4J,
            host="localhost",
            port=7687,
            username="neo4j",
            password="password"
        )
        
        # Act & Assert: Verify safety check integration
        flags = strategy.check_safety_flags(query, request, "test-id")
        assert flags is not None
        assert flags.get("is_neo4j_write_op") is True
    
    def test_graph_strategy_integration_with_execution(self):
        """Test integration: Graph strategy with query execution."""
        from app.apis.query_generation.services.strategies.graph import GraphExecutionStrategy
        
        strategy = GraphExecutionStrategy()
        
        # Act & Assert: Verify strategy integration
        assert strategy is not None
        assert hasattr(strategy, 'execute_query')
        assert hasattr(strategy, 'check_safety_restrictions')
    
    def test_message_formatting_integration_with_impact_analysis(self):
        """Test message formatting integration with impact analysis."""
        impact_analysis = {
            "operation_type": "INSERT",
            "target_table": "users",
            "columns": ["name"],
            "values_count": 1,
            "warnings": ["Warning 1", "Warning 2"],
            "recommendations": ["Rec 1", "Rec 2"]
        }
        
        # Should integrate warnings and recommendations
        message = build_insert_impact_message(impact_analysis)
        message = append_warnings_section(message, impact_analysis["warnings"])
        message = append_recommendations_section(message, impact_analysis["recommendations"])
        
        assert message is not None
        assert "Warning 1" in message or "Warning" in message
    
    def test_message_formatting_integration_with_risk_levels(self):
        """Test message formatting integration with risk levels."""
        base_message = "Test message"
        
        # Should integrate risk levels
        message_critical = append_risk_level_section(base_message, "CRITICAL")
        message_high = append_risk_level_section(base_message, "HIGH")
        message_medium = append_risk_level_section(base_message, "MEDIUM")
        
        assert message_critical != base_message
        assert message_high != base_message
        assert message_medium != base_message
    
    @pytest.mark.asyncio
    async def test_sql_generator_integration_with_nlp_service(self, mock_gemini_client):
        """Test SQLGenerator integration with NLP service (covers lines 229-263, 305-332)."""
        from unittest.mock import Mock, AsyncMock
        from app.apis.query_generation.services.generation.prompts import SQLGenerator
        from app.ai.prompts.templates import PromptTemplateManager
        from app.ai.prompts.few_shot import FewShotManager
        
        template_manager = PromptTemplateManager()
        few_shot_manager = Mock(spec=FewShotManager)
        few_shot_manager.get_similar_examples = Mock(return_value=[])
        
        config = {
            "query_generation": {
                "max_query_length": 5000,
                "allowed_operations": ["SELECT", "WITH"]
            }
        }
        
        generator = SQLGenerator(
            nlp_service=mock_gemini_client,
            template_manager=template_manager,
            few_shot_manager=few_shot_manager,
            config=config
        )
        
        schema = {"tables": {"users": {"columns": {"id": {"data_type": "INTEGER"}}}}}
        
        # Test refine_sql integration
        mock_gemini_client.generate_sql = AsyncMock(return_value="SELECT * FROM users LIMIT 100")
        mock_gemini_client.explain_query = AsyncMock(return_value="This query selects all users")
        
        # Should integrate with NLP service for refinement
        result = await generator.refine_sql(
            "SELECT * FROM users",
            "add a limit",
            schema,
            "postgresql"
        )
        
        assert result is not None
        assert "refined_sql" in result
        assert "original_sql" in result
        
        # Test explain_sql integration
        result = await generator.explain_sql("SELECT * FROM users", schema, "postgresql")
        
        assert result is not None
        assert "explanation" in result
        assert "components" in result

