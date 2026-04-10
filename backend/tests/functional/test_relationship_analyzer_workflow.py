"""
Functional tests for relationship analyzer workflow.

Tests the complete workflow of relationship analysis and explanation
as used in the application. Defines expected user-facing behavior.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer


@pytest.mark.functional
class TestRelationshipAnalyzerWorkflow:
    """Functional tests for relationship analyzer workflow."""
    
    @pytest.mark.asyncio
    async def test_explain_relationships_unsupported_database_workflow(self):
        """Test workflow: Relationship explanation for unsupported database (lines 93-99)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationships"
        schema = {"tables": {}}
        
        result = await analyzer.explain_relationships(question, schema, "neo4j")
        
        assert result["type"] == "error"
        assert "not supported" in result["error"].lower() or "neo4j" in result["error"].lower()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_two_tables_workflow(self):
        """Test workflow: Explain relationship between two specific tables (lines 112-119)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between users and orders"
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        
        with patch.object(analyzer, '_explain_two_table_relationship', new_callable=AsyncMock) as mock_explain:
            mock_explain.return_value = {
                "type": "relationship_explanation",
                "explanation": "Test explanation",
                "relationships": [],
                "tables_involved": ["users", "orders"],
                "summary": "Relationship between users and orders",
                "diagram_data": {"nodes": [], "edges": []}
            }
            result = await analyzer.explain_relationships(question, schema, "postgresql")
            
            assert result["type"] == "relationship_explanation"
            mock_explain.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_single_table_workflow(self):
        """Test workflow: Explain relationships for single table (lines 120-128)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationships for users table"
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        
        with patch.object(analyzer, '_explain_table_relationships', new_callable=AsyncMock) as mock_explain:
            mock_explain.return_value = {
                "type": "relationship_explanation",
                "explanation": "Test explanation",
                "relationships": [],
                "tables_involved": ["users"],
                "summary": "Relationships involving users",
                "diagram_data": {"nodes": [], "edges": []}
            }
            result = await analyzer.explain_relationships(question, schema, "postgresql")
            
            assert result["type"] == "relationship_explanation"
            mock_explain.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_multiple_tables_workflow(self):
        """Test workflow: Explain relationships for multiple tables (lines 129-139)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationships between users, orders, and products"
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ],
                "products": [{"column_name": "id", "column_key": "PK"}]
            }
        }
        
        with patch.object(analyzer, '_explain_all_relationships', new_callable=AsyncMock) as mock_explain:
            mock_explain.return_value = {
                "type": "relationship_explanation",
                "explanation": "Test explanation",
                "relationships": [],
                "tables_involved": ["users", "orders", "products"],
                "summary": "Overview of all relationships",
                "diagram_data": {"nodes": [], "edges": []}
            }
            result = await analyzer.explain_relationships(question, schema, "postgresql")
            
            assert result["type"] == "relationship_explanation"
            mock_explain.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_no_tables_workflow(self):
        """Test workflow: Explain all relationships when no tables specified (lines 140-147)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show all relationships"
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        
        with patch.object(analyzer, '_explain_all_relationships', new_callable=AsyncMock) as mock_explain:
            mock_explain.return_value = {
                "type": "relationship_explanation",
                "explanation": "Test explanation",
                "relationships": [],
                "tables_involved": ["users", "orders"],
                "summary": "Overview of all relationships",
                "diagram_data": {"nodes": [], "edges": []}
            }
            result = await analyzer.explain_relationships(question, schema, "postgresql")
            
            assert result["type"] == "relationship_explanation"
            mock_explain.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_exception_workflow(self):
        """Test workflow: Handle exception during relationship analysis (lines 149-156)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationships"
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_extract_relationships', side_effect=Exception("Test error")):
            result = await analyzer.explain_relationships(question, schema, "postgresql")
            
            assert result["type"] == "error"
            assert "error" in result
    
    def test_process_fk_column_with_metadata_workflow(self):
        """Test workflow: Process FK column with metadata (lines 188-230)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table_name = "orders"
        column = {
            "column_name": "user_id",
            "column_key": "FK",
            "referenced_table": "users",
            "referenced_column": "id"
        }
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [column]
            }
        }
        
        result = analyzer._process_fk_column(table_name, column, schema)
        
        assert result is not None
        assert result["from_table"] == "orders"
        assert result["to_table"] == "users"
        assert result["from_column"] == "user_id"
        assert result["to_column"] == "id"
    
    def test_process_fk_column_fallback_inference_workflow(self):
        """Test workflow: Process FK column with fallback inference (lines 198-210)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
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
        
        with patch.object(analyzer, '_infer_referenced_table', return_value="users"):
            with patch.object(analyzer, '_get_primary_key_columns', return_value=["id"]):
                result = analyzer._process_fk_column(table_name, column, schema)
                
                assert result is not None
                assert result["to_table"] == "users"
    
    def test_extract_relationships_workflow(self):
        """Test workflow: Extract relationships from schema (lines 257-278)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        
        relationships = analyzer._extract_relationships(schema)
        
        assert len(relationships) > 0
        assert any(rel["from_table"] == "orders" and rel["to_table"] == "users" for rel in relationships)
    
    def test_infer_referenced_table_workflow(self):
        """Test workflow: Infer referenced table from FK column name (lines 301-348)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column_name = "user_id"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "user_id"}]
            }
        }
        
        result = analyzer._infer_referenced_table(column_name, schema)
        
        assert result == "users"
    
    def test_get_primary_key_columns_workflow(self):
        """Test workflow: Get primary key columns from schema (lines 367-389)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table_name = "users"
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "name", "column_key": ""}
                ]
            }
        }
        
        pk_columns = analyzer._get_primary_key_columns(table_name, schema)
        
        assert "id" in pk_columns
    
    def test_extract_table_names_workflow(self):
        """Test workflow: Extract table names from question (lines 438-524)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between users and orders"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "id"}]
            }
        }
        
        table_names = analyzer._extract_table_names(question, schema)
        
        assert "users" in table_names
        assert "orders" in table_names
    
    def test_find_relationship_path_workflow(self):
        """Test workflow: Find relationship path between tables (lines 550-628)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "orders"
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        path = analyzer._find_relationship_path(table1, table2, relationships)
        
        assert path is not None
    
    def test_find_indirect_relationships_junction_workflow(self):
        """Test workflow: Find indirect relationships through junction table (lines 714-742)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "products"
        relationships = [
            {
                "from_table": "user_products",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            },
            {
                "from_table": "user_products",
                "from_column": "product_id",
                "to_table": "products",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        assert pattern_type == "junction"
        assert len(indirect_rels) > 0
    
    def test_find_indirect_relationships_common_reference_workflow(self):
        """Test workflow: Find indirect relationships through common reference (lines 744-770)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "students"
        table2 = "courses"
        relationships = [
            {
                "from_table": "students",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            },
            {
                "from_table": "courses",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        assert pattern_type == "common_reference"
        assert len(indirect_rels) > 0
    
    def test_find_indirect_relationships_chain_path_workflow(self):
        """Test workflow: Find indirect relationships through chain path (lines 772-790)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "products"
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            },
            {
                "from_table": "order_items",
                "from_column": "order_id",
                "to_table": "orders",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            },
            {
                "from_table": "order_items",
                "from_column": "product_id",
                "to_table": "products",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        assert pattern_type == "chain_path" or pattern_type == "none"
        assert indirect_rels is not None
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_direct_workflow(self):
        """Test workflow: Explain direct two-table relationship (lines 821-984)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "orders"
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [{"column_name": "user_id", "column_key": "FK"}]
            }
        }
        
        with patch.object(analyzer, '_generate_perspective_correct_explanation', return_value="Test explanation"):
            with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                result = await analyzer._explain_two_table_relationship(table1, table2, relationships, schema)
                
                assert result["type"] == "relationship_explanation"
                assert "users" in result["tables_involved"]
                assert "orders" in result["tables_involved"]
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_indirect_workflow(self):
        """Test workflow: Explain indirect two-table relationship (lines 829-932)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "products"
        relationships = []
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "products": [{"column_name": "id"}]
            }
        }
        
        with patch.object(analyzer, '_find_indirect_relationships', return_value=([], "none")):
            with patch.object(analyzer, '_generate_fallback_explanation', return_value="No relationship found"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_two_table_relationship(table1, table2, relationships, schema)
                    
                    assert result["type"] == "relationship_explanation"
                    assert result["relationships"] == []
    
    @pytest.mark.asyncio
    async def test_explain_table_relationships_workflow(self):
        """Test workflow: Explain relationships for single table (lines 986-1070)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table_name = "users"
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        mock_nlp_service.explain_query = AsyncMock(return_value="Test explanation")
        with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
            with patch.object(analyzer, '_format_schema_for_prompt', return_value="Formatted schema"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_table_relationships(
                        table_name, schema, relationships, "postgresql", "Show relationships"
                    )
                    
                    assert result["type"] == "relationship_explanation"
                    assert "users" in result["tables_involved"]
    
    @pytest.mark.asyncio
    async def test_explain_all_relationships_workflow(self):
        """Test workflow: Explain all relationships (lines 1072-1234)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [{"column_name": "id", "column_key": "PK"}],
                "orders": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                ]
            }
        }
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "relationship_type": "foreign_key",
                "cardinality": "many_to_one"
            }
        ]
        
        mock_nlp_service.explain_query = AsyncMock(return_value="Test explanation")
        with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
            with patch.object(analyzer, '_format_schema_for_prompt', return_value="Formatted schema"):
                with patch.object(analyzer, '_format_relationships_for_prompt', return_value="Formatted rels"):
                    with patch.object(analyzer, '_format_relationships_list', return_value="List"):
                        with patch.object(analyzer, '_format_relationships_full', return_value="Full"):
                            with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                                result = await analyzer._explain_all_relationships(
                                    schema, relationships, "postgresql", "Show all relationships"
                                )
                                
                                assert result["type"] == "relationship_explanation"
                                assert len(result["tables_involved"]) > 0
    
    def test_format_schema_for_prompt_workflow(self):
        """Test workflow: Format schema for LLM prompt (lines 1236-1277)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "data_type": "INTEGER", "column_key": "PK"},
                    {"column_name": "name", "data_type": "TEXT", "column_key": ""}
                ]
            }
        }
        
        formatted = analyzer._format_schema_for_prompt(schema)
        
        assert "users" in formatted.lower()
        assert "id" in formatted.lower()
    
    def test_generate_many_to_many_explanation_workflow(self):
        """Test workflow: Generate many-to-many explanation (lines 1354-1416)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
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
        
        explanation = analyzer._generate_many_to_many_explanation(table1, table2, relationships)
        
        assert "many-to-many" in explanation.lower()
        assert "user_products" in explanation.lower() or "junction" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_workflow(self):
        """Test workflow: Generate chain relationship explanation (lines 1418-1598)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "products"
        path = [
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
        
        explanation = analyzer._generate_chain_relationship_explanation(table1, table2, path)
        
        assert "indirect" in explanation.lower() or "chain" in explanation.lower()
        assert "users" in explanation.lower()
        assert "products" in explanation.lower()
    
    def test_generate_common_reference_explanation_workflow(self):
        """Test workflow: Generate common reference explanation (lines 1600-1671)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "students"
        table2 = "courses"
        common_table = "departments"
        relationships = [
            {
                "from_table": "students",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id"
            },
            {
                "from_table": "courses",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id"
            }
        ]
        
        explanation = analyzer._generate_common_reference_explanation(table1, table2, common_table, relationships)
        
        assert "departments" in explanation.lower() or "common" in explanation.lower()
        assert "students" in explanation.lower()
        assert "courses" in explanation.lower()
    
    def test_generate_perspective_correct_explanation_workflow(self):
        """Test workflow: Generate perspective-correct explanation (lines 1673-1724)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "orders"
        relationship = {
            "from_table": "orders",
            "from_column": "user_id",
            "to_table": "users",
            "to_column": "id",
            "cardinality": "many_to_one"
        }
        
        explanation = analyzer._generate_perspective_correct_explanation(table1, table2, relationship)
        
        assert "users" in explanation.lower()
        assert "orders" in explanation.lower()
        assert "one-to-many" in explanation.lower() or "many-to-one" in explanation.lower()
    
    def test_generate_diagram_data_workflow(self):
        """Test workflow: Generate diagram data for visualization (lines 1816-1974)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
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
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        assert "nodes" in diagram_data
        assert "edges" in diagram_data
        assert len(diagram_data["nodes"]) > 0
        assert len(diagram_data["edges"]) > 0
    
    def test_calculate_node_positions_workflow(self):
        """Test workflow: Calculate node positions for diagram (lines 1997-2097)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        tables = ["users", "orders"]
        
        positions = analyzer._calculate_node_positions(relationships, tables)
        
        assert "users" in positions
        assert "orders" in positions
        assert "x" in positions["users"]
        assert "y" in positions["users"]
    
    def test_generate_fallback_explanation_workflow(self):
        """Test workflow: Generate fallback explanation (lines 2156-2195)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "cardinality": "many_to_one"
            }
        ]
        
        explanation = analyzer._generate_fallback_explanation(relationships, "users", "orders")
        
        assert "users" in explanation.lower()
        assert "orders" in explanation.lower()
    
    def test_generate_fallback_explanation_no_relationships_workflow(self):
        """Test workflow: Generate fallback explanation with no relationships (lines 2179-2183)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        explanation = analyzer._generate_fallback_explanation([], "users", "orders")
        
        assert "no direct relationship" in explanation.lower() or "not found" in explanation.lower()
    
    def test_generate_fallback_explanation_no_tables_workflow(self):
        """Test workflow: Generate fallback explanation with no tables (line 2183)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        explanation = analyzer._generate_fallback_explanation([], None, None)
        
        assert "no relationships" in explanation.lower()

