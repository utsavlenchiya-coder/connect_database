"""
Unit tests for app.ai.llm.formatters module.

Tests schema formatter functionality.
"""

import pytest
from unittest.mock import patch
from app.ai.llm.formatters import SchemaFormatter


@pytest.mark.unit
class TestSchemaFormatter:
    """Unit tests for SchemaFormatter."""
    
    def test_schema_formatter_initialization(self):
        """Test SchemaFormatter initialization."""
        formatter = SchemaFormatter()
        
        assert formatter is not None
    
    def test_format_schema_basic(self):
        """Test basic schema formatting."""
        formatter = SchemaFormatter()
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "id": {"data_type": "INTEGER"},
                        "name": {"data_type": "TEXT"}
                    }
                }
            }
        }
        
        # Should format schema
        formatted = formatter.format_schema("postgresql", schema)
        
        assert formatted is not None
        assert isinstance(formatted, str)
    
    def test_format_schema_empty(self):
        """Test formatting empty schema."""
        formatter = SchemaFormatter()
        
        schema = {"tables": {}}
        
        formatted = formatter.format_schema("postgresql", schema)
        
        # Should handle empty schema
        assert formatted is not None
    
    def test_format_schema_neo4j(self):
        """Test Neo4j schema formatting."""
        formatter = SchemaFormatter()
        
        schema = {
            "nodes": {
                "User": {
                    "columns": [
                        {"column_name": "name", "data_type": "string"},
                        {"column_name": "age", "data_type": "int"}
                    ]
                }
            },
            "relationships": {
                "FOLLOWS": {
                    "pattern": "(User)-[:FOLLOWS]->(User)",
                    "description": "User follows another user"
                }
            }
        }
        
        formatted = formatter.format_schema("neo4j", schema)
        
        assert "User" in formatted
        assert "FOLLOWS" in formatted
        assert "Node Label" in formatted or "node" in formatted.lower()
        assert "Relationship Type" in formatted or "relationship" in formatted.lower()
    
    def test_format_sql_schema_with_tables(self):
        """Test SQL schema formatting with tables."""
        formatter = SchemaFormatter()
        
        schema = {
            "tables": {
                "users": [
                    {"column_name": "id", "data_type": "integer"},
                    {"column_name": "name", "data_type": "varchar"}
                ],
                "orders": [
                    {"column_name": "id", "data_type": "integer"},
                    {"column_name": "user_id", "data_type": "integer"}
                ]
            }
        }
        
        formatted = formatter.format_sql_schema(schema)
        
        assert "users" in formatted
        assert "orders" in formatted
        assert "id" in formatted
        assert "name" in formatted
    
    def test_format_sql_schema_no_tables(self):
        """Test SQL schema formatting without tables key."""
        formatter = SchemaFormatter()
        
        schema = {}
        
        formatted = formatter.format_sql_schema(schema)
        
        assert "No schema" in formatted or "schema" in formatted.lower()
    
    def test_format_neo4j_schema(self):
        """Test Neo4j schema formatting."""
        formatter = SchemaFormatter()
        
        schema = {
            "nodes": {
                "User": {
                    "columns": [
                        {"column_name": "name", "data_type": "string"}
                    ]
                }
            },
            "relationships": {
                "FOLLOWS": {
                    "pattern": "(User)-[:FOLLOWS]->(User)",
                    "description": "User follows another user"
                }
            }
        }
        
        formatted = formatter.format_neo4j_schema(schema)
        
        assert "User" in formatted
        assert "FOLLOWS" in formatted
    
    def test_format_neo4j_nodes_with_columns(self):
        """Test formatting Neo4j nodes with columns."""
        formatter = SchemaFormatter()
        
        nodes = {
            "User": {
                "columns": [
                    {"column_name": "name", "data_type": "string"},
                    {"column_name": "age", "data_type": "int"}
                ]
            }
        }
        
        formatted = formatter._format_neo4j_nodes(nodes)
        
        assert "User" in formatted
        assert "name" in formatted
        assert "age" in formatted
        assert "Properties:" in formatted
    
    def test_format_neo4j_nodes_no_columns(self):
        """Test formatting Neo4j nodes without columns."""
        formatter = SchemaFormatter()
        
        nodes = {
            "User": {
                "columns": []
            }
        }
        
        formatted = formatter._format_neo4j_nodes(nodes)
        
        assert "User" in formatted
        assert "No properties" in formatted or "properties" in formatted.lower()
    
    def test_format_neo4j_nodes_no_columns_key(self):
        """Test formatting Neo4j nodes without columns key."""
        formatter = SchemaFormatter()
        
        nodes = {
            "User": {}
        }
        
        formatted = formatter._format_neo4j_nodes(nodes)
        
        assert "User" in formatted
        assert "No properties" in formatted or "properties" in formatted.lower()
    
    def test_format_neo4j_nodes_not_dict(self):
        """Test formatting Neo4j nodes when label_info is not a dict."""
        formatter = SchemaFormatter()
        
        nodes = {
            "User": "not a dict"
        }
        
        formatted = formatter._format_neo4j_nodes(nodes)
        
        assert "User" in formatted
        assert "No properties" in formatted or "properties" in formatted.lower()
    
    def test_format_neo4j_relationships_with_pattern(self):
        """Test formatting Neo4j relationships with pattern."""
        formatter = SchemaFormatter()
        
        relationships = {
            "FOLLOWS": {
                "pattern": "(User)-[:FOLLOWS]->(User)",
                "description": "User follows another user",
                "source_label": "User",
                "target_label": "User"
            }
        }
        
        formatted = formatter._format_neo4j_relationships(relationships)
        
        assert "FOLLOWS" in formatted
        assert "Pattern:" in formatted
        assert "Description:" in formatted
        assert "Direction:" in formatted
        assert "User" in formatted
    
    def test_format_neo4j_relationships_with_description_only(self):
        """Test formatting Neo4j relationships with description only."""
        formatter = SchemaFormatter()
        
        relationships = {
            "FOLLOWS": {
                "description": "User follows another user"
            }
        }
        
        formatted = formatter._format_neo4j_relationships(relationships)
        
        assert "FOLLOWS" in formatted
        assert "Description:" in formatted
        assert "Pattern:" not in formatted
    
    def test_format_neo4j_relationships_no_description(self):
        """Test formatting Neo4j relationships without description."""
        formatter = SchemaFormatter()
        
        relationships = {
            "FOLLOWS": {}
        }
        
        formatted = formatter._format_neo4j_relationships(relationships)
        
        assert "FOLLOWS" in formatted
        assert "No description" in formatted or "description" in formatted.lower()
    
    def test_format_neo4j_relationships_not_dict(self):
        """Test formatting Neo4j relationships when rel_info is not a dict."""
        formatter = SchemaFormatter()
        
        relationships = {
            "FOLLOWS": "not a dict"
        }
        
        formatted = formatter._format_neo4j_relationships(relationships)
        
        assert "FOLLOWS" in formatted
        assert "No description" in formatted or "description" in formatted.lower()
    
    def test_format_elasticsearch_schema(self):
        """Test Elasticsearch schema formatting."""
        formatter = SchemaFormatter()
        
        schema = {
            "tables": {
                "users": {
                    "columns": {
                        "name": {"data_type": "text"},
                        "age": {"data_type": "integer"}
                    }
                }
            }
        }
        
        with patch('app.ai.llm.formatters.format_elasticsearch_index_info') as mock_format:
            mock_format.return_value = "Formatted Elasticsearch schema"
            
            formatted = formatter.format_elasticsearch_schema(schema)
            
            assert formatted == "Formatted Elasticsearch schema"
            mock_format.assert_called_once()
    
    def test_format_elasticsearch_schema_no_tables(self):
        """Test Elasticsearch schema formatting without tables."""
        formatter = SchemaFormatter()
        
        schema = {}
        
        formatted = formatter.format_elasticsearch_schema(schema)
        
        assert "No Elasticsearch schema" in formatted or "schema" in formatted.lower()
    
    def test_extract_table_columns_from_list(self):
        """Test extracting columns from list format."""
        formatter = SchemaFormatter()
        
        table_info = [
            {"column_name": "id", "data_type": "integer"},
            {"column_name": "name", "data_type": "varchar"}
        ]
        
        columns = formatter._extract_columns_from_list(table_info)
        
        assert len(columns) == 2
        assert "id (integer)" in columns
        assert "name (varchar)" in columns
    
    def test_extract_table_columns_from_dict(self):
        """Test extracting columns from dict format."""
        formatter = SchemaFormatter()
        
        table_info = {
            "columns": {
                "id": {"data_type": "integer"},
                "name": {"data_type": "varchar"}
            }
        }
        
        columns = formatter._extract_columns_from_dict(table_info)
        
        assert len(columns) == 2
        assert "id (integer)" in columns
        assert "name (varchar)" in columns
    
    def test_extract_table_columns_from_dict_no_columns_key(self):
        """Test extracting columns from dict without columns key."""
        formatter = SchemaFormatter()
        
        table_info = {
            "id": "integer",
            "name": "varchar"
        }
        
        columns = formatter._extract_columns_from_dict(table_info)
        
        assert len(columns) == 2
        assert "id" in columns
        assert "name" in columns
    
    def test_extract_table_columns_from_dict_with_type_string(self):
        """Test extracting columns from dict with type as string."""
        formatter = SchemaFormatter()
        
        table_info = {
            "columns": {
                "id": "integer",
                "name": "varchar"
            }
        }
        
        columns = formatter._extract_columns_from_dict(table_info)
        
        assert len(columns) == 2
        assert "id (unknown)" in columns or "id" in columns[0]
        assert "name (unknown)" in columns or "name" in columns[1]
    
    def test_extract_table_columns_unsupported_format(self):
        """Test extracting columns from unsupported format."""
        formatter = SchemaFormatter()
        
        table_info = "unsupported format"
        
        columns = formatter._extract_table_columns(table_info)
        
        assert columns == []
    
    def test_extract_table_columns_from_list_format(self):
        """Test _extract_table_columns with list format."""
        formatter = SchemaFormatter()
        
        table_info = [
            {"column_name": "id", "data_type": "integer"}
        ]
        
        columns = formatter._extract_table_columns(table_info)
        
        assert len(columns) == 1
        assert "id (integer)" in columns
    
    def test_extract_table_columns_from_dict_format(self):
        """Test _extract_table_columns with dict format."""
        formatter = SchemaFormatter()
        
        table_info = {
            "columns": {
                "id": {"data_type": "integer"}
            }
        }
        
        columns = formatter._extract_table_columns(table_info)
        
        assert len(columns) == 1
        assert "id (integer)" in columns

