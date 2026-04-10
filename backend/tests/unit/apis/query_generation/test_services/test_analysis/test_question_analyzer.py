"""
Unit tests for app.apis.query_generation.services.analysis.question_analyzer module.

Tests QuestionAnalyzer functionality.
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from app.apis.query_generation.services.analysis.question_analyzer import QuestionAnalyzer
from app.ai.llm.base import BaseNLPService


@pytest.mark.unit
class TestQuestionAnalyzer:
    """Unit tests for QuestionAnalyzer."""

    def test_question_analyzer_initialization(self):
        """Test QuestionAnalyzer initialization (covers lines 35-37)."""
        nlp_client = Mock(spec=BaseNLPService)
        analyzer = QuestionAnalyzer(nlp_client)

        assert analyzer.nlp_client == nlp_client
        assert analyzer.prompt_manager is not None

    @pytest.mark.asyncio
    async def test_analyze_question_success(self, mock_nlp_service):
        """Test successful question analysis (covers lines 63-106)."""
        with patch('app.apis.query_generation.services.analysis.question_analyzer.PromptTemplateManager') as mock_template_manager_class:
            # Mock the template manager
            mock_template_manager = Mock()
            mock_template_manager_class.return_value = mock_template_manager
            mock_template_manager.get_template.side_effect = lambda *args: Mock(format=Mock(return_value="formatted prompt"))

            mock_nlp_service._call_api = AsyncMock(return_value='{"explanation": "test explanation", "required_fields": ["name"]}')

            analyzer = QuestionAnalyzer(mock_nlp_service)
            schema = {"fields": {"name": {"type": "text"}}}

            result = await analyzer.analyze_question("Show me names", schema)

            assert result["success"] is True
            assert result["explanation"] == "test explanation"
            assert "name" in result["required_fields"]

    @pytest.mark.asyncio
    async def test_analyze_question_fallback(self, mock_nlp_service):
        """Test question analysis fallback on exception (covers lines 63-106)."""
        mock_nlp_service._call_api = AsyncMock(side_effect=Exception("API error"))

        analyzer = QuestionAnalyzer(mock_nlp_service)
        schema = {"fields": {"name": {"type": "text"}}}

        result = await analyzer.analyze_question("Show me names", schema)

        assert result["success"] is True
        assert "required_fields" in result
        assert "field_types" in result
        assert "operation_type" in result

    @pytest.mark.asyncio
    async def test_analyze_question_template_not_found(self, mock_nlp_service):
        """Test question analysis when templates are not found (covers lines 68-69)."""
        with patch('app.apis.query_generation.services.analysis.question_analyzer.PromptTemplateManager') as mock_template_manager_class:
            mock_template_manager = Mock()
            mock_template_manager_class.return_value = mock_template_manager
            mock_template_manager.get_template.return_value = None  # Templates not found

            analyzer = QuestionAnalyzer(mock_nlp_service)
            schema = {"fields": {"name": {"type": "text"}}}

            result = await analyzer.analyze_question("Show me names", schema)

            # Should fall back to fallback analysis
            assert result["success"] is True
            assert "required_fields" in result
            assert "user wants to query:" in result["explanation"].lower()

    def test_format_schema_for_prompt_with_fields(self):
        """Test schema formatting with fields (covers lines 118-138)."""
        analyzer = QuestionAnalyzer(Mock())
        schema = {
            "index_name": "test_index",
            "fields": {"name": {"type": "text"}, "age": {"type": "integer"}}
        }

        result = analyzer._format_schema_for_prompt(schema)

        assert "Index Name: test_index" in result
        assert "name: text" in result
        assert "age: integer" in result

    def test_format_schema_for_prompt_empty(self):
        """Test schema formatting with empty schema (covers lines 118-138)."""
        analyzer = QuestionAnalyzer(Mock())
        schema = {}

        result = analyzer._format_schema_for_prompt(schema)

        assert "No schema information available" in result

    def test_format_schema_for_prompt_nested_mappings(self):
        """Test schema formatting with nested mappings structure (covers lines 118-138)."""
        analyzer = QuestionAnalyzer(Mock())
        schema = {
            "index": "test_index",
            "mappings": {
                "properties": {
                    "name": {"type": "text"},
                    "age": {"type": "integer"}
                }
            }
        }

        result = analyzer._format_schema_for_prompt(schema)

        assert "Index Name: test_index" in result
        assert "name: text" in result
        assert "age: integer" in result

    def test_parse_ai_response_json_success(self):
        """Test AI response parsing with valid JSON (covers lines 152-181)."""
        analyzer = QuestionAnalyzer(Mock())
        response = '{"explanation": "test explanation", "required_fields": ["name"]}'
        schema = {"fields": {"name": {"type": "text"}}}

        result = analyzer._parse_ai_response(response, schema)

        assert result["explanation"] == "test explanation"
        assert "name" in result["required_fields"]

    def test_parse_ai_response_invalid_json(self):
        """Test AI response parsing with invalid JSON (covers lines 152-181)."""
        analyzer = QuestionAnalyzer(Mock())
        response = '{invalid json: test}'
        schema = {"fields": {"name": {"type": "text"}, "age": {"type": "integer"}}}

        result = analyzer._parse_ai_response(response, schema)

        # Should fall back to text parsing
        assert "required_fields" in result
        assert "field_types" in result
        assert "operation_type" in result

    def test_parse_ai_response_text_fallback(self):
        """Test AI response parsing fallback to text analysis (covers lines 152-181)."""
        analyzer = QuestionAnalyzer(Mock())
        response = "The user wants to see names and ages from the index"
        schema = {"fields": {"name": {"type": "text"}, "age": {"type": "integer"}}}

        result = analyzer._parse_ai_response(response, schema)

        assert "required_fields" in result
        assert "field_types" in result
        assert "operation_type" in result

    def test_parse_ai_response_no_json_match(self):
        """Test AI response parsing when no JSON is found (covers lines 152-181)."""
        analyzer = QuestionAnalyzer(Mock())
        response = "This is just plain text without any JSON"
        schema = {"fields": {"name": {"type": "text"}}}

        result = analyzer._parse_ai_response(response, schema)

        # Should fall back to text parsing
        assert result["explanation"] == response[:500]
        assert "required_fields" in result

    def test_extract_fields_from_text(self):
        """Test field extraction from text (covers lines 194-203)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Show me the name and age fields"
        schema = {"fields": {"name": {"type": "text"}, "age": {"type": "integer"}, "email": {"type": "text"}}}

        result = analyzer._extract_fields_from_text(text, schema)

        assert "name" in result
        assert "age" in result
        assert "email" not in result  # Not mentioned in text

    def test_extract_operations_from_text_search(self):
        """Test operation extraction for search queries (covers lines 215-230)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Find all users with name John"

        result = analyzer._extract_operations_from_text(text)

        assert "SEARCH" in result

    def test_extract_operations_from_text_update(self):
        """Test operation extraction for update queries (covers lines 215-230)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Update the user name to Jane"

        result = analyzer._extract_operations_from_text(text)

        assert "UPDATE" in result

    def test_extract_operations_from_text_multiple(self):
        """Test operation extraction for multiple operations (covers lines 215-230)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Find and update user records"

        result = analyzer._extract_operations_from_text(text)

        assert "SEARCH" in result
        assert "UPDATE" in result

    def test_identify_operation_type_insert(self):
        """Test operation type identification for INSERT (covers lines 242-253)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Add a new user to the system"

        result = analyzer._identify_operation_type(text)

        assert result == "INSERT"

    def test_identify_operation_type_update(self):
        """Test operation type identification for UPDATE (covers lines 242-253)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Modify the user information"

        result = analyzer._identify_operation_type(text)

        assert result == "UPDATE"

    def test_identify_operation_type_delete(self):
        """Test operation type identification for DELETE (covers lines 242-253)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Remove old records from the database"

        result = analyzer._identify_operation_type(text)

        assert result == "DELETE"

    def test_identify_operation_type_aggregation(self):
        """Test operation type identification for AGGREGATION (covers lines 242-253)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Count the total number of users"

        result = analyzer._identify_operation_type(text)

        assert result == "AGGREGATION"

    def test_identify_operation_type_search_default(self):
        """Test operation type identification defaults to SEARCH (covers lines 242-253)."""
        analyzer = QuestionAnalyzer(Mock())
        text = "Show me some data"

        result = analyzer._identify_operation_type(text)

        assert result == "SEARCH"

    def test_fallback_analysis(self):
        """Test fallback analysis functionality (covers lines 266-269)."""
        analyzer = QuestionAnalyzer(Mock())
        question = "Show me user names"
        schema = {"fields": {"name": {"type": "text"}, "email": {"type": "text"}}}

        result = analyzer._fallback_analysis(question, schema)

        assert result["success"] is True
        assert "required_fields" in result
        assert "field_types" in result
        assert "operation_type" in result
        assert "guidelines" in result
        assert "query_structure_hints" in result