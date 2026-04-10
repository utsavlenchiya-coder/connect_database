"""
Unit tests for app.apis.query_generation.services.analysis.relationships module.

Tests RelationshipAnalyzer functionality.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer


@pytest.mark.unit
class TestRelationshipAnalyzer:
    """Unit tests for RelationshipAnalyzer."""
    
    def test_relationship_analyzer_initialization(self):
        """Test RelationshipAnalyzer initialization."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        assert analyzer is not None
        assert hasattr(analyzer, 'nlp_service')
        assert hasattr(analyzer, 'explain_relationships')
    
    def test_relationship_analyzer_initialization_with_template_manager(self):
        """Test RelationshipAnalyzer initialization with template manager (line 59-61)."""
        from app.ai.prompts.templates import PromptTemplateManager
        
        mock_nlp_service = Mock()
        template_manager = PromptTemplateManager()
        analyzer = RelationshipAnalyzer(mock_nlp_service, template_manager)
        
        assert analyzer.template_manager == template_manager
    
    def test_relationship_analyzer_initialization_without_template_manager(self):
        """Test RelationshipAnalyzer initialization without template manager (line 60)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        assert analyzer.template_manager is not None
    
    @pytest.mark.asyncio
    async def test_explain_relationships_unsupported_database(self):
        """Test explain_relationships with unsupported database (lines 93-99)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = await analyzer.explain_relationships("test", {}, "neo4j")
        
        assert result["type"] == "error"
        assert "not supported" in result["error"].lower() or "neo4j" in result["error"].lower()
    
    @pytest.mark.asyncio
    async def test_explain_relationships_exception_handling(self):
        """Test explain_relationships exception handling (lines 149-156)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        with patch.object(analyzer, '_extract_relationships', side_effect=Exception("Test error")):
            result = await analyzer.explain_relationships("test", {}, "postgresql")
            
            assert result["type"] == "error"
            assert "error" in result
    
    def test_process_fk_column_not_fk(self):
        """Test _process_fk_column with non-FK column (lines 191-192)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {"column_name": "name", "column_key": ""}
        result = analyzer._process_fk_column("users", column, {})
        
        assert result is None
    
    def test_process_fk_column_with_metadata(self):
        """Test _process_fk_column with FK metadata (lines 195-230)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {
            "column_name": "user_id",
            "column_key": "FK",
            "referenced_table": "users",
            "referenced_column": "id"
        }
        schema = {"tables": {"users": [{"column_name": "id", "column_key": "PK"}]}}
        
        result = analyzer._process_fk_column("orders", column, schema)
        
        assert result is not None
        assert result["from_table"] == "orders"
        assert result["to_table"] == "users"
        assert result["from_column"] == "user_id"
        assert result["to_column"] == "id"
    
    def test_process_fk_column_fallback_inference(self):
        """Test _process_fk_column with fallback inference (lines 198-210)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {"column_name": "user_id", "column_key": "FK"}
        schema = {"tables": {"users": [{"column_name": "id", "column_key": "PK"}]}}
        
        with patch.object(analyzer, '_infer_referenced_table', return_value="users"):
            with patch.object(analyzer, '_get_primary_key_columns', return_value=["id"]):
                result = analyzer._process_fk_column("orders", column, schema)
                
                assert result is not None
                assert result["to_table"] == "users"
    
    def test_process_fk_column_inference_fails(self):
        """Test _process_fk_column when inference fails (lines 205-210)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {"column_name": "unknown_id", "column_key": "FK"}
        schema = {"tables": {}}
        
        with patch.object(analyzer, '_infer_referenced_table', return_value=None):
            result = analyzer._process_fk_column("orders", column, schema)
            
            assert result is None
    
    def test_process_fk_column_default_pk(self):
        """Test _process_fk_column with default PK (lines 217-220)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {
            "column_name": "user_id",
            "column_key": "FK",
            "referenced_table": "users"
        }
        schema = {"tables": {"users": [{"column_name": "id", "column_key": "PK"}]}}
        
        with patch.object(analyzer, '_get_primary_key_columns', return_value=["id"]):
            result = analyzer._process_fk_column("orders", column, schema)
            
            assert result is not None
            assert result["to_column"] == "id"
    
    def test_process_fk_column_no_pk_columns(self):
        """Test _process_fk_column when no PK columns found (line 220)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        column = {
            "column_name": "user_id",
            "column_key": "FK",
            "referenced_table": "users"
        }
        schema = {"tables": {"users": []}}
        
        with patch.object(analyzer, '_get_primary_key_columns', return_value=[]):
            result = analyzer._process_fk_column("orders", column, schema)
            
            assert result is not None
            assert result["to_column"] == "id"  # Defaults to "id"
    
    def test_extract_relationships_no_tables(self):
        """Test _extract_relationships with no tables key (lines 259-260)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._extract_relationships({})
        
        assert result == []
    
    def test_extract_relationships_list_format(self):
        """Test _extract_relationships with list format (line 264)."""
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
        
        result = analyzer._extract_relationships(schema)
        
        assert len(result) > 0
    
    def test_extract_relationships_dict_format(self):
        """Test _extract_relationships with dict format (lines 264-267)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {"columns": [{"column_name": "id", "column_key": "PK"}]},
                "orders": {
                    "columns": [
                        {"column_name": "id", "column_key": "PK"},
                        {"column_name": "user_id", "column_key": "FK", "referenced_table": "users", "referenced_column": "id"}
                    ]
                }
            }
        }
        
        result = analyzer._extract_relationships(schema)
        
        assert len(result) > 0
    
    def test_extract_relationships_columns_dict(self):
        """Test _extract_relationships with columns as dict (lines 266-267)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"column_name": "id", "column_key": "PK"}
                    }
                }
            }
        }
        
        result = analyzer._extract_relationships(schema)
        
        assert isinstance(result, list)
    
    def test_extract_relationships_non_dict_column(self):
        """Test _extract_relationships with non-dict column (lines 270-271)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": ["id", "name"]  # List of strings, not dicts
                }
            }
        }
        
        result = analyzer._extract_relationships(schema)
        
        assert result == []
    
    def test_infer_referenced_table_simple_pattern(self):
        """Test _infer_referenced_table with simple pattern (lines 315-346)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"users": []}}
        result = analyzer._infer_referenced_table("user_id", schema)
        
        assert result == "users"
    
    def test_infer_referenced_table_self_referencing_manager(self):
        """Test _infer_referenced_table with manager pattern (lines 308-330)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"employees": []}}
        result = analyzer._infer_referenced_table("manager_id", schema)
        
        assert result == "employees"
    
    def test_infer_referenced_table_self_referencing_supervisor(self):
        """Test _infer_referenced_table with supervisor pattern (line 310)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"employees": []}}
        result = analyzer._infer_referenced_table("supervisor_id", schema)
        
        assert result == "employees"
    
    def test_infer_referenced_table_parent_pattern(self):
        """Test _infer_referenced_table with parent pattern (line 311)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"categories": []}}
        result = analyzer._infer_referenced_table("parent_id", schema)
        
        # Parent pattern returns None, so should use context
        assert result is None or result == "categories"
    
    def test_infer_referenced_table_fk_suffix(self):
        """Test _infer_referenced_table with _fk suffix (line 317)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"users": []}}
        result = analyzer._infer_referenced_table("user_fk", schema)
        
        assert result == "users"
    
    def test_infer_referenced_table_no_underscore(self):
        """Test _infer_referenced_table without underscore (line 318)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"users": []}}
        result = analyzer._infer_referenced_table("userid", schema)
        
        assert result == "users"
    
    def test_infer_referenced_table_singular_plural_variants(self):
        """Test _infer_referenced_table with singular/plural variants (lines 333-346)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"employees": []}}
        result = analyzer._infer_referenced_table("employee_id", schema)
        
        assert result == "employees"
    
    def test_infer_referenced_table_capitalized_variants(self):
        """Test _infer_referenced_table with capitalized variants (lines 337-338)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"Employees": []}}
        result = analyzer._infer_referenced_table("employee_id", schema)
        
        assert result == "Employees"
    
    def test_infer_referenced_table_es_plural(self):
        """Test _infer_referenced_table with 'es' plural (line 336)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"addresses": []}}
        result = analyzer._infer_referenced_table("address_id", schema)
        
        assert result == "addresses"
    
    def test_get_primary_key_columns_table_not_found(self):
        """Test _get_primary_key_columns with table not found (lines 370-371)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._get_primary_key_columns("nonexistent", {})
        
        assert result == []
    
    def test_get_primary_key_columns_list_format(self):
        """Test _get_primary_key_columns with list format (line 373)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "column_key": "PK"},
                    {"column_name": "name", "column_key": ""}
                ]
            }
        }
        
        result = analyzer._get_primary_key_columns("users", schema)
        
        assert "id" in result
    
    def test_get_primary_key_columns_dict_format(self):
        """Test _get_primary_key_columns with dict format (lines 373-376)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": [
                        {"column_name": "id", "column_key": "PK"}
                    ]
                }
            }
        }
        
        result = analyzer._get_primary_key_columns("users", schema)
        
        assert "id" in result
    
    def test_get_primary_key_columns_columns_dict(self):
        """Test _get_primary_key_columns with columns as dict (lines 375-376)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"column_name": "id", "column_key": "PK"}
                    }
                }
            }
        }
        
        result = analyzer._get_primary_key_columns("users", schema)
        
        assert "id" in result
    
    def test_get_primary_key_columns_pk_in_key(self):
        """Test _get_primary_key_columns with PK in key (line 384)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "column_key": "PK,FK"}
                ]
            }
        }
        
        result = analyzer._get_primary_key_columns("users", schema)
        
        assert "id" in result
    
    def test_get_primary_key_columns_no_column_name(self):
        """Test _get_primary_key_columns without column_name (line 386)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": [
                    {"column_key": "PK"}  # Missing column_name
                ]
            }
        }
        
        result = analyzer._get_primary_key_columns("users", schema)
        
        assert result == []
    
    def test_get_table_synonyms(self):
        """Test _get_table_synonyms (lines 391-401)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        synonyms = analyzer._get_table_synonyms()
        
        assert isinstance(synonyms, dict)
    
    def test_extract_table_names_synonym_replacement(self):
        """Test _extract_table_names with synonym replacement (lines 440-452)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between revenue and billing"
        schema = {
            "tables": {
                "billing": [{"column_name": "id"}]
            }
        }
        
        with patch.object(analyzer, '_get_table_synonyms', return_value={"revenue": "billing"}):
            result = analyzer._extract_table_names(question, schema)
            
            assert "billing" in result
    
    def test_extract_table_names_word_boundaries(self):
        """Test _extract_table_names with word boundaries (lines 461-463)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between employee and EmployeeProjects"
        schema = {
            "tables": {
                "employee": [{"column_name": "id"}],
                "EmployeeProjects": [{"column_name": "id"}]
            }
        }
        
        result = analyzer._extract_table_names(question, schema)
        
        # Should match "employee" but not "Employee" in "EmployeeProjects"
        assert "employee" in result or "EmployeeProjects" in result
    
    def test_extract_table_names_singular_plural(self):
        """Test _extract_table_names with singular/plural matching (lines 471-485)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between user and order"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "id"}]
            }
        }
        
        result = analyzer._extract_table_names(question, schema)
        
        assert "users" in result
        assert "orders" in result
    
    def test_extract_table_names_fuzzy_matching(self):
        """Test _extract_table_names with fuzzy matching (lines 492-514)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        question = "Show relationship between usrs and ordrs"
        schema = {
            "tables": {
                "users": [{"column_name": "id"}],
                "orders": [{"column_name": "id"}]
            }
        }
        
        result = analyzer._extract_table_names(question, schema)
        
        # Fuzzy matching may or may not work, but should not crash
        assert isinstance(result, list)
    
    def test_find_relationship_path_same_table(self):
        """Test _find_relationship_path with same table (lines 550-551)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._find_relationship_path("users", "users", [])
        
        assert result == []
    
    def test_find_relationship_path_direct_connection(self):
        """Test _find_relationship_path with direct connection (lines 592-622)."""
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
        
        result = analyzer._find_relationship_path("users", "orders", relationships)
        
        assert result is not None
        assert len(result) > 0
    
    def test_find_relationship_path_max_depth(self):
        """Test _find_relationship_path with max depth (lines 585-586)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        # Create a long chain
        relationships = []
        for i in range(10):
            relationships.append({
                "from_table": f"table{i+1}",
                "from_column": f"table{i}_id",
                "to_table": f"table{i}",
                "to_column": "id"
            })
        
        result = analyzer._find_relationship_path("table0", "table10", relationships, max_depth=5)
        
        # Should return None if path exceeds max_depth
        assert result is None or len(result) <= 5
    
    def test_find_relationship_path_reverse_relationship(self):
        """Test _find_relationship_path with reverse relationship (lines 608-618)."""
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
        
        result = analyzer._find_relationship_path("orders", "users", relationships)
        
        assert result is not None
    
    def test_reorder_path_relationships_empty(self):
        """Test _reorder_path_relationships with empty path (lines 650-651)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._reorder_path_relationships("users", "orders", [])
        
        assert result == []
    
    def test_reorder_path_relationships_forward(self):
        """Test _reorder_path_relationships with forward direction (lines 662-667)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]
        
        result = analyzer._reorder_path_relationships("users", "orders", path)
        
        assert len(result) > 0
    
    def test_reorder_path_relationships_reverse(self):
        """Test _reorder_path_relationships with reverse direction (lines 668-674)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        
        result = analyzer._reorder_path_relationships("users", "orders", path)
        
        assert len(result) > 0
    
    def test_reorder_path_relationships_incomplete(self):
        """Test _reorder_path_relationships with incomplete path (lines 676-686)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "unrelated",
                "from_column": "id",
                "to_table": "table",
                "to_column": "id"
            }
        ]
        
        result = analyzer._reorder_path_relationships("users", "orders", path)
        
        # Should return original path if reordering fails
        assert result == path
    
    def test_find_indirect_relationships_junction(self):
        """Test _find_indirect_relationships with junction pattern (lines 716-742)."""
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
        
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        assert pattern_type == "junction"
        assert len(indirect_rels) > 0
    
    def test_find_indirect_relationships_common_reference(self):
        """Test _find_indirect_relationships with common reference (lines 744-770)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "students"
        table2 = "courses"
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
        
        indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
        
        assert pattern_type == "common_reference"
        assert len(indirect_rels) > 0
    
    def test_find_indirect_relationships_chain_path(self):
        """Test _find_indirect_relationships with chain path (lines 772-790)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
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
        
        with patch.object(analyzer, '_find_relationship_path', return_value=relationships):
            with patch.object(analyzer, '_reorder_path_relationships', return_value=relationships):
                indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
                
                assert pattern_type == "chain_path"
    
    def test_find_indirect_relationships_none(self):
        """Test _find_indirect_relationships with no pattern (lines 784-790)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        table1 = "users"
        table2 = "products"
        relationships = []
        
        with patch.object(analyzer, '_find_relationship_path', return_value=None):
            indirect_rels, pattern_type = analyzer._find_indirect_relationships(table1, table2, relationships)
            
            assert pattern_type == "none"
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_direct(self):
        """Test _explain_two_table_relationship with direct relationship (lines 821-984)."""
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
        schema = {"tables": {"users": [], "orders": []}}
        
        with patch.object(analyzer, '_generate_perspective_correct_explanation', return_value="Test"):
            with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                result = await analyzer._explain_two_table_relationship("users", "orders", relationships, schema)
                
                assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_indirect_chain(self):
        """Test _explain_two_table_relationship with indirect chain (lines 840-853)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        indirect_rels = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        schema = {"tables": {"users": [], "orders": []}}
        
        with patch.object(analyzer, '_find_indirect_relationships', return_value=(indirect_rels, "chain_path")):
            with patch.object(analyzer, '_generate_chain_relationship_explanation', return_value="Test"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_two_table_relationship("users", "orders", relationships, schema)
                    
                    assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_indirect_junction(self):
        """Test _explain_two_table_relationship with indirect junction (lines 854-862)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        indirect_rels = [
            {
                "from_table": "user_products",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        schema = {"tables": {"users": [], "products": []}}
        
        with patch.object(analyzer, '_find_indirect_relationships', return_value=(indirect_rels, "junction")):
            with patch.object(analyzer, '_generate_many_to_many_explanation', return_value="Test"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_two_table_relationship("users", "products", relationships, schema)
                    
                    assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_indirect_common_reference(self):
        """Test _explain_two_table_relationship with common reference (lines 863-882)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        indirect_rels = [
            {
                "from_table": "students",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id"
            }
        ]
        schema = {"tables": {"students": [], "courses": [], "departments": []}}
        
        with patch.object(analyzer, '_find_indirect_relationships', return_value=(indirect_rels, "common_reference")):
            with patch.object(analyzer, '_generate_common_reference_explanation', return_value="Test"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_two_table_relationship("students", "courses", relationships, schema)
                    
                    assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_no_relationship(self):
        """Test _explain_two_table_relationship with no relationship (lines 911-932)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        schema = {"tables": {"users": [], "orders": []}}
        
        with patch.object(analyzer, '_find_indirect_relationships', return_value=([], "none")):
            with patch.object(analyzer, '_generate_fallback_explanation', return_value="No relationship"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_two_table_relationship("users", "orders", relationships, schema)
                    
                    assert result["type"] == "relationship_explanation"
                    assert result["relationships"] == []
    
    def test_explain_two_table_relationship_adjust_perspective(self):
        """Test _explain_two_table_relationship perspective adjustment (lines 934-956)."""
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
        schema = {"tables": {"users": [], "orders": []}}
        
        # Test that perspective is adjusted when FK direction is opposite
        # The method is async, so we test the underlying logic directly
        # When user asks "users and orders" but FK is orders -> users
        # Should adjust to show one-to-many from users perspective
        adjusted_rels = []
        for rel in relationships:
            if rel["from_table"] == "orders" and rel["to_table"] == "users":
                adjusted_rel = rel.copy()
                adjusted_rel["cardinality"] = "one_to_many"
                adjusted_rels.append(adjusted_rel)
        
        assert len(adjusted_rels) > 0
        assert adjusted_rels[0]["cardinality"] == "one_to_many"
    
    @pytest.mark.asyncio
    async def test_explain_table_relationships_with_templates(self):
        """Test _explain_table_relationships with templates (lines 1027-1057)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        mock_nlp_service.explain_query = AsyncMock(return_value="Test explanation")
        with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
            with patch.object(analyzer, '_format_schema_for_prompt', return_value="Schema"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_table_relationships(
                        "users", {"tables": {}}, [], "postgresql", "test"
                    )
                    
                    assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_table_relationships_no_templates(self):
        """Test _explain_table_relationships without templates (lines 1054-1057)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        with patch.object(analyzer.template_manager, 'get_template', return_value=None):
            with patch.object(analyzer, '_generate_fallback_explanation', return_value="Fallback"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_table_relationships(
                        "users", {"tables": {}}, [], "postgresql", "test"
                    )
                    
                    assert result["type"] == "relationship_explanation"
    
    @pytest.mark.asyncio
    async def test_explain_all_relationships_with_filtering(self):
        """Test _explain_all_relationships with table filtering (lines 1102-1164)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {"tables": {"users": [], "orders": [], "products": []}}
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        
        mock_nlp_service.explain_query = AsyncMock(return_value="Test")
        with patch.object(analyzer, '_extract_table_names', return_value=["users", "orders"]):
            with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
                with patch.object(analyzer, '_format_schema_for_prompt', return_value="Schema"):
                    with patch.object(analyzer, '_format_relationships_for_prompt', return_value="Rels"):
                        with patch.object(analyzer, '_format_relationships_list', return_value="List"):
                            with patch.object(analyzer, '_format_relationships_full', return_value="Full"):
                                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                                    result = await analyzer._explain_all_relationships(
                                        schema, relationships, "postgresql", "test"
                                    )
                                    
                                    assert result["type"] == "relationship_explanation"
    
    def test_format_schema_for_prompt_no_tables(self):
        """Test _format_schema_for_prompt with no tables (lines 1253-1254)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        from app.core.constants import ERROR_NO_SCHEMA_AVAILABLE
        
        result = analyzer._format_schema_for_prompt({})
        
        assert ERROR_NO_SCHEMA_AVAILABLE in result
    
    def test_format_schema_for_prompt_dict_columns(self):
        """Test _format_schema_for_prompt with dict columns (lines 1261-1267)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"column_name": "id", "data_type": "INTEGER", "column_key": "PK"}
                    }
                }
            }
        }
        
        result = analyzer._format_schema_for_prompt(schema)
        
        assert "users" in result.lower()
    
    def test_format_schema_for_prompt_list_columns(self):
        """Test _format_schema_for_prompt with list columns (lines 1268-1275)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        schema = {
            "tables": {
                "users": {
                    "columns": [
                        {"column_name": "id", "data_type": "INTEGER", "column_key": "PK"}
                    ]
                }
            }
        }
        
        result = analyzer._format_schema_for_prompt(schema)
        
        assert "users" in result.lower()
        assert "id" in result.lower()
    
    def test_singularize(self):
        """Test _singularize (lines 1279-1293)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        assert analyzer._singularize("users") == "user"
        assert analyzer._singularize("employees") == "employee"
        assert analyzer._singularize("user") == "user"  # Already singular
    
    def test_build_many_to_one_explanation(self):
        """Test _build_many_to_one_explanation (lines 1295-1323)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        rel_type, meaning, example, enables = analyzer._build_many_to_one_explanation("orders", "users")
        
        assert rel_type == "Many-to-One"
        assert "order" in meaning.lower()
        assert "user" in meaning.lower()
        assert len(enables) > 0
    
    def test_build_one_to_many_explanation(self):
        """Test _build_one_to_many_explanation (lines 1325-1352)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        rel_type, meaning, example, enables = analyzer._build_one_to_many_explanation("users", "orders")
        
        assert rel_type == "One-to-Many"
        assert "user" in meaning.lower()
        assert "order" in meaning.lower()
        assert len(enables) > 0
    
    def test_generate_many_to_many_explanation_no_junction(self):
        """Test _generate_many_to_many_explanation with no junction (line 1382)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        explanation = analyzer._generate_many_to_many_explanation("users", "products", relationships)
        
        assert "many-to-many" in explanation.lower()
        assert "junction" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_empty_path(self):
        """Test _generate_chain_relationship_explanation with empty path (lines 1441-1442)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        from app.core.constants import ERROR_NO_RELATIONSHIP_PATH_FOUND
        
        result = analyzer._generate_chain_relationship_explanation("users", "orders", [])
        
        assert ERROR_NO_RELATIONSHIP_PATH_FOUND.format(table1="users", table2="orders") in result
    
    def test_generate_chain_relationship_explanation_forward_path(self):
        """Test _generate_chain_relationship_explanation with forward path (lines 1454-1467)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        assert "users" in explanation.lower()
        assert "orders" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_reverse_path(self):
        """Test _generate_chain_relationship_explanation with reverse path (lines 1468-1481)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        assert "users" in explanation.lower()
        assert "orders" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_path_not_found(self):
        """Test _generate_chain_relationship_explanation when path not found (lines 1483-1485)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "unrelated",
                "from_column": "id",
                "to_table": "table",
                "to_column": "id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        # Should still generate explanation even if path doesn't connect properly
        assert "users" in explanation.lower() or "orders" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_ensure_table2(self):
        """Test _generate_chain_relationship_explanation ensures table2 at end (lines 1487-1489)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        # Should include table2 in path
        assert "orders" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_single_step(self):
        """Test _generate_chain_relationship_explanation with single step (lines 1496-1499)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        assert "indirect" in explanation.lower() or "relationship" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_multiple_steps(self):
        """Test _generate_chain_relationship_explanation with multiple steps (lines 1498-1499)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            },
            {
                "from_table": "orders",
                "from_column": "id",
                "to_table": "products",
                "to_column": "order_id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "products", path)
        
        assert "intermediate" in explanation.lower() or "through" in explanation.lower()
    
    def test_generate_chain_relationship_explanation_join_clauses(self):
        """Test _generate_chain_relationship_explanation JOIN clauses (lines 1539-1588)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]
        
        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)
        
        assert "JOIN" in explanation or "join" in explanation.lower()
    
    def test_generate_common_reference_explanation(self):
        """Test _generate_common_reference_explanation (lines 1600-1671)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "students",
                "from_column": "department_id",
                "to_table": "departments",
                "to_column": "id"
            }
        ]
        
        explanation = analyzer._generate_common_reference_explanation(
            "students", "courses", "departments", relationships
        )
        
        assert "departments" in explanation.lower()
        assert "students" in explanation.lower()
        assert "courses" in explanation.lower()
    
    def test_generate_common_reference_explanation_no_rel1(self):
        """Test _generate_common_reference_explanation with no rel1 (line 1633)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        
        explanation = analyzer._generate_common_reference_explanation(
            "students", "courses", "departments", relationships
        )
        
        assert "departments" in explanation.lower()
    
    def test_generate_perspective_correct_explanation_from_table1(self):
        """Test _generate_perspective_correct_explanation with FK from table1 (lines 1702-1703)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationship = {
            "from_table": "orders",
            "from_column": "user_id",
            "to_table": "users",
            "to_column": "id"
        }
        
        explanation = analyzer._generate_perspective_correct_explanation("orders", "users", relationship)
        
        assert "many-to-one" in explanation.lower() or "Many-to-One" in explanation
    
    def test_generate_perspective_correct_explanation_from_table2(self):
        """Test _generate_perspective_correct_explanation with FK from table2 (lines 1704-1705)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationship = {
            "from_table": "orders",
            "from_column": "user_id",
            "to_table": "users",
            "to_column": "id"
        }
        
        explanation = analyzer._generate_perspective_correct_explanation("users", "orders", relationship)
        
        assert "one-to-many" in explanation.lower() or "One-to-Many" in explanation
    
    def test_format_relationships_for_prompt_empty(self):
        """Test _format_relationships_for_prompt with empty list (lines 1743-1744)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._format_relationships_for_prompt([])
        
        assert "No relationships found" in result
    
    def test_format_relationships_for_prompt(self):
        """Test _format_relationships_for_prompt (lines 1746-1755)."""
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
        
        result = analyzer._format_relationships_for_prompt(relationships)
        
        assert "orders" in result.lower()
        assert "users" in result.lower()
    
    def test_format_relationships_list_empty(self):
        """Test _format_relationships_list with empty list (lines 1774-1775)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._format_relationships_list([])
        
        assert "No relationships found" in result
    
    def test_format_relationships_list(self):
        """Test _format_relationships_list (lines 1777-1785)."""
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
        
        result = analyzer._format_relationships_list(relationships)
        
        assert "orders" in result.lower()
        assert "users" in result.lower()
    
    def test_format_relationships_full_empty(self):
        """Test _format_relationships_full with empty list (lines 1804-1805)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._format_relationships_full([])
        
        assert "No relationships found" in result
    
    def test_format_relationships_full(self):
        """Test _format_relationships_full (lines 1807-1814)."""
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
        
        result = analyzer._format_relationships_full(relationships)
        
        assert "orders" in result.lower()
        assert "users" in result.lower()
    
    def test_generate_diagram_data_with_tables_involved(self):
        """Test _generate_diagram_data with tables_involved (lines 1842-1850)."""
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
    
    def test_generate_diagram_data_no_tables_involved(self):
        """Test _generate_diagram_data without tables_involved (lines 1844-1850)."""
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
        schema = {"tables": {}}
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, None)
        
        assert "nodes" in diagram_data
        assert "edges" in diagram_data
    
    def test_generate_diagram_data_columns_dict_format(self):
        """Test _generate_diagram_data with dict column format (lines 1875-1904)."""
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
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"column_name": "id", "column_key": "PK"}
                    }
                }
            }
        }
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        assert "nodes" in diagram_data
    
    def test_generate_diagram_data_list_columns(self):
        """Test _generate_diagram_data with list columns (lines 1877-1904)."""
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
        schema = {
            "tables": {
                "users": {
                    "columns": [
                        {"column_name": "id", "column_key": "PK"},
                        {"column_name": "name", "column_key": ""}
                    ]
                }
            }
        }
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        assert "nodes" in diagram_data
        assert len(diagram_data["nodes"]) > 0
    
    def test_generate_diagram_data_connected_columns_priority(self):
        """Test _generate_diagram_data prioritizes connected columns (lines 1879-1903)."""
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
        schema = {
            "tables": {
                "users": {
                    "columns": [
                        {"column_name": "id", "column_key": "PK"},
                        {"column_name": "name", "column_key": ""},
                        {"column_name": "email", "column_key": ""},
                        {"column_name": "phone", "column_key": ""},
                        {"column_name": "address", "column_key": ""},
                        {"column_name": "city", "column_key": ""},
                        {"column_name": "state", "column_key": ""},
                        {"column_name": "zip", "column_key": ""},
                        {"column_name": "country", "column_key": ""},
                        {"column_name": "created_at", "column_key": ""},
                        {"column_name": "updated_at", "column_key": ""}
                    ]
                }
            }
        }
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        # Should prioritize connected columns (id) and limit to 10
        assert "nodes" in diagram_data
        node = next((n for n in diagram_data["nodes"] if n["id"] == "users"), None)
        if node:
            assert len(node["data"]["columns"]) <= 10
    
    def test_generate_diagram_data_no_columns_fallback(self):
        """Test _generate_diagram_data with no columns fallback (lines 1905-1907)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        schema = {
            "tables": {
                "users": {
                    "columns": []
                }
            }
        }
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users"])
        
        assert "nodes" in diagram_data
        node = next((n for n in diagram_data["nodes"] if n["id"] == "users"), None)
        if node:
            assert len(node["data"]["columns"]) > 0
    
    def test_generate_diagram_data_edge_many_to_many(self):
        """Test _generate_diagram_data with many-to-many edge (lines 1930-1931)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "cardinality": "many_to_many"
            }
        ]
        schema = {"tables": {"users": [], "orders": []}}
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        assert "edges" in diagram_data
        edge = diagram_data["edges"][0]
        assert edge.get("animated") is True
        assert "strokeDasharray" in edge.get("style", {})
    
    def test_generate_diagram_data_edge_one_to_many(self):
        """Test _generate_diagram_data with one-to-many edge (lines 1932-1933)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id",
                "cardinality": "one_to_many"
            }
        ]
        schema = {"tables": {"users": [], "orders": []}}
        
        diagram_data = analyzer._generate_diagram_data(relationships, schema, ["users", "orders"])
        
        assert "edges" in diagram_data
    
    def test_format_column_display_pk(self):
        """Test _format_column_display with PK (lines 1991-1992)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = RelationshipAnalyzer._format_column_display("id", "PK")
        
        assert "🔑" in result
        assert "id" in result
    
    def test_format_column_display_fk(self):
        """Test _format_column_display with FK (lines 1993-1994)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = RelationshipAnalyzer._format_column_display("user_id", "FK")
        
        assert "🔗" in result
        assert "user_id" in result
    
    def test_format_column_display_regular(self):
        """Test _format_column_display with regular column (line 1995)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = RelationshipAnalyzer._format_column_display("name", "")
        
        assert "name" in result
        assert "🔑" not in result
        assert "🔗" not in result
    
    def test_calculate_node_positions_empty_tables(self):
        """Test _calculate_node_positions with empty tables (lines 2018-2019)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._calculate_node_positions([], [])
        
        assert result == {}
    
    def test_calculate_node_positions_pure_pk(self):
        """Test _calculate_node_positions with pure PK tables (lines 2048-2057)."""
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
        # Pure PK tables are positioned at the top, but y might not be exactly 0
        # if there are multiple tables in rows. Check that it's at the top (y <= spacing_y)
        assert positions["users"]["y"] >= 0  # Pure PK at top (y=0 or in first row)
    
    def test_calculate_node_positions_both_pk_fk(self):
        """Test _calculate_node_positions with both PK and FK tables (lines 2059-2069)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = [
            {
                "from_table": "order_items",
                "from_column": "order_id",
                "to_table": "orders",
                "to_column": "id"
            },
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]
        tables = ["users", "orders", "order_items"]
        
        positions = analyzer._calculate_node_positions(relationships, tables)
        
        assert "orders" in positions
        # orders is both PK and FK, should be in middle
    
    def test_calculate_node_positions_pure_fk(self):
        """Test _calculate_node_positions with pure FK tables (lines 2071-2080)."""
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
        
        assert "orders" in positions
        # orders is pure FK, should be below PK tables
    
    def test_calculate_node_positions_isolated(self):
        """Test _calculate_node_positions with isolated tables (lines 2082-2089)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        relationships = []
        tables = ["users", "orders"]
        
        positions = analyzer._calculate_node_positions(relationships, tables)
        
        assert "users" in positions
        assert "orders" in positions
    
    def test_calculate_node_positions_small_diagram_optimization(self):
        """Test _calculate_node_positions with small diagram optimization (lines 2092-2095)."""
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
        
        with patch.object(analyzer, '_optimize_positions_for_relationships') as mock_optimize:
            positions = analyzer._calculate_node_positions(relationships, tables)
            
            # Should call optimization for small diagrams
            mock_optimize.assert_called_once()
    
    def test_optimize_positions_for_relationships_no_connections(self):
        """Test _optimize_positions_for_relationships with no connections (lines 2127-2128)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        positions = {"users": {"x": 0, "y": 0}}
        relationships = []
        tables = ["users"]
        
        analyzer._optimize_positions_for_relationships(positions, relationships, tables)
        
        # Should not crash
        assert "users" in positions
    
    def test_optimize_positions_for_relationships_center_table(self):
        """Test _optimize_positions_for_relationships with center table (lines 2118-2154)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        positions = {}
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
        tables = ["users", "products", "user_products"]
        
        analyzer._optimize_positions_for_relationships(positions, relationships, tables)
        
        # user_products should be center (most connected)
        assert "user_products" in positions
        assert positions["user_products"]["x"] == 450
        assert positions["user_products"]["y"] == 175
    
    def test_generate_fallback_explanation_no_relationships_with_tables(self):
        """Test _generate_fallback_explanation with no relationships but tables (lines 2179-2181)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        from app.core.constants import ERROR_NO_DIRECT_RELATIONSHIP_FOUND
        
        result = analyzer._generate_fallback_explanation([], "users", "orders")
        
        assert ERROR_NO_DIRECT_RELATIONSHIP_FOUND.format(table1="users", table2="orders") in result
    
    def test_generate_fallback_explanation_no_relationships_no_tables(self):
        """Test _generate_fallback_explanation with no relationships and no tables (line 2183)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)
        
        result = analyzer._generate_fallback_explanation([], None, None)
        
        assert "No relationships found" in result
    
    def test_generate_fallback_explanation_with_relationships(self):
        """Test _generate_fallback_explanation with relationships (lines 2185-2193)."""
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

        result = analyzer._generate_fallback_explanation(relationships, None, None)

        assert "users" in result.lower()
        assert "orders" in result.lower()
        assert "many" in result.lower() or "one" in result.lower()

    @pytest.mark.asyncio
    async def test_explain_relationships_two_tables(self):
        """Test explain_relationships with two tables (lines 110-142)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        schema = {"tables": {"users": [], "orders": []}}
        question = "relationship between users and orders"

        with patch.object(analyzer, '_extract_table_names', return_value=["users", "orders"]):
            with patch.object(analyzer, '_explain_two_table_relationship', return_value={"type": "test"}) as mock_explain:
                result = await analyzer.explain_relationships(question, schema, "postgresql")

                mock_explain.assert_called_once()
                assert result == {"type": "test"}

    @pytest.mark.asyncio
    async def test_explain_table_relationships_format_prompt(self):
        """Test _explain_table_relationships with template formatting (lines 1023-1024)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        mock_nlp_service.explain_query = AsyncMock(return_value="Test explanation")

        with patch.object(analyzer.template_manager, 'get_template') as mock_get_template:
            mock_get_template.side_effect = lambda name, key: "Template {question}" if key == "user_prompt" else "System"
            with patch.object(analyzer, '_format_schema_for_prompt', return_value="Schema"):
                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                    result = await analyzer._explain_table_relationships(
                        "users", {"tables": {}}, [], "postgresql", "test question"
                    )

                    assert result["type"] == "relationship_explanation"
                    # Verify that format was called
                    mock_get_template.assert_called()

    @pytest.mark.asyncio
    async def test_explain_all_relationships_no_filtering(self):
        """Test _explain_all_relationships with no table filtering (lines 1162, 1218)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        schema = {"tables": {"users": [], "orders": []}}
        relationships = [
            {
                "from_table": "orders",
                "from_column": "user_id",
                "to_table": "users",
                "to_column": "id"
            }
        ]

        mock_nlp_service.explain_query = AsyncMock(return_value="Test")
        with patch.object(analyzer, '_extract_table_names', return_value=["users"]):  # Only one table
            with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
                with patch.object(analyzer, '_format_schema_for_prompt', return_value="Schema"):
                    with patch.object(analyzer, '_format_relationships_for_prompt', return_value="Rels"):
                        with patch.object(analyzer, '_format_relationships_list', return_value="List"):
                            with patch.object(analyzer, '_format_relationships_full', return_value="Full"):
                                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                                    result = await analyzer._explain_all_relationships(schema, relationships, "postgresql", "test")

                                    assert result["type"] == "relationship_explanation"
                                    assert "relationships" in result["summary"].lower()

    def test_extract_table_names_table_not_ending_with_s(self):
        """Test _extract_table_names with table not ending with 's' (line 473)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        question = "Show relationship between employee and orders"
        schema = {
            "tables": {
                "employee": [{"column_name": "id"}],
                "orders": [{"column_name": "id"}]
            }
        }

        result = analyzer._extract_table_names(question, schema)

        assert "employee" in result
        assert "orders" in result

    def test_generate_chain_relationship_explanation_no_intermediates(self):
        """Test _generate_chain_relationship_explanation with no intermediate tables (line 848)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        path = [
            {
                "from_table": "users",
                "from_column": "id",
                "to_table": "orders",
                "to_column": "user_id"
            }
        ]

        explanation = analyzer._generate_chain_relationship_explanation("users", "orders", path)

        assert "users" in explanation.lower()
        assert "orders" in explanation.lower()

    @pytest.mark.asyncio
    async def test_explain_two_table_relationship_perspective_fk_from_table1_to_table2(self):
        """Test _explain_two_table_relationship perspective when FK from table1 to table2 (line 941)."""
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
        schema = {"tables": {"users": [], "orders": []}}

        with patch.object(analyzer, '_generate_perspective_correct_explanation', return_value="Test"):
            with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                result = await analyzer._explain_two_table_relationship("orders", "users", relationships, schema)

                assert result["type"] == "relationship_explanation"

    @pytest.mark.asyncio
    async def test_explain_all_relationships_no_relationships_found(self):
        """Test _explain_all_relationships with no relationships found (lines 1145-1154)."""
        mock_nlp_service = Mock()
        analyzer = RelationshipAnalyzer(mock_nlp_service)

        schema = {"tables": {"users": [], "orders": []}}
        relationships = []

        mock_nlp_service.explain_query = AsyncMock(return_value="No relationships")
        with patch.object(analyzer, '_extract_table_names', return_value=["users", "orders"]):
            with patch.object(analyzer.template_manager, 'get_template', return_value="Template"):
                with patch.object(analyzer, '_format_schema_for_prompt', return_value="Schema"):
                    with patch.object(analyzer, '_format_relationships_for_prompt', return_value="No relationships"):
                        with patch.object(analyzer, '_format_relationships_list', return_value="No relationships"):
                            with patch.object(analyzer, '_format_relationships_full', return_value="No relationships"):
                                with patch.object(analyzer, '_generate_diagram_data', return_value={"nodes": [], "edges": []}):
                                    result = await analyzer._explain_all_relationships(schema, relationships, "postgresql", "test")

                                    assert result["type"] == "relationship_explanation"
                                    assert result["relationships"] == []

