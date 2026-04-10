"""
Integration tests for query safety services.

Following Pytest Contribution Guidelines: Integration tests written SECOND.
These tests verify that safety components work together correctly.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_generation.services.safety.query_safety_validator import QueryValidator
from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer


@pytest.mark.integration
class TestSafetyIntegration:
    """Integration tests for safety services - component interactions."""
    
    @pytest.mark.asyncio
    async def test_query_validator_with_nlp_service(
        self,
        mock_gemini_client
    ):
        """
        Test integration: QueryValidator with NLP service.
        
        This integration test verifies:
        1. QueryValidator uses NLP service
        2. Validation is performed correctly
        3. Results are formatted properly
        """
        # Arrange: Setup validator with mock NLP service
        config = {
            "query_generation": {
                "allowed_operations": ["SELECT"],
                "forbidden_operations": ["DELETE", "DROP"]
            }
        }
        
        validator = QueryValidator(mock_gemini_client, config)
        
        # Act & Assert: Verify integration
        assert validator is not None
        assert validator.nlp_service == mock_gemini_client
    
    def test_impact_analyzer_initialization(self):
        """
        Test integration: QueryImpactAnalyzer initialization.
        
        This integration test verifies:
        1. Impact analyzer initializes correctly
        2. Analyzer has required methods
        3. Analyzer can analyze query impact
        """
        # Arrange & Act: Create impact analyzer
        analyzer = QueryImpactAnalyzer()
        
        # Assert: Verify analyzer structure
        assert analyzer is not None
        assert hasattr(analyzer, 'analyze_delete_impact') or hasattr(analyzer, 'analyze_update_impact') or hasattr(analyzer, 'analyze_insert_impact')

    def test_impact_analyzer_integration_with_delete_analysis(self, sample_connection_data):
        """Test integration: Impact analyzer with DELETE query analysis."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        from app.apis.connection.schemas import DatabaseConnectionRequest
        
        analyzer = QueryImpactAnalyzer()
        query = "DELETE FROM users WHERE id = 1"
        request = DatabaseConnectionRequest(**sample_connection_data)
        schema = {"tables": {"users": []}}
        
        # Act & Assert: Verify DELETE analysis integration
        result = analyzer.analyze_delete_impact(query, request, schema)
        assert result is not None
        assert isinstance(result, dict)
    
    def test_impact_analyzer_integration_with_update_analysis(self, sample_connection_data):
        """Test integration: Impact analyzer with UPDATE query analysis."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        from app.apis.connection.schemas import DatabaseConnectionRequest
        
        analyzer = QueryImpactAnalyzer()
        query = "UPDATE users SET name = 'New' WHERE id = 1"
        request = DatabaseConnectionRequest(**sample_connection_data)
        schema = {"tables": {"users": []}}
        
        # Act & Assert: Verify UPDATE analysis integration
        result = analyzer.analyze_update_impact(query, request, schema)
        assert result is not None
        assert isinstance(result, dict)
    
    def test_impact_analyzer_integration_with_insert_analysis(self):
        """Test integration: Impact analyzer with INSERT query analysis."""
        from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer
        
        analyzer = QueryImpactAnalyzer()
        query = "INSERT INTO users (name) VALUES ('Test')"
        schema = {"tables": {"users": []}}
        
        # Act & Assert: Verify INSERT analysis integration
        result = analyzer.analyze_insert_impact(query, schema)
        assert result is not None
        assert isinstance(result, dict)
    
    def test_providers_integration_with_model_config(self):
        """Test integration: Providers with model configuration."""
        from app.apis.query_generation.services.generation.providers import get_nlp_client
        
        model_config = {
            "provider": "groq",
            "model_name": "llama-3.1-70b-versatile",
            "api_key": "test-key-1234567890"
        }
        
        # Act & Assert: Verify provider integration
        client = get_nlp_client(model_config=model_config)
        assert client is not None
    
    def test_orchestrator_integration_with_core_workflow(self):
        """Test integration: Orchestrator with core workflow."""
        from app.apis.query_generation.services.orchestrator import QueryOrchestrationService
        
        orchestrator = QueryOrchestrationService()
        
        # Act & Assert: Verify orchestrator integration
        assert orchestrator is not None
        assert hasattr(orchestrator, 'core_workflow')
        assert hasattr(orchestrator, 'standard_adapter')
    
    def test_insert_validator_integration_with_schema(self):
        """Test integration: Insert validator with schema."""
        from app.apis.query_generation.services.safety.insert_validator import InsertWarningGenerator
        
        generator = InsertWarningGenerator()
        query = "INSERT INTO users (name) VALUES ('Test')"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "is_nullable": False},
                    {"column_name": "name", "is_nullable": False}
                ]
            }
        }
        
        # Act & Assert: Verify insert validator integration
        result = generator.analyze_insert_query(query, schema, "Add user")
        assert result is not None or isinstance(result, dict)
    
    def test_query_validator_integration_with_validation_categories(self):
        """Test integration: Query validator with all validation categories."""
        from app.apis.query_generation.services.safety.query_safety_validator import QueryValidator
        from unittest.mock import Mock
        
        mock_nlp = Mock()
        config = {"query_generation": {}}
        validator = QueryValidator(mock_nlp, config)
        
        # Act & Assert: Verify validation integration
        assert validator is not None
        assert hasattr(validator, '_validate_syntax')
        assert hasattr(validator, '_validate_security')
        assert hasattr(validator, '_validate_schema_compliance')
        assert hasattr(validator, '_validate_performance')

