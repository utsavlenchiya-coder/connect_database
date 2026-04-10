"""
Integration tests for query formatters module.

Tests query formatters integration with query generation services.
"""

import pytest
from app.apis.query_generation.utils.query_formatters import (
    clean_generated_sql,
    clean_generated_elasticsearch_query,
    format_neo4j_node_schema,
    format_neo4j_relationship_schema,
    format_elasticsearch_index_info,
    format_table_columns_for_prompt,
    extract_fields_from_question
)


@pytest.mark.integration
class TestQueryFormattersIntegration:
    """Integration tests for query formatters."""
    
    def test_sql_cleaning_integration_with_query_generation(self):
        """Test SQL cleaning integration with query generation service."""
        # Simulate query generation service output
        mock_llm_output = """
        Based on your question, here is the SQL query:
        
        ```sql
        SELECT u.name, u.email, COUNT(o.id) as order_count
        FROM users u
        LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.status = 'active'
        GROUP BY u.id, u.name, u.email
        HAVING COUNT(o.id) > 0
        ORDER BY order_count DESC
        LIMIT 10;
        ```
        
        This query will return active users with their order counts.
        """
        
        cleaned = clean_generated_sql(mock_llm_output)
        
        # Should integrate correctly with query generation
        assert "SELECT" in cleaned.upper()
        assert "FROM" in cleaned.upper() or "users" in cleaned.upper()
        assert "JOIN" in cleaned.upper() or "LEFT" in cleaned.upper()
        assert "```" not in cleaned
        # Conversational text should be removed
        cleaned_lower = cleaned.lower()
        assert "based on" not in cleaned_lower or len(cleaned_lower) < len(mock_llm_output.lower())
    
    def test_elasticsearch_cleaning_integration_with_query_generation(self):
        """Test Elasticsearch cleaning integration with query generation service."""
        # Simulate query generation service output
        mock_llm_output = """
        Here's the Elasticsearch query for your request:
        
        ```json
        {
            "query": {
                "bool": {
                    "must": [
                        {"match": {"name": "John"}},
                        {"range": {"age": {"gte": 25}}}
                    ]
                }
            },
            "size": 10
        }
        ```
        """
        
        cleaned = clean_generated_elasticsearch_query(mock_llm_output)
        
        # Should integrate correctly
        import json
        query_dict = json.loads(cleaned)
        assert "query" in query_dict
        assert "bool" in query_dict["query"]
        assert "size" in query_dict
    
    def test_neo4j_formatting_integration_with_schema_service(self):
        """Test Neo4j formatting integration with schema fetching service."""
        # Simulate schema service output
        selected_tables = ["Person", "Movie"]
        detailed_info = {
            "Person": [
                {"column": "name", "type": "String"},
                {"column": "born", "type": "Integer"}
            ],
            "Movie": [
                {"column": "title", "type": "String"},
                {"column": "released", "type": "Integer"}
            ]
        }
        
        # Simulate relationship schema from service
        relationship_schema = {
            "ACTED_IN": {
                "properties": [
                    {"column": "roles", "type": "List"}
                ],
                "start_node_label": "Person",
                "end_node_label": "Movie"
            }
        }
        
        node_formatted = format_neo4j_node_schema(selected_tables, detailed_info)
        rel_formatted = format_neo4j_relationship_schema(relationship_schema)
        
        # Should integrate correctly
        assert "Person" in node_formatted
        assert "Movie" in node_formatted
        assert "ACTED_IN" in rel_formatted
        assert "Person" in rel_formatted
        assert "Movie" in rel_formatted
    
    def test_elasticsearch_formatting_integration_with_schema_service(self):
        """Test Elasticsearch formatting integration with schema fetching service."""
        # Simulate schema service output
        selected_tables = ["products"]
        detailed_info = {
            "products": [
                {"column": "title", "type": "text"},
                {"column": "price", "type": "float"},
                {
                    "column": "category",
                    "type": "object",
                    "properties": [
                        {"column": "name", "type": "keyword"},
                        {"column": "slug", "type": "keyword"}
                    ]
                }
            ]
        }
        
        formatted = format_elasticsearch_index_info(selected_tables, detailed_info)
        
        # Should integrate correctly
        assert "products" in formatted
        assert "title" in formatted
        assert "price" in formatted
        assert "category.name" in formatted or "category" in formatted
    
    def test_field_extraction_integration_with_intent_detection(self):
        """Test field extraction integration with intent detection."""
        # Simulate intent detection output
        question = "Find all customers with email addresses and their total order amounts"
        fields = [
            {"column": "customer_id", "type": "integer"},
            {"column": "email", "type": "text"},
            {"column": "name", "type": "text"},
            {"column": "total_orders", "type": "float"},
            {"column": "status", "type": "text"}
        ]
        
        extracted = extract_fields_from_question(question, fields)
        
        # Should integrate with intent detection
        field_names = [f["column"] for f in extracted]
        # Should extract relevant fields
        assert len(extracted) > 0
        # Email and total_orders should be relevant
        assert any("email" in name.lower() or "order" in name.lower() for name in field_names)
    
    def test_table_columns_formatting_integration_with_prompt_builder(self):
        """Test table columns formatting integration with prompt builder."""
        # Simulate prompt builder needs
        tables_info = {
            "users": ["id", "username", "email", "created_at"],
            "posts": ["id", "user_id", "title", "content", "published_at"]
        }
        selected_tables = ["users", "posts"]
        
        formatted = format_table_columns_for_prompt(tables_info, selected_tables)
        
        # Should integrate with prompt builder
        assert "Table users columns:" in formatted
        assert "Table posts columns:" in formatted
        assert "username" in formatted
        assert "title" in formatted
    
    def test_sql_cleaning_integration_with_cypher_detection(self):
        """Test SQL cleaning integration with Cypher query detection."""
        # Simulate mixed output that could be SQL or Cypher
        ambiguous_query = """
        MATCH (u:User)-[:HAS_ORDER]->(o:Order)
        WHERE u.age > 25
        WITH u.name as name, COUNT(o) as order_count
        RETURN name, order_count
        ORDER BY order_count DESC
        """
        
        cleaned = clean_generated_sql(ambiguous_query)
        
        # Should detect Cypher and preserve it
        assert "MATCH" in cleaned.upper()
        assert "RETURN" in cleaned.upper()
        # Should not extract from WITH (SQL pattern)
        assert cleaned.startswith("MATCH") or "MATCH" in cleaned
    
    def test_elasticsearch_delete_integration_with_user_intent(self):
        """Test Elasticsearch delete query integration with user intent."""
        # Simulate user intent to delete
        user_question = "Remove all inactive user accounts"
        
        # Query generation might produce query without delete_by_query
        generated_query = '{"query": {"term": {"status": "inactive"}}}'
        
        cleaned = clean_generated_elasticsearch_query(generated_query, user_question)
        
        # Should integrate with user intent detection
        import json
        query_dict = json.loads(cleaned)
        assert "delete_by_query" in query_dict
        assert query_dict["delete_by_query"]["query"]["term"]["status"] == "inactive"

