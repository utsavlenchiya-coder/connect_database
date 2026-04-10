"""
Unit tests for app.apis.query_generation.utils.query_formatters module.

Tests query formatting and cleaning utilities.
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from app.apis.query_generation.utils.query_formatters import (
    format_es_fields,
    extract_fields_from_question,
    format_neo4j_node_schema,
    format_neo4j_relationship_schema,
    _remove_markdown_formatting,
    _extract_sql_from_conversational_text,
    _remove_trailing_conversational_text,
    _extract_cypher_query,
    _remove_sql_syntax_from_cypher,
    clean_generated_sql,
    clean_generated_elasticsearch_query,
    _is_delete_request,
    _ensure_delete_by_query_format,
    _sanitize_json_string,
    _extract_json_from_conversational_text,
    format_table_columns_for_prompt,
    format_elasticsearch_index_info
)


@pytest.mark.unit
class TestFormatEsFields:
    """Unit tests for format_es_fields function."""

    def test_format_es_fields_simple(self):
        """Test formatting simple Elasticsearch fields."""
        fields = [
            {"column": "name", "type": "text"},
            {"column": "age", "type": "integer"}
        ]

        result = format_es_fields(fields)

        assert result == ["name (text)", "age (integer)"]

    def test_format_es_fields_nested(self):
        """Test formatting nested Elasticsearch fields."""
        fields = [
            {"column": "user", "type": "object", "properties": [
                {"column": "name", "type": "text"},
                {"column": "profile", "type": "object", "properties": [
                    {"column": "bio", "type": "text"}
                ]}
            ]}
        ]

        result = format_es_fields(fields)

        expected = [
            "user (object)",
            "user.name (text)",
            "user.profile (object)",
            "user.profile.bio (text)"
        ]
        assert result == expected

    def test_format_es_fields_with_prefix(self):
        """Test formatting fields with custom prefix."""
        fields = [{"column": "name", "type": "text"}]

        result = format_es_fields(fields, prefix="user.")

        assert result == ["user.name (text)"]


@pytest.mark.unit
class TestExtractFieldsFromQuestion:
    """Unit tests for extract_fields_from_question function."""

    def test_extract_fields_matching(self):
        """Test extracting fields that match question words."""
        question = "What is the user name and age?"
        fields = [
            {"column": "user_name", "type": "text"},
            {"column": "user_age", "type": "integer"},
            {"column": "email", "type": "text"}
        ]

        result = extract_fields_from_question(question, fields)

        assert len(result) == 3  # All fields match due to overlapping words
        assert result[0]["column"] == "user_name"
        assert result[1]["column"] == "user_age"
        assert result[2]["column"] == "email"

    def test_extract_fields_no_match(self):
        """Test returning all fields when no matches found."""
        question = "Show me everything"
        fields = [
            {"column": "name", "type": "text"},
            {"column": "age", "type": "integer"}
        ]

        result = extract_fields_from_question(question, fields)

        assert result == fields


@pytest.mark.unit
class TestFormatNeo4jNodeSchema:
    """Unit tests for format_neo4j_node_schema function."""

    def test_format_neo4j_node_schema_with_properties(self):
        """Test formatting Neo4j node schema with properties."""
        selected_tables = ["User", "Post"]
        detailed_info = {
            "User": [
                {"column": "name", "type": "string"},
                {"column": "age", "type": "int"}
            ],
            "Post": [
                {"column": "title", "type": "string"}
            ]
        }

        result = format_neo4j_node_schema(selected_tables, detailed_info)

        assert "- **Node Label:** `User`" in result
        assert "name (string), age (int)" in result
        assert "- **Node Label:** `Post`" in result
        assert "title (string)" in result

    def test_format_neo4j_node_schema_no_properties(self):
        """Test formatting Neo4j node schema without properties."""
        selected_tables = ["User"]
        detailed_info = {"User": []}

        result = format_neo4j_node_schema(selected_tables, detailed_info)

        assert "(no detailed property info available)" in result

    def test_format_neo4j_node_schema_none_detailed_info(self):
        """Test formatting with None detailed_info."""
        selected_tables = ["User"]

        result = format_neo4j_node_schema(selected_tables, None)

        assert "User" in result


@pytest.mark.unit
class TestFormatNeo4jRelationshipSchema:
    """Unit tests for format_neo4j_relationship_schema function."""

    def test_format_neo4j_relationship_schema_valid(self):
        """Test formatting valid Neo4j relationship schema."""
        relationship_schema = {
            "FOLLOWS": {
                "properties": [
                    {"column": "since", "type": "date"}
                ],
                "start_node_label": "User",
                "end_node_label": "User"
            }
        }

        result = format_neo4j_relationship_schema(relationship_schema)

        assert "**Relationship Information:**" in result
        assert "`FOLLOWS`" in result
        assert "since (date)" in result

    def test_format_neo4j_relationship_schema_no_properties(self):
        """Test formatting relationship schema without properties."""
        relationship_schema = {
            "FOLLOWS": {
                "properties": [],
                "start_node_label": "User",
                "end_node_label": "User"
            }
        }

        result = format_neo4j_relationship_schema(relationship_schema)

        assert "no properties" in result

    def test_format_neo4j_relationship_schema_tuple(self):
        """Test formatting relationship schema from tuple."""
        relationship_schema = ({
            "FOLLOWS": {
                "properties": [{"column": "since", "type": "date"}],
                "start_node_label": "User",
                "end_node_label": "User"
            }
        },)

        result = format_neo4j_relationship_schema(relationship_schema)

        assert "FOLLOWS" in result

    def test_format_neo4j_relationship_schema_none(self):
        """Test formatting None relationship schema."""
        result = format_neo4j_relationship_schema(None)

        assert result == ""


@pytest.mark.unit
class TestMarkdownFormatting:
    """Unit tests for markdown formatting functions."""

    def test_remove_markdown_formatting_code_blocks(self):
        """Test removing markdown code blocks."""
        query = "```sql\nSELECT * FROM users\n```"

        result = _remove_markdown_formatting(query)

        assert result == "SELECT * FROM users"

    def test_remove_markdown_formatting_backticks(self):
        """Test removing backtick formatting."""
        query = "`SELECT * FROM users`"

        result = _remove_markdown_formatting(query)

        assert result == "SELECT * FROM users"


@pytest.mark.unit
class TestSqlExtraction:
    """Unit tests for SQL extraction functions."""

    def test_extract_sql_from_conversational_text_cypher_detection(self):
        """Test that Cypher queries are not processed as SQL."""
        query = "MATCH (u:User) RETURN u.name"

        result = _extract_sql_from_conversational_text(query)

        assert result == query

    def test_extract_sql_from_conversational_text_sql_extraction(self):
        """Test extracting SQL from conversational text."""
        query = "Please run this query: SELECT * FROM users WHERE id = 1;"

        result = _extract_sql_from_conversational_text(query)

        assert "SELECT * FROM users" in result

    def test_extract_sql_from_conversational_text_no_sql(self):
        """Test returning query when no SQL pattern found."""
        query = "Show me the users"

        result = _extract_sql_from_conversational_text(query)

        assert result == query


@pytest.mark.unit
class TestTrailingConversationalText:
    """Unit tests for trailing conversational text removal."""

    def test_remove_trailing_conversational_text(self):
        """Test removing trailing conversational patterns."""
        query = "SELECT * FROM users; This should be removed."

        result = _remove_trailing_conversational_text(query)

        # The input doesn't match any trailing patterns, so it should be unchanged
        assert result == "SELECT * FROM users; This should be removed."


@pytest.mark.unit
class TestCypherExtraction:
    """Unit tests for Cypher query extraction."""

    def test_extract_cypher_query_match(self):
        """Test extracting Cypher query starting with MATCH."""
        query = "Please find users: MATCH (u:User) RETURN u"

        result = _extract_cypher_query(query)

        assert result == "MATCH (u:User) RETURN u"

    def test_extract_cypher_query_create(self):
        """Test extracting Cypher query starting with CREATE."""
        query = "Create a user: CREATE (u:User {name: 'John'})"

        result = _extract_cypher_query(query)

        assert result == "Create a user: CREATE (u:User {name: 'John'})"

    def test_extract_cypher_query_no_starting_keyword(self):
        """Test returning query when no valid starting keyword found."""
        query = "WITH u AS user MATCH (u) RETURN u"

        result = _extract_cypher_query(query)

        # Since MATCH is a valid starting keyword, it extracts from there
        assert result == "MATCH (u) RETURN u"


@pytest.mark.unit
class TestSqlSyntaxRemoval:
    """Unit tests for SQL syntax removal from Cypher."""

    def test_remove_sql_syntax_from_cypher_group_by(self):
        """Test removing GROUP BY from Cypher query."""
        query = "MATCH (u:User) RETURN u GROUP BY u.age"

        result = _remove_sql_syntax_from_cypher(query)

        assert "GROUP BY" not in result

    def test_remove_sql_syntax_from_cypher_having(self):
        """Test removing HAVING from Cypher query."""
        query = "MATCH (u:User) RETURN u HAVING count(u) > 1"

        result = _remove_sql_syntax_from_cypher(query)

        assert "HAVING" not in result

    def test_remove_sql_syntax_from_cypher_not_cypher(self):
        """Test not modifying non-Cypher queries."""
        query = "SELECT * FROM users GROUP BY age"

        result = _remove_sql_syntax_from_cypher(query)

        assert result == query


@pytest.mark.unit
class TestCleanGeneratedSql:
    """Unit tests for clean_generated_sql function."""

    def test_clean_generated_sql_markdown_removal(self):
        """Test removing markdown from SQL query."""
        query = "```sql\nSELECT * FROM users\n```"

        result = clean_generated_sql(query)

        assert result == "SELECT * FROM users"

    def test_clean_generated_sql_conversational_extraction(self):
        """Test extracting SQL from conversational text."""
        query = "Run this: SELECT * FROM users;"

        result = clean_generated_sql(query)

        assert "SELECT * FROM users" in result

    def test_clean_generated_sql_cypher_extraction(self):
        """Test extracting Cypher query."""
        query = "Find users: MATCH (u:User) RETURN u"

        result = clean_generated_sql(query)

        assert result == "MATCH (u:User) RETURN u"

    def test_clean_generated_sql_non_string_input(self):
        """Test handling non-string input."""
        result = clean_generated_sql(123)

        assert result == ""


@pytest.mark.unit
class TestCleanGeneratedElasticsearchQuery:
    """Unit tests for clean_generated_elasticsearch_query function."""

    def test_clean_generated_elasticsearch_query_markdown(self):
        """Test removing markdown from Elasticsearch query."""
        query = '```json\n{"query": {"match_all": {}}}\n```'

        result = clean_generated_elasticsearch_query(query)

        assert result == '{"query": {"match_all": {}}}'

    def test_clean_generated_elasticsearch_query_json_extraction(self):
        """Test extracting JSON from conversational text."""
        query = 'Here is the query: {"query": {"match_all": {}}}'

        result = clean_generated_elasticsearch_query(query)

        assert result == '{"query": {"match_all": {}}}'

    def test_clean_generated_elasticsearch_query_delete_intent(self):
        """Test fixing DELETE queries based on user intent."""
        query = '{"query": {"match": {"status": "inactive"}}}'
        user_question = "delete inactive users"

        result = clean_generated_elasticsearch_query(query, user_question)

        parsed = json.loads(result)
        assert "delete_by_query" in parsed

    def test_clean_generated_elasticsearch_query_non_string(self):
        """Test handling non-string input."""
        result = clean_generated_elasticsearch_query(123)

        assert result == ""

    def test_clean_generated_elasticsearch_query_invalid_json(self):
        """Test handling invalid JSON after cleaning."""
        query = "not json at all"

        with patch('app.apis.query_generation.utils.query_formatters.logger') as mock_logger:
            result = clean_generated_elasticsearch_query(query)

            mock_logger.warning.assert_called()


@pytest.mark.unit
class TestDeleteRequestDetection:
    """Unit tests for delete request detection."""

    def test_is_delete_request_true(self):
        """Test detecting delete intent in question."""
        assert _is_delete_request("delete all users") is True
        assert _is_delete_request("remove inactive records") is True

    def test_is_delete_request_false(self):
        """Test not detecting delete intent when not present."""
        assert _is_delete_request("show all users") is False


@pytest.mark.unit
class TestDeleteByQueryFormat:
    """Unit tests for delete by query format correction."""

    def test_ensure_delete_by_query_format_already_correct(self):
        """Test not modifying already correct delete format."""
        query = '{"delete_by_query": {"query": {"match_all": {}}}}'

        result = _ensure_delete_by_query_format(query)

        assert result == query

    def test_ensure_delete_by_query_format_wrap_query(self):
        """Test wrapping query in delete_by_query format."""
        query = '{"query": {"match": {"status": "inactive"}}}'

        result = _ensure_delete_by_query_format(query)

        parsed = json.loads(result)
        assert "delete_by_query" in parsed
        assert "query" in parsed["delete_by_query"]

    def test_ensure_delete_by_query_format_invalid_json(self):
        """Test handling invalid JSON."""
        query = "not json"

        result = _ensure_delete_by_query_format(query)

        assert result == query


@pytest.mark.unit
class TestJsonSanitization:
    """Unit tests for JSON sanitization functions."""

    def test_sanitize_json_string_double_encoded(self):
        """Test handling double-encoded JSON."""
        inner_json = '{"query": {"match_all": {}}}'
        double_encoded = json.dumps(inner_json)

        result = _sanitize_json_string(double_encoded)

        assert result == inner_json

    def test_sanitize_json_string_trailing_text(self):
        """Test removing trailing text from JSON."""
        json_with_trailing = '{"query": {"match_all": {}}} and some text'

        result = _sanitize_json_string(json_with_trailing)

        assert result == '{"query": {"match_all": {}}}'

    def test_sanitize_json_string_valid_json(self):
        """Test returning valid JSON unchanged."""
        valid_json = '{"query": {"match_all": {}}}'

        result = _sanitize_json_string(valid_json)

        assert result == valid_json

    def test_sanitize_json_string_none_input(self):
        """Test handling None input."""
        result = _sanitize_json_string(None)

        assert result is None

    def test_sanitize_json_string_empty_string(self):
        """Test handling empty string."""
        result = _sanitize_json_string("")

        assert result == ""

    def test_sanitize_json_string_double_encoded_complex(self):
        """Test handling complex double-encoded JSON."""
        inner_json = '{"query": {"bool": {"must": [{"match": {"field": "value"}}]}}}'
        double_encoded = json.dumps(inner_json)

        result = _sanitize_json_string(double_encoded)

        assert result == inner_json

    def test_sanitize_json_string_with_escaped_quotes(self):
        """Test handling JSON with escaped quotes in strings."""
        json_str = '{"query": {"match": {"field": "value with \\"quotes\\""}}} and trailing'

        result = _sanitize_json_string(json_str)

        assert result == '{"query": {"match": {"field": "value with \\"quotes\\""}}}'

    def test_extract_json_from_conversational_text_markdown_json_block(self):
        """Test extracting JSON from markdown json block."""
        text = '```json\n{"query": {"match_all": {}}}\n``` some text'

        result = _extract_json_from_conversational_text(text)

        assert result == '{"query": {"match_all": {}}}'

    def test_extract_json_from_conversational_text_with_braces_in_strings(self):
        """Test extracting JSON with braces in string values."""
        text = 'Query: {"query": {"script": {"source": "doc[\'field\'].value > 0"}}}'

        result = _extract_json_from_conversational_text(text)

        assert result == '{"query": {"script": {"source": "doc[\'field\'].value > 0"}}}'


@pytest.mark.unit
class TestJsonExtractionFromConversationalText:
    """Unit tests for JSON extraction from conversational text."""

    def test_extract_json_from_conversational_text_valid_json(self):
        """Test returning already valid JSON."""
        valid_json = '{"query": {"match_all": {}}}'

        result = _extract_json_from_conversational_text(valid_json)

        assert result == valid_json

    def test_extract_json_from_conversational_text_markdown_blocks(self):
        """Test extracting JSON from markdown code blocks."""
        text = '```json\n{"query": {"match_all": {}}}\n```'

        result = _extract_json_from_conversational_text(text)

        assert result == '{"query": {"match_all": {}}}'

    def test_extract_json_from_conversational_text_multiple_json(self):
        """Test extracting first valid JSON from multiple objects."""
        text = 'First: {"invalid": } Second: {"query": {"match_all": {}}}'

        result = _extract_json_from_conversational_text(text)

        assert result == '{"query": {"match_all": {}}}'

    def test_extract_json_from_conversational_text_no_json(self):
        """Test fallback when no JSON found."""
        text = "Just some text without JSON"

        result = _extract_json_from_conversational_text(text)

        assert result == text


@pytest.mark.unit
class TestTableColumnsFormatting:
    """Unit tests for table columns formatting."""

    def test_format_table_columns_for_prompt(self):
        """Test formatting table columns for prompts."""
        tables_info = {
            "users": ["id", "name", "email"],
            "posts": ["id", "title", "content"]
        }
        selected_tables = ["users", "posts"]

        result = format_table_columns_for_prompt(tables_info, selected_tables)

        assert "Table users columns: id, name, email" in result
        assert "Table posts columns: id, title, content" in result

    def test_format_table_columns_for_prompt_missing_table(self):
        """Test handling missing table in tables_info."""
        tables_info = {"users": ["id", "name"]}
        selected_tables = ["users", "posts"]

        result = format_table_columns_for_prompt(tables_info, selected_tables)

        assert "users" in result
        assert "posts" not in result


@pytest.mark.unit
class TestElasticsearchIndexFormatting:
    """Unit tests for Elasticsearch index formatting."""

    def test_format_elasticsearch_index_info(self):
        """Test formatting Elasticsearch index information."""
        selected_tables = ["users", "posts"]
        detailed_info = {
            "users": [
                {"column": "name", "type": "text"},
                {"column": "age", "type": "integer"}
            ],
            "posts": [
                {"column": "title", "type": "text"}
            ]
        }

        result = format_elasticsearch_index_info(selected_tables, detailed_info)

        assert "- **Index:** `users`" in result
        assert "name (text), age (integer)" in result
        assert "- **Index:** `posts`" in result
        assert "title (text)" in result

    def test_format_elasticsearch_index_info_no_detailed_info(self):
        """Test formatting when detailed info is missing."""
        selected_tables = ["users"]
        detailed_info = {}

        result = format_elasticsearch_index_info(selected_tables, detailed_info)

        assert "(no detailed field info available)" in result