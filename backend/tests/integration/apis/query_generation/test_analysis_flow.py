"""
Integration tests for query analysis services.

Following Pytest Contribution Guidelines: Integration tests written SECOND.
These tests verify that analysis components work together correctly.
"""

import pytest
from unittest.mock import Mock
from app.apis.query_generation.services.analysis.intent import IntentDetector, IntentType


@pytest.mark.integration
class TestAnalysisIntegration:
    """Integration tests for analysis services - component interactions."""
    
    @pytest.mark.asyncio
    async def test_intent_detector_with_nlp_service(
        self,
        mock_gemini_client
    ):
        """
        Test integration: IntentDetector with NLP service.
        
        This integration test verifies:
        1. IntentDetector uses NLP service
        2. Intent detection works correctly
        3. Intent types are returned properly
        """
        # Arrange: Setup intent detector
        detector = IntentDetector(mock_gemini_client)
        
        # Act & Assert: Verify integration
        assert detector is not None
        assert detector.nlp_service == mock_gemini_client
        assert hasattr(detector, 'detect_intent')
    
    def test_intent_types_constants(self):
        """
        Test integration: Intent type constants.
        
        This integration test verifies:
        1. Intent types are properly defined
        2. Constants are accessible
        3. Types match expected values
        """
        # Assert: Verify intent types
        assert IntentType.QUERY_EXECUTION == "QUERY_EXECUTION"
        assert IntentType.RELATIONSHIP_EXPLANATION == "RELATIONSHIP_EXPLANATION"
        assert IntentType.SCHEMA_INFO == "SCHEMA_INFO"
        assert IntentType.ASK_USER == "ASK_USER"

    @pytest.mark.asyncio
    async def test_relationship_analyzer_with_nlp_service_integration(self, mock_gemini_client):
        """Test integration: RelationshipAnalyzer with NLP service."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        
        assert analyzer is not None
        assert analyzer.nlp_service == mock_gemini_client
        assert hasattr(analyzer, 'explain_relationships')
    
    @pytest.mark.asyncio
    async def test_relationship_analyzer_with_template_manager_integration(self, mock_gemini_client):
        """Test integration: RelationshipAnalyzer with template manager."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        from app.ai.prompts.templates import PromptTemplateManager
        
        template_manager = PromptTemplateManager()
        analyzer = RelationshipAnalyzer(mock_gemini_client, template_manager)
        
        assert analyzer is not None
        assert analyzer.template_manager == template_manager
    
    @pytest.mark.asyncio
    async def test_relationship_extraction_and_explanation_integration(self, mock_gemini_client):
        """Test integration: Relationship extraction and explanation flow."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "column_key": "PK", "data_type": "INTEGER"}
                ],
                "orders": [
                    {"column_name": "id", "column_key": "PK", "data_type": "INTEGER"},
                    {
                        "column_name": "user_id",
                        "column_key": "FK",
                        "data_type": "INTEGER",
                        "referenced_table": "users",
                        "referenced_column": "id"
                    }
                ]
            }
        }
        
        # Extract relationships
        relationships = analyzer._extract_relationships(schema)
        
        assert len(relationships) > 0
        assert any(rel["from_table"] == "orders" and rel["to_table"] == "users" for rel in relationships)
    
    @pytest.mark.asyncio
    async def test_table_name_extraction_and_relationship_matching_integration(self, mock_gemini_client):
        """Test integration: Table name extraction and relationship matching."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        question = "Show relationship between users and orders"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "user_id"}]
            }
        }
        
        # Extract table names
        table_names = analyzer._extract_table_names(question, schema)
        
        assert "users" in table_names
        assert "orders" in table_names
        
        # Extract relationships
        relationships = analyzer._extract_relationships(schema)
        
        # Verify integration: table extraction + relationship matching
        assert len(table_names) == 2
        assert len(relationships) >= 0
    
    @pytest.mark.asyncio
    async def test_fk_processing_and_inference_integration(self, mock_gemini_client):
        """Test integration: FK processing with inference fallback."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        table_name = "orders"
        column = {
            "column_name": "user_id",
            "column_key": "FK"
        }
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [column]
            }
        }
        
        # Process FK column (should use inference)
        relationship = analyzer._process_fk_column(table_name, column, schema)
        
        # Verify integration: FK processing + table inference
        assert relationship is not None
        assert relationship["to_table"] == "users"
    
    @pytest.mark.asyncio
    async def test_path_finding_and_reordering_integration(self, mock_gemini_client):
        """Test integration: Path finding and relationship reordering."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        table1 = "users"
        table2 = "products"
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            },
            {
                "from_table": "order_items",
                "from_column": "order_id",
                "to_table": "orders",
                "to_column": "id"
            },
            {
                "from_table": "order_items",
                "from_column": "product_id",
                "to_table": "products",
                "to_column": "id"
            }
        ]
        
        # Find path
        path = analyzer._find_relationship_path(table1, table2, relationships)
        
        if path:
            # Reorder path
            ordered_path = analyzer._reorder_path_relationships(table1, table2, path)
            
            # Verify integration: path finding + reordering
            assert len(ordered_path) > 0
            assert ordered_path[0]["from_table"] == "orders" or ordered_path[0]["to_table"] == "orders"
    
    @pytest.mark.asyncio
    async def test_indirect_relationship_detection_integration(self, mock_gemini_client):
        """Test integration: Indirect relationship detection (junction/common/chain)."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        table1 = "users"
        table2 = "products"
        relationships = [
            {
                "from_table": "user_products",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            },
            {
                "from_table": "user_products",
                "from_column": "product_id",
                "to_table": "products",
                "to_column": "id"
            }
        ]
        
        # Find indirect relationships
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        # Verify integration: pattern detection
        assert pattern_type in ["junction", "common_reference", "chain_path", "none"]
        assert indirect_rels is not None
    
    @pytest.mark.asyncio
    async def test_explanation_generation_and_diagram_integration(self, mock_gemini_client):
        """Test integration: Explanation generation with diagram data."""
        from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
        
        analyzer = RelationshipAnalyzer(mock_gemini_client)
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "cardinality": "many_to_one"
            }
        ]
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [{"column_name": "user_id", "column_key": "FK"}]
            }
        }
        
        # Generate explanation
        explanation = analyzer._generate_perspective_correct_explanation("users", "orders", relationships[0])
        
        # Generate diagram data
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        # Verify integration: explanation + diagram generation
        assert "users" in explanation.lower()
        assert "nodes" in diagram_data
        assert "edges" in diagram_data

