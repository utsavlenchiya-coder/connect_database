"""
Unit tests for app.apis.query_generation.schemas.responses module.

Tests Pydantic models and their validators.
"""

import pytest
from pydantic import ValidationError
from app.apis.query_generation.schemas.responses import (
    QueryValidationRequest,
    QueryExplanationRequest,
    SchemaAnalysisRequest,
    QueryRefinementRequest,
    GenerateAndExecuteRequest,
    ManualExecuteRequest,
    ModelConfigValidationRequest,
    NLPApiResponse,
    NLPQueryResponse,
    QueryValidationResponse,
    QueryExplanationResponse,
    SchemaAnalysisResponse,
    QueryRefinementResponse,
    ModelConfigValidationResponse,
    QuestionExplanationResponse
)
from app.apis.query_generation.schemas.enums import NLPProvider, QueryType, ValidationStatus


@pytest.mark.unit
class TestQueryValidationRequest:
    """Unit tests for QueryValidationRequest model."""

    def test_valid_request(self):
        """Test creating a valid QueryValidationRequest."""
        request = QueryValidationRequest(
            sql_query="SELECT * FROM users WHERE id = 1;",
            database_type="postgresql",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}},
            provider=NLPProvider.GEMINI
        )
        assert request.sql_query == "SELECT * FROM users WHERE id = 1;"
        assert request.database_type == "postgresql"
        assert request.provider == NLPProvider.GEMINI

    def test_empty_sql_query_validation(self):
        """Test that empty SQL query raises validation error."""
        with pytest.raises(ValidationError):
            QueryValidationRequest(
                sql_query="",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_whitespace_sql_query_validation(self):
        """Test that whitespace-only SQL query raises validation error."""
        with pytest.raises(ValidationError):
            QueryValidationRequest(
                sql_query="   ",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_query_validation_request_sql_empty(self):
        """Test QueryValidationRequest with empty SQL query."""
        with pytest.raises(ValidationError):
            QueryValidationRequest(
                sql_query="   ",
                database_type="postgresql",
                schema={"tables": {}}
            )


@pytest.mark.unit
class TestQueryExplanationRequest:
    """Unit tests for QueryExplanationRequest model."""

    def test_valid_request(self):
        """Test creating a valid QueryExplanationRequest."""
        request = QueryExplanationRequest(
            sql_query="SELECT * FROM users WHERE id = 1;",
            database_type="postgresql",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}},
            provider=NLPProvider.GEMINI
        )
        assert request.sql_query == "SELECT * FROM users WHERE id = 1;"
        assert request.database_type == "postgresql"
        assert request.provider == NLPProvider.GEMINI

    def test_empty_sql_query_validation(self):
        """Test that empty SQL query raises validation error."""
        with pytest.raises(ValidationError):
            QueryExplanationRequest(
                sql_query="",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_whitespace_sql_query_validation(self):
        """Test that whitespace-only SQL query raises validation error."""
        with pytest.raises(ValidationError):
            QueryExplanationRequest(
                sql_query="   ",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_query_explanation_request_sql_empty(self):
        """Test QueryExplanationRequest with empty SQL query."""
        with pytest.raises(ValidationError):
            QueryExplanationRequest(
                sql_query="",
                database_type="postgresql",
                schema={"tables": {}}
            )


@pytest.mark.unit
class TestSchemaAnalysisRequest:
    """Unit tests for SchemaAnalysisRequest model."""

    def test_valid_request(self):
        """Test creating a valid SchemaAnalysisRequest."""
        request = SchemaAnalysisRequest(
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}},
            database_type="postgresql",
            provider=NLPProvider.GEMINI
        )
        assert request.database_type == "postgresql"
        assert request.provider == NLPProvider.GEMINI

    def test_schema_without_tables_validation(self):
        """Test that schema without tables key raises validation error."""
        with pytest.raises(ValidationError):
            SchemaAnalysisRequest(
                schema={"columns": {}},
                database_type="postgresql"
            )

    def test_non_dict_schema_validation(self):
        """Test that non-dict schema raises validation error."""
        with pytest.raises(ValidationError):
            SchemaAnalysisRequest(
                schema="not a dict",
                database_type="postgresql"
            )

    def test_schema_analysis_schema_not_dict(self):
        """Test SchemaAnalysisRequest with non-dict schema."""
        with pytest.raises(ValidationError):
            SchemaAnalysisRequest(schema="invalid")

    def test_schema_analysis_schema_missing_tables(self):
        """Test SchemaAnalysisRequest with schema missing tables key."""
        with pytest.raises(ValidationError):
            SchemaAnalysisRequest(schema={"columns": {}})


@pytest.mark.unit
class TestQueryRefinementRequest:
    """Unit tests for QueryRefinementRequest model."""

    def test_valid_request(self):
        """Test creating a valid QueryRefinementRequest."""
        request = QueryRefinementRequest(
            original_sql="SELECT * FROM users;",
            refinement_request="Add WHERE clause for active users",
            database_type="postgresql",
            schema={"tables": {"users": {"columns": {"id": {"data_type": "integer"}}}}},
            provider=NLPProvider.GEMINI
        )
        assert request.original_sql == "SELECT * FROM users;"
        assert request.refinement_request == "Add WHERE clause for active users"
        assert request.database_type == "postgresql"
        assert request.provider == NLPProvider.GEMINI

    def test_empty_original_sql_validation(self):
        """Test that empty original SQL raises validation error."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="",
                refinement_request="Add filter",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_whitespace_original_sql_validation(self):
        """Test that whitespace-only original SQL raises validation error."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="   ",
                refinement_request="Add filter",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_empty_refinement_request_validation(self):
        """Test that empty refinement request raises validation error."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="SELECT * FROM users;",
                refinement_request="",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_whitespace_refinement_request_validation(self):
        """Test that whitespace-only refinement request raises validation error."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="SELECT * FROM users;",
                refinement_request="   ",
                database_type="postgresql",
                schema={"tables": {}}
            )

    def test_query_refinement_original_sql_empty(self):
        """Test QueryRefinementRequest with empty original SQL."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="   ",
                refinement_request="add where",
                schema={"tables": {}}
            )

    def test_query_refinement_request_empty(self):
        """Test QueryRefinementRequest with empty refinement request."""
        with pytest.raises(ValidationError):
            QueryRefinementRequest(
                original_sql="SELECT * FROM users",
                refinement_request="   ",
                schema={"tables": {}}
            )


@pytest.mark.unit
class TestGenerateAndExecuteRequest:
    """Unit tests for GenerateAndExecuteRequest model."""

    def test_valid_request(self):
        """Test creating a valid GenerateAndExecuteRequest."""
        request = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "user",
                "password": "pass",
                "database": "testdb"
            },
            question="Show me all users",
            limit=100,
            provider=NLPProvider.GEMINI,
            use_few_shot=True
        )
        assert request.question == "Show me all users"
        assert request.limit == 100
        assert request.provider == NLPProvider.GEMINI
        assert request.use_few_shot is True

    def test_empty_question_validation(self):
        """Test that empty question raises validation error."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "testdb"
                },
                question=""
            )

    def test_whitespace_question_validation(self):
        """Test that whitespace-only question raises validation error."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "testdb"
                },
                question="   "
            )

    def test_connection_missing_required_field(self):
        """Test that connection missing required field raises validation error."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "username": "user",
                    "database": "testdb"
                },
                question="Show me all users"
            )

    def test_generate_and_execute_question_empty(self):
        """Test GenerateAndExecuteRequest with empty question."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "u",
                    "database": "db"
                },
                question="   "
            )

    def test_generate_and_execute_connection_missing_field(self):
        """Test GenerateAndExecuteRequest with connection missing field."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "host": "localhost",
                    "username": "u",
                    "database": "db"
                },
                question="valid question"
            )


@pytest.mark.unit
class TestManualExecuteRequest:
    """Unit tests for ManualExecuteRequest model."""

    def test_valid_request(self):
        """Test creating a valid ManualExecuteRequest."""
        request = ManualExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "user",
                "password": "pass",
                "database": "testdb"
            }
        )
        assert request.connection["database_type"] == "postgresql"
        assert request.connection["host"] == "localhost"

    def test_connection_missing_required_field(self):
        """Test that connection missing required field raises validation error."""
        with pytest.raises(ValidationError):
            ManualExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "username": "user",
                    "database": "testdb"
                }
            )

    def test_manual_execute_connection_missing_field(self):
        """Test ManualExecuteRequest with connection missing field."""
        with pytest.raises(ValidationError):
            ManualExecuteRequest(
                connection={
                    "host": "localhost",
                    "username": "u",
                    "database": "db"
                }
            )


@pytest.mark.unit
class TestModelConfigValidationRequest:
    """Unit tests for ModelConfigValidationRequest model."""

    def test_valid_request(self):
        """Test creating a valid ModelConfigValidationRequest."""
        request = ModelConfigValidationRequest(
            provider="groq",
            model_name="meta-llama/llama-4-scout-17b-16e-instruct",
            api_key="sk-1234567890123456789012345678901234567890"
        )
        assert request.provider == "groq"
        assert request.model_name == "meta-llama/llama-4-scout-17b-16e-instruct"
        assert request.api_key == "sk-1234567890123456789012345678901234567890"

    def test_invalid_provider_validation(self):
        """Test that invalid provider raises validation error."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="invalid_provider",
                model_name="model",
                api_key="sk-1234567890123456789012345678901234567890"
            )

    def test_provider_case_insensitive(self):
        """Test that provider validation is case insensitive."""
        request = ModelConfigValidationRequest(
            provider="GROQ",
            model_name="model",
            api_key="sk-1234567890123456789012345678901234567890"
        )
        assert request.provider == "groq"

    def test_empty_api_key_validation(self):
        """Test that empty API key raises validation error."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="model",
                api_key=""
            )

    def test_whitespace_api_key_validation(self):
        """Test that whitespace-only API key raises validation error."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="model",
                api_key="   "
            )

    def test_short_api_key_validation(self):
        """Test that API key shorter than 10 characters raises validation error."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="model",
                api_key="short"
            )

    def test_model_config_invalid_provider(self):
        """Test ModelConfigValidationRequest with invalid provider."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="invalid",
                model_name="model",
                api_key="1234567890123456789012345678901234567890"
            )

    def test_model_config_api_key_empty(self):
        """Test ModelConfigValidationRequest with empty API key."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="model",
                api_key=""
            )

    def test_model_config_api_key_none(self):
        """Test ModelConfigValidationRequest with whitespace API key."""
        with pytest.raises(ValidationError):
            ModelConfigValidationRequest(
                provider="groq",
                model_name="model",
                api_key="   "
            )


@pytest.mark.unit
class TestResponseModels:
    """Unit tests for response models."""

    def test_nlp_query_response(self):
        """Test creating NLPQueryResponse."""
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.SQL_GENERATION,
            sql_query="SELECT * FROM users;",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.query_type == QueryType.SQL_GENERATION
        assert response.sql_query == "SELECT * FROM users;"
        assert response.provider == NLPProvider.GEMINI

    def test_query_validation_response(self):
        """Test creating QueryValidationResponse."""
        response = QueryValidationResponse(
            success=True,
            valid=True,
            status=ValidationStatus.VALID,
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.valid is True
        assert response.status == ValidationStatus.VALID
        assert response.provider == NLPProvider.GEMINI

    def test_query_validation_response_confidence_too_high(self):
        """Test QueryValidationResponse with confidence too high."""
        with pytest.raises(ValidationError):
            QueryValidationResponse(
                success=True,
                valid=True,
                status=ValidationStatus.VALID,
                confidence=2.0,
                provider=NLPProvider.GROQ
            )

    def test_query_validation_response_confidence_negative(self):
        """Test QueryValidationResponse with negative confidence."""
        with pytest.raises(ValidationError):
            QueryValidationResponse(
                success=True,
                valid=True,
                status=ValidationStatus.VALID,
                confidence=-0.1,
                provider=NLPProvider.GROQ
            )

    def test_query_explanation_response(self):
        """Test creating QueryExplanationResponse."""
        response = QueryExplanationResponse(
            success=True,
            explanation="This query selects all users",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.explanation == "This query selects all users"
        assert response.provider == NLPProvider.GEMINI

    def test_query_explanation_complexity_too_high(self):
        """Test QueryExplanationResponse with complexity score too high."""
        with pytest.raises(ValidationError):
            QueryExplanationResponse(
                success=True,
                explanation="test",
                complexity_score=1.5,
                provider=NLPProvider.GROQ
            )

    def test_query_explanation_complexity_negative(self):
        """Test QueryExplanationResponse with negative complexity score."""
        with pytest.raises(ValidationError):
            QueryExplanationResponse(
                success=True,
                explanation="test",
                complexity_score=-0.1,
                provider=NLPProvider.GROQ
            )

    def test_schema_analysis_response(self):
        """Test creating SchemaAnalysisResponse."""
        response = SchemaAnalysisResponse(
            success=True,
            analysis_result={"total_tables": 2},
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.analysis_result == {"total_tables": 2}
        assert response.provider == NLPProvider.GEMINI

    def test_schema_analysis_response_minimal(self):
        """Test SchemaAnalysisResponse with minimal fields."""
        resp = SchemaAnalysisResponse(
            success=True,
            analysis_result={"tables": 1},
            provider=NLPProvider.GROQ
        )
        assert resp.analysis_result["tables"] == 1

    def test_query_refinement_response(self):
        """Test creating QueryRefinementResponse."""
        response = QueryRefinementResponse(
            success=True,
            original_sql="SELECT * FROM users;",
            refined_sql="SELECT * FROM users WHERE active = true;",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.original_sql == "SELECT * FROM users;"
        assert response.refined_sql == "SELECT * FROM users WHERE active = true;"
        assert response.provider == NLPProvider.GEMINI

    def test_query_refinement_response_basic(self):
        """Test QueryRefinementResponse basic creation."""
        resp = QueryRefinementResponse(
            success=True,
            original_sql="SELECT 1",
            refined_sql="SELECT 1",
            provider=NLPProvider.GROQ
        )
        assert resp.success

    def test_model_config_validation_response(self):
        """Test creating ModelConfigValidationResponse."""
        response = ModelConfigValidationResponse(
            success=True,
            valid=True,
            message="Validation successful"
        )
        assert response.success is True
        assert response.valid is True
        assert response.message == "Validation successful"

    def test_nlp_api_response(self):
        """Test creating NLPApiResponse."""
        response = NLPApiResponse(
            success=True,
            message="Success",
            data={"result": "test"}
        )
        assert response.success is True
        assert response.message == "Success"
        assert response.data == {"result": "test"}

    def test_nlp_api_response_minimal(self):
        """Test NLPApiResponse with minimal success case."""
        resp = NLPApiResponse(success=True, message="ok")
        assert resp.success is True

    def test_question_explanation_response(self):
        """Test creating QuestionExplanationResponse."""
        response = QuestionExplanationResponse(
            success=True,
            explanation="Test explanation",
            required_fields=["field1"],
            field_types={"field1": "text"},
            allowed_operations=["SEARCH"],
            operation_type="SEARCH",
            guidelines="Test guidelines",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.explanation == "Test explanation"
        assert response.required_fields == ["field1"]
        assert response.field_types == {"field1": "text"}
        assert response.allowed_operations == ["SEARCH"]
        assert response.operation_type == "SEARCH"
        assert response.guidelines == "Test guidelines"
        assert response.provider == NLPProvider.GEMINI

    def test_question_explanation_response_basic(self):
        """Test QuestionExplanationResponse basic instantiation."""
        resp = QuestionExplanationResponse(
            success=True,
            explanation="test",
            operation_type="SEARCH",
            guidelines="use range",
            provider=NLPProvider.GROQ
        )
        assert resp.operation_type == "SEARCH"

    def test_generate_and_execute_request_with_model_config(self):
        """Test GenerateAndExecuteRequest with model config."""
        from app.apis.query_generation.schemas.requests import ModelConfig
        model_config = ModelConfig(provider="groq", model_name="test-model", api_key="sk-1234567890123456789012345678901234567890")
        request = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "user",
                "password": "pass",
                "database": "testdb"
            },
            question="Show me all users",
            model_config=model_config  # Use the alias
        )
        assert request.question == "Show me all users"
        assert request.ai_model_config.provider == "groq"
        assert request.ai_model_config.model_name == "test-model"

    def test_generate_and_execute_request_limit_bounds(self):
        """Test GenerateAndExecuteRequest with limit bounds."""
        # Test minimum limit
        request_min = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "testdb"
            },
            question="Show me all users",
            limit=1
        )
        assert request_min.limit == 1

        # Test maximum limit
        request_max = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "testdb"
            },
            question="Show me all users",
            limit=1000
        )
        assert request_max.limit == 1000

    def test_generate_and_execute_request_invalid_limit(self):
        """Test GenerateAndExecuteRequest with invalid limit."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "testdb"
                },
                question="Show me all users",
                limit=0  # Below minimum
            )

        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "testdb"
                },
                question="Show me all users",
                limit=1001  # Above maximum
            )

    def test_generate_and_execute_request_long_question(self):
        """Test GenerateAndExecuteRequest with maximum length question."""
        long_question = "A" * 5000  # Maximum allowed length
        request = GenerateAndExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "username": "user",
                "database": "testdb"
            },
            question=long_question
        )
        assert request.question == long_question

    def test_generate_and_execute_request_question_too_long(self):
        """Test GenerateAndExecuteRequest with question exceeding maximum length."""
        with pytest.raises(ValidationError):
            GenerateAndExecuteRequest(
                connection={
                    "database_type": "postgresql",
                    "host": "localhost",
                    "username": "user",
                    "database": "testdb"
                },
                question="A" * 5001  # Exceeds maximum
            )

    def test_manual_execute_request_valid_connection(self):
        """Test ManualExecuteRequest with valid connection."""
        request = ManualExecuteRequest(
            connection={
                "database_type": "postgresql",
                "host": "localhost",
                "port": 5432,
                "username": "user",
                "password": "pass",
                "database": "testdb"
            }
        )
        assert request.connection["database_type"] == "postgresql"
        assert request.connection["host"] == "localhost"
        assert request.connection["port"] == 5432

    def test_model_config_validation_request_valid_api_key(self):
        """Test ModelConfigValidationRequest with valid API key."""
        request = ModelConfigValidationRequest(
            provider="groq",
            model_name="meta-llama/llama-4-scout-17b-16e-instruct",
            api_key="sk-12345678901234567890123456789012345678901234567890"  # 60 chars
        )
        assert request.provider == "groq"
        assert request.api_key == "sk-12345678901234567890123456789012345678901234567890"

    def test_model_config_validation_request_provider_uppercase(self):
        """Test ModelConfigValidationRequest with uppercase provider."""
        request = ModelConfigValidationRequest(
            provider="GROQ",
            model_name="model",
            api_key="sk-1234567890123456789012345678901234567890"
        )
        assert request.provider == "groq"  # Should be lowercased

    def test_model_config_validation_request_provider_mixed_case(self):
        """Test ModelConfigValidationRequest with mixed case provider."""
        request = ModelConfigValidationRequest(
            provider="GeMiNi",
            model_name="model",
            api_key="sk-1234567890123456789012345678901234567890"
        )
        assert request.provider == "gemini"  # Should be lowercased

    def test_query_validation_response_with_issues(self):
        """Test QueryValidationResponse with validation issues."""
        response = QueryValidationResponse(
            success=True,
            valid=False,
            status=ValidationStatus.INVALID,
            issues=["Syntax error", "Missing table"],
            suggestions=["Check SQL syntax", "Verify table name"],
            confidence=0.3,
            validation_details={"syntax_valid": False, "table_exists": False},
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.valid is False
        assert response.status == ValidationStatus.INVALID
        assert len(response.issues) == 2
        assert len(response.suggestions) == 2
        assert response.confidence == 0.3

    def test_query_explanation_response_with_complexity(self):
        """Test QueryExplanationResponse with complexity analysis."""
        response = QueryExplanationResponse(
            success=True,
            explanation="Complex JOIN query",
            query_components={
                "tables": ["users", "orders", "products"],
                "operations": ["SELECT", "JOIN", "WHERE", "GROUP BY"],
                "aggregations": ["COUNT", "SUM"]
            },
            complexity_score=0.8,
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.complexity_score == 0.8
        assert "tables" in response.query_components
        assert "operations" in response.query_components

    def test_schema_analysis_response_with_relationships(self):
        """Test SchemaAnalysisResponse with relationship analysis."""
        response = SchemaAnalysisResponse(
            success=True,
            analysis_result={"total_tables": 3, "total_columns": 15},
            relationships=[
                {
                    "from_table": "orders",
                    "from_column": "user_id",
                    "to_table": "users",
                    "to_column": "id",
                    "relationship_type": "foreign_key"
                },
                {
                    "from_table": "order_items",
                    "from_column": "order_id",
                    "to_table": "orders",
                    "to_column": "id",
                    "relationship_type": "foreign_key"
                }
            ],
            data_types=["integer", "varchar", "timestamp"],
            constraints=["primary_key", "foreign_key", "not_null"],
            performance_notes=["Consider indexing foreign key columns"],
            business_logic=["Orders belong to users", "Order items belong to orders"],
            common_patterns=["User-Order relationship", "Order-OrderItem relationship"],
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert len(response.relationships) == 2
        assert len(response.data_types) == 3
        assert len(response.performance_notes) == 1

    def test_query_refinement_response_with_validation(self):
        """Test QueryRefinementResponse with validation results."""
        response = QueryRefinementResponse(
            success=True,
            original_sql="SELECT * FROM users;",
            refined_sql="SELECT id, name FROM users WHERE active = true;",
            refinement_notes=["Added WHERE clause", "Selected specific columns"],
            validation_result={
                "valid": True,
                "issues": [],
                "suggestions": ["Consider adding ORDER BY"]
            },
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.original_sql == "SELECT * FROM users;"
        assert response.refined_sql == "SELECT id, name FROM users WHERE active = true;"
        assert len(response.refinement_notes) == 2
        assert response.validation_result["valid"] is True

    def test_nlp_api_response_with_error(self):
        """Test NLPApiResponse with error details."""
        response = NLPApiResponse(
            success=False,
            message="Processing failed",
            error="Invalid input format",
            error_code="VALIDATION_ERROR",
            processing_time_ms=150.5
        )
        assert response.success is False
        assert response.message == "Processing failed"
        assert response.error == "Invalid input format"
        assert response.error_code == "VALIDATION_ERROR"
        assert response.processing_time_ms == 150.5

    def test_nlp_query_response_with_schema_analysis(self):
        """Test NLPQueryResponse with schema analysis result."""
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.SCHEMA_ANALYSIS,
            analysis_result={"table_count": 5, "relationship_count": 4},
            provider=NLPProvider.GEMINI,
            processing_metadata={
                "attempts": 1,
                "used_cache": False,
                "processing_time": 200.0
            }
        )
        assert response.success is True
        assert response.query_type == QueryType.SCHEMA_ANALYSIS
        assert response.analysis_result["table_count"] == 5
        assert response.processing_metadata["attempts"] == 1

    def test_nlp_query_response_with_validation(self):
        """Test NLPQueryResponse with validation result."""
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.QUERY_VALIDATION,
            validation_result={"valid": True, "score": 0.95},
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.query_type == QueryType.QUERY_VALIDATION
        assert response.validation_result["valid"] is True

    def test_nlp_query_response_with_explanation(self):
        """Test NLPQueryResponse with explanation result."""
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.QUERY_EXPLANATION,
            explanation="This query retrieves user information",
            provider=NLPProvider.GEMINI
        )
        assert response.success is True
        assert response.query_type == QueryType.QUERY_EXPLANATION
        assert "user information" in response.explanation

    def test_nlp_query_response_comprehensive(self):
        """Test NLPQueryResponse with all fields populated."""
        from datetime import datetime, timezone
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.SQL_GENERATION,
            result={"test": "data"},
            sql_query="SELECT * FROM users;",
            explanation="Query explanation",
            validation_result={"valid": True},
            analysis_result={"tables": 5},
            provider=NLPProvider.GEMINI,
            processing_metadata={"attempts": 2},
            error_message=None,
            error_code=None,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.query_type == QueryType.SQL_GENERATION
        assert response.result == {"test": "data"}
        assert response.sql_query == "SELECT * FROM users;"
        assert response.explanation == "Query explanation"
        assert response.validation_result == {"valid": True}
        assert response.analysis_result == {"tables": 5}
        assert response.provider == NLPProvider.GEMINI
        assert response.processing_metadata == {"attempts": 2}
        assert response.error_message is None
        assert response.error_code is None

    def test_query_validation_response_comprehensive(self):
        """Test QueryValidationResponse with all fields populated."""
        from datetime import datetime, timezone
        response = QueryValidationResponse(
            success=True,
            valid=True,
            status=ValidationStatus.VALID,
            issues=["Minor issue"],
            suggestions=["Add index"],
            confidence=0.95,
            validation_details={"syntax": True},
            provider=NLPProvider.GEMINI,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.valid is True
        assert response.status == ValidationStatus.VALID
        assert response.issues == ["Minor issue"]
        assert response.suggestions == ["Add index"]
        assert response.confidence == 0.95
        assert response.validation_details == {"syntax": True}
        assert response.provider == NLPProvider.GEMINI

    def test_query_explanation_response_comprehensive(self):
        """Test QueryExplanationResponse with all fields populated."""
        from datetime import datetime, timezone
        response = QueryExplanationResponse(
            success=True,
            explanation="Detailed explanation",
            query_components={"tables": ["users"]},
            complexity_score=0.7,
            provider=NLPProvider.GEMINI,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.explanation == "Detailed explanation"
        assert response.query_components == {"tables": ["users"]}
        assert response.complexity_score == 0.7
        assert response.provider == NLPProvider.GEMINI

    def test_schema_analysis_response_comprehensive(self):
        """Test SchemaAnalysisResponse with all fields populated."""
        from datetime import datetime, timezone
        response = SchemaAnalysisResponse(
            success=True,
            analysis_result={"tables": 3},
            relationships=[{"type": "fk"}],
            data_types=["int", "varchar"],
            constraints=["pk"],
            performance_notes=["Add index"],
            business_logic=["Users have orders"],
            common_patterns=["JOIN tables"],
            provider=NLPProvider.GEMINI,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.analysis_result == {"tables": 3}
        assert response.relationships == [{"type": "fk"}]
        assert response.data_types == ["int", "varchar"]
        assert response.constraints == ["pk"]
        assert response.performance_notes == ["Add index"]
        assert response.business_logic == ["Users have orders"]
        assert response.common_patterns == ["JOIN tables"]
        assert response.provider == NLPProvider.GEMINI

    def test_query_refinement_response_comprehensive(self):
        """Test QueryRefinementResponse with all fields populated."""
        from datetime import datetime, timezone
        response = QueryRefinementResponse(
            success=True,
            original_sql="SELECT * FROM users;",
            refined_sql="SELECT * FROM users WHERE active = 1;",
            refinement_notes=["Added filter"],
            validation_result={"valid": True},
            provider=NLPProvider.GEMINI,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.original_sql == "SELECT * FROM users;"
        assert response.refined_sql == "SELECT * FROM users WHERE active = 1;"
        assert response.refinement_notes == ["Added filter"]
        assert response.validation_result == {"valid": True}
        assert response.provider == NLPProvider.GEMINI

    def test_model_config_validation_response_comprehensive(self):
        """Test ModelConfigValidationResponse with all fields populated."""
        response = ModelConfigValidationResponse(
            success=True,
            valid=True,
            message="Validation successful",
            details={"provider": "groq", "model": "test"}
        )
        assert response.success is True
        assert response.valid is True
        assert response.message == "Validation successful"
        assert response.details == {"provider": "groq", "model": "test"}

    def test_nlp_api_response_comprehensive(self):
        """Test NLPApiResponse with all fields populated."""
        from datetime import datetime, timezone
        response = NLPApiResponse(
            success=True,
            message="Success",
            data={"result": "data"},
            error=None,
            error_code=None,
            processing_time_ms=100.5,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.message == "Success"
        assert response.data == {"result": "data"}
        assert response.error is None
        assert response.error_code is None
        assert response.processing_time_ms == 100.5

    def test_question_explanation_response_comprehensive(self):
        """Test QuestionExplanationResponse with all fields populated."""
        from datetime import datetime, timezone
        response = QuestionExplanationResponse(
            success=True,
            explanation="Test explanation",
            required_fields=["field1", "field2"],
            field_types={"field1": "text", "field2": "keyword"},
            allowed_operations=["SEARCH", "AGGREGATION"],
            operation_type="SEARCH",
            guidelines="Detailed guidelines for query generation",
            query_structure_hints={"query_type": "match", "field": "field1"},
            provider=NLPProvider.GEMINI,
            timestamp=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        )
        assert response.success is True
        assert response.explanation == "Test explanation"
        assert response.required_fields == ["field1", "field2"]
        assert response.field_types == {"field1": "text", "field2": "keyword"}
        assert response.allowed_operations == ["SEARCH", "AGGREGATION"]
        assert response.operation_type == "SEARCH"
        assert response.guidelines == "Detailed guidelines for query generation"
        assert response.query_structure_hints == {"query_type": "match", "field": "field1"}
        assert response.provider == NLPProvider.GEMINI

    def test_response_models_default_values(self):
        """Test that response models have correct default values."""
        # Test NLPQueryResponse defaults
        response = NLPQueryResponse(
            success=True,
            query_type=QueryType.SQL_GENERATION,
            provider=NLPProvider.GEMINI
        )
        assert response.result is None
        assert response.sql_query is None
        assert response.explanation is None
        assert response.validation_result is None
        assert response.analysis_result is None
        assert response.processing_metadata == {}
        assert response.error_message is None
        assert response.error_code is None

        # Test QueryValidationResponse defaults
        val_response = QueryValidationResponse(
            success=True,
            valid=True,
            status=ValidationStatus.VALID,
            provider=NLPProvider.GEMINI
        )
        assert val_response.issues == []
        assert val_response.suggestions == []
        assert val_response.confidence == 1.0
        assert val_response.validation_details == {}

        # Test QueryExplanationResponse defaults
        exp_response = QueryExplanationResponse(
            success=True,
            explanation="test",
            provider=NLPProvider.GEMINI
        )
        assert exp_response.query_components == {}
        assert exp_response.complexity_score == 0.0

        # Test SchemaAnalysisResponse defaults
        schema_response = SchemaAnalysisResponse(
            success=True,
            analysis_result={},
            provider=NLPProvider.GEMINI
        )
        assert schema_response.relationships == []
        assert schema_response.data_types == []
        assert schema_response.constraints == []
        assert schema_response.performance_notes == []
        assert schema_response.business_logic == []
        assert schema_response.common_patterns == []

        # Test QueryRefinementResponse defaults
        ref_response = QueryRefinementResponse(
            success=True,
            original_sql="SELECT * FROM test;",
            refined_sql="SELECT * FROM test;",
            provider=NLPProvider.GEMINI
        )
        assert ref_response.refinement_notes == []
        assert ref_response.validation_result is None

        # Test NLPApiResponse defaults
        api_response = NLPApiResponse(
            success=True,
            message="test"
        )
        assert api_response.data is None
        assert api_response.error is None
        assert api_response.error_code is None
        assert api_response.processing_time_ms is None

        # Test QuestionExplanationResponse defaults
        qe_response = QuestionExplanationResponse(
            success=True,
            explanation="test",
            operation_type="SEARCH",
            guidelines="test",
            provider=NLPProvider.GEMINI
        )
        assert qe_response.required_fields == []
        assert qe_response.field_types == {}
        assert qe_response.allowed_operations == []
        assert qe_response.query_structure_hints == {}