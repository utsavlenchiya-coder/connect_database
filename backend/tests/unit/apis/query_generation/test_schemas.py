"""
Unit tests for app.apis.query_generation.schemas module.

Tests both request and response model validation and field validators.
"""

import pytest
from app.apis.query_generation.schemas.requests import (
    ModelConfig,
    NLPQueryRequest,
    QueryValidationRequest,
    QueryExplanationRequest,
    SchemaAnalysisRequest,
    QueryRefinementRequest,
    GenerateAndExecuteRequest,
    ManualExecuteRequest,
    ModelConfigValidationRequest,
    QuestionExplanationRequest
)
from app.apis.query_generation.schemas.responses import (
    NLPQueryResponse,
    QueryValidationResponse,
    QueryExplanationResponse,
    SchemaAnalysisResponse,
    QueryRefinementResponse,
    NLPApiResponse,
    ModelConfigValidationResponse,
    QuestionExplanationResponse
)
from app.apis.query_generation.schemas.enums import NLPProvider, QueryType, ValidationStatus


@pytest.mark.unit
class TestRequestSchemas:
    """Unit tests for request schema validation."""

    def test_model_config_valid(self):
        """Test valid ModelConfig creation."""
        config = ModelConfig(
            provider="groq",
            model_name="test-model",
            api_key="test-api-key-12345"
        )
        assert config.provider == "groq"
        assert config.model_name == "test-model"
        assert config.api_key == "test-api-key-12345"

    def test_model_config_invalid_provider(self):
        """Test ModelConfig with invalid provider (covers lines 69-72)."""
        with pytest.raises(ValueError, match="Provider must be one of"):
            ModelConfig(
                provider="invalid",
                model_name="test-model",
                api_key="test-api-key-12345"
            )

    def test_model_config_empty_api_key(self):
        """Test ModelConfig with empty API key (covers lines 94-96)."""
        with pytest.raises(ValueError, match="String should have at least 10 characters"):
            ModelConfig(
                provider="groq",
                model_name="test-model",
                api_key=""
            )

    def test_model_config_whitespace_api_key(self):
        """Test ModelConfig with whitespace-only API key (covers line 95)."""
        with pytest.raises(ValueError, match="API key cannot be empty"):
            ModelConfig(
                provider="groq",
                model_name="test-model",
                api_key="          "  # 10 spaces
            )

    def test_nlp_query_request_valid(self):
        """Test valid NLPQueryRequest creation."""
        request = NLPQueryRequest(
            question="Show me all users",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
        )
        assert request.question == "Show me all users"
        assert request.database_type == "postgresql"

    def test_nlp_query_request_empty_question(self):
        """Test NLPQueryRequest with empty question (covers lines 175-177)."""
        with pytest.raises(ValueError, match="String should have at least 1 character"):
            NLPQueryRequest(
                question="",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_nlp_query_request_whitespace_question(self):
        """Test NLPQueryRequest with whitespace-only question (covers line 176)."""
        with pytest.raises(ValueError, match="Question cannot be empty or whitespace"):
            NLPQueryRequest(
                question="   ",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_nlp_query_request_invalid_database_type(self):
        """Test NLPQueryRequest with invalid database type (covers lines 194-197)."""
        with pytest.raises(ValueError, match="Database type must be one of"):
            NLPQueryRequest(
                question="Show me all users",
                database_type="invalid",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_nlp_query_request_invalid_schema(self):
        """Test NLPQueryRequest with invalid schema (covers lines 214-223)."""
        # Test non-dict schema
        with pytest.raises(ValueError, match="Input should be a valid dictionary"):
            NLPQueryRequest(
                question="Show me all users",
                schema="invalid"
            )

        # Test schema without tables
        with pytest.raises(ValueError, match="Schema must contain 'tables' key"):
            NLPQueryRequest(
                question="Show me all users",
                schema={}
            )

        # Test schema with non-dict tables
        with pytest.raises(ValueError, match="Schema tables must be a dictionary"):
            NLPQueryRequest(
                question="Show me all users",
                schema={"tables": "invalid"}
            )

    def test_query_validation_request_valid(self):
        """Test valid QueryValidationRequest creation."""
        request = QueryValidationRequest(
            sql_query="SELECT * FROM users",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
        )
        assert request.sql_query == "SELECT * FROM users"

    def test_query_validation_request_empty_sql(self):
        """Test QueryValidationRequest with empty SQL (covers line 296)."""
        with pytest.raises(ValueError, match="String should have at least 1 character"):
            QueryValidationRequest(
                sql_query="",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_query_validation_request_whitespace_sql(self):
        """Test QueryValidationRequest with whitespace-only SQL (covers line 296)."""
        with pytest.raises(ValueError, match="SQL query cannot be empty"):
            QueryValidationRequest(
                sql_query="   ",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_query_explanation_request_valid(self):
        """Test valid QueryExplanationRequest creation."""
        request = QueryExplanationRequest(
            sql_query="SELECT * FROM users",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
        )
        assert request.sql_query == "SELECT * FROM users"

    def test_query_explanation_request_empty_sql(self):
        """Test QueryExplanationRequest with empty SQL (covers line 361)."""
        with pytest.raises(ValueError, match="SQL query cannot be empty"):
            QueryExplanationRequest(
                sql_query="   ",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_schema_analysis_request_valid(self):
        """Test valid SchemaAnalysisRequest creation."""
        request = SchemaAnalysisRequest(
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
        )
        assert "tables" in request.schema

    def test_schema_analysis_request_invalid_schema(self):
        """Test SchemaAnalysisRequest with invalid schema (covers lines 425-431)."""
        # Test non-dict schema
        with pytest.raises(ValueError, match="Input should be a valid dictionary"):
            SchemaAnalysisRequest(schema="invalid")

        # Test schema without tables
        with pytest.raises(ValueError, match="Schema must contain 'tables' key"):
            SchemaAnalysisRequest(schema={})

    def test_query_refinement_request_valid(self):
        """Test valid QueryRefinementRequest creation."""
        request = QueryRefinementRequest(
            original_sql="SELECT * FROM users",
            refinement_request="Add WHERE clause",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
        )
        assert request.original_sql == "SELECT * FROM users"
        assert request.refinement_request == "Add WHERE clause"

    def test_query_refinement_request_empty_original_sql(self):
        """Test QueryRefinementRequest with empty original SQL (covers lines 505-507)."""
        with pytest.raises(ValueError, match="String should have at least 1 character"):
            QueryRefinementRequest(
                original_sql="",
                refinement_request="Add WHERE clause",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_query_refinement_request_whitespace_original_sql(self):
        """Test QueryRefinementRequest with whitespace-only original SQL (covers line 506)."""
        with pytest.raises(ValueError, match="Original SQL query cannot be empty"):
            QueryRefinementRequest(
                original_sql="   ",
                refinement_request="Add WHERE clause",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_query_refinement_request_empty_refinement(self):
        """Test QueryRefinementRequest with empty refinement request (covers lines 524-526)."""
        with pytest.raises(ValueError, match="Refinement request cannot be empty"):
            QueryRefinementRequest(
                original_sql="SELECT * FROM users",
                refinement_request="   ",
                schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}}
            )

    def test_generate_and_execute_request_valid(self):
        """Test valid GenerateAndExecuteRequest creation."""
        request = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "test"
            },
            question="Show me all users"
        )
        assert request.question == "Show me all users"

    def test_generate_and_execute_request_empty_question(self):
        """Test GenerateAndExecuteRequest with empty question (covers line 615)."""
        with pytest.raises(ValueError, match="String should have at least 1 character"):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "test"
                },
                question=""
            )

    def test_generate_and_execute_request_whitespace_question(self):
        """Test GenerateAndExecuteRequest with whitespace-only question (covers line 615)."""
        with pytest.raises(ValueError, match="Question cannot be empty or whitespace"):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "test"
                },
                question="   "
            )

    def test_generate_and_execute_request_invalid_connection(self):
        """Test GenerateAndExecuteRequest with invalid connection."""
        with pytest.raises(ValueError, match="Connection must contain 'host' field"):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "username": "user",
                    "database": "test"
                },
                question="Show me all users"
            )

    def test_manual_execute_request_valid(self):
        """Test valid ManualExecuteRequest creation."""
        request = ManualExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "test"
            }
        )
        assert request.connection["database_type"] == "postgresql"

    def test_manual_execute_request_invalid_connection(self):
        """Test ManualExecuteRequest with invalid connection (covers line 699)."""
        with pytest.raises(ValueError, match="Connection must contain 'username' field"):
            ManualExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "database": "test"
                }
            )

    def test_model_config_validation_request_valid(self):
        """Test valid ModelConfigValidationRequest creation."""
        request = ModelConfigValidationRequest(
            provider="groq",
            model_name="test-model",
            api_key="test-api-key-12345"
        )
        assert request.provider == "groq"

    def test_model_config_validation_request_invalid_provider(self):
        """Test ModelConfigValidationRequest with invalid provider (covers line 767)."""
        with pytest.raises(ValueError, match="Provider must be one of"):
            ModelConfigValidationRequest(
                provider="invalid",
                model_name="test-model",
                api_key="test-api-key-12345"
            )

    def test_model_config_validation_request_empty_api_key(self):
        """Test ModelConfigValidationRequest with empty API key (covers line 792)."""
        with pytest.raises(ValueError, match="String should have at least 10 characters"):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="test-model",
                api_key="   "
            )

    def test_model_config_validation_request_whitespace_api_key(self):
        """Test ModelConfigValidationRequest with whitespace-only API key (covers line 792)."""
        with pytest.raises(ValueError, match="API key cannot be empty"):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="test-model",
                api_key="          "  # 10 spaces
            )

    def test_question_explanation_request_valid(self):
        """Test valid QuestionExplanationRequest creation."""
        request = QuestionExplanationRequest(
            question="Show me all products",
            schema={"index_name": "products", "fields": {"name": {"type": "text"}}}
        )
        assert request.question == "Show me all products"
        assert request.database_type == "elasticsearch"

    def test_question_explanation_request_empty_question(self):
        """Test QuestionExplanationRequest with empty question (covers lines 853-855)."""
        with pytest.raises(ValueError, match="String should have at least 1 character"):
            QuestionExplanationRequest(
                question="",
                schema={"index_name": "products", "fields": {"name": {"type": "text"}}}
            )

    def test_question_explanation_request_whitespace_question(self):
        """Test QuestionExplanationRequest with whitespace-only question (covers line 854)."""
        with pytest.raises(ValueError, match="Question cannot be empty or whitespace"):
            QuestionExplanationRequest(
                question="   ",
                schema={"index_name": "products", "fields": {"name": {"type": "text"}}}
            )

    def test_question_explanation_request_invalid_database_type(self):
        """Test QuestionExplanationRequest with invalid database type (covers lines 873-876)."""
        with pytest.raises(ValueError, match="only supports 'elasticsearch'"):
            QuestionExplanationRequest(
                question="Show me all products",
                database_type="postgresql",
                schema={"index_name": "products", "fields": {"name": {"type": "text"}}}
            )

    def test_question_explanation_request_invalid_schema(self):
        """Test QuestionExplanationRequest with invalid schema (covers lines 893-895)."""
        with pytest.raises(ValueError, match="Input should be a valid dictionary"):
            QuestionExplanationRequest(
                question="Show me all products",
                schema="invalid"
            )


@pytest.mark.unit
class TestResponseSchemas:
    """Unit tests for response schema validation."""

    def test_nlp_query_response_valid(self):
        """Test valid NLPQueryResponse creation."""
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.SQL_GENERATION,
            sql_query="SELECT * FROM users",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.query_type == "sql_generation"
        assert response.sql_query == "SELECT * FROM users"

    def test_query_validation_response_valid(self):
        """Test valid QueryValidationResponse creation."""
        response = QueryValidationResponse(
            success=True,
            valid=True,
            status=ValidationStatus.VALID,
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.valid is True
        assert response.status == "valid"

    def test_query_explanation_response_valid(self):
        """Test valid QueryExplanationResponse creation."""
        response = QueryExplanationResponse(
            success=True,
            explanation="This query selects all users",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.explanation == "This query selects all users"

    def test_schema_analysis_response_valid(self):
        """Test valid SchemaAnalysisResponse creation."""
        response = SchemaAnalysisResponse(
            success=True,
            analysis_result={"total_tables": 2},
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.analysis_result["total_tables"] == 2

    def test_query_refinement_response_valid(self):
        """Test valid QueryRefinementResponse creation."""
        response = QueryRefinementResponse(
            success=True,
            original_sql="SELECT * FROM users",
            refined_sql="SELECT * FROM users WHERE active = true",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.original_sql == "SELECT * FROM users"
        assert response.refined_sql == "SELECT * FROM users WHERE active = true"

    def test_nlp_api_response_valid(self):
        """Test valid NLPApiResponse creation."""
        response = NLPApiResponse(
            success=True,
            message="Query generated successfully",
            data={"query": "SELECT * FROM users"}
        )
        assert response.success is True
        assert response.message == "Query generated successfully"
        assert response.data["query"] == "SELECT * FROM users"

    def test_model_config_validation_response_valid(self):
        """Test valid ModelConfigValidationResponse creation."""
        response = ModelConfigValidationResponse(
            success=True,
            valid=True,
            message="API key validated successfully"
        )
        assert response.success is True
        assert response.valid is True
        assert response.message == "API key validated successfully"

    def test_question_explanation_response_valid(self):
        """Test valid QuestionExplanationResponse creation."""
        response = QuestionExplanationResponse(
            success=True,
            explanation="The user wants to search for products",
            required_fields=["name"],
            allowed_operations=["SEARCH"],
            operation_type="SEARCH",
            guidelines="Use a match query for the name field",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.explanation == "The user wants to search for products"
        assert "name" in response.required_fields
        assert "SEARCH" in response.allowed_operations
        assert response.operation_type == "SEARCH"