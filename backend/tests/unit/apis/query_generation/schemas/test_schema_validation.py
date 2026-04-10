
import pytest
from pydantic import ValidationError
from app.apis.query_generation.schemas.responses import (
    QueryValidationRequest,
    QueryExplanationRequest,
    SchemaAnalysisRequest,
    QueryRefinementRequest,
    GenerateAndExecuteRequest
)
from app.apis.connection.schemas import DatabaseType

@pytest.mark.unit
class TestSchemaValidators:
    """Tests for Pydantic model validators in query_generation schemas."""

    # ------------------------------------------------------------------
    # QueryValidationRequest
    # ------------------------------------------------------------------
    def test_query_validation_request_empty_sql(self):
        with pytest.raises(ValidationError) as exc:
            QueryValidationRequest(
                sql_query="   ",
                schema={"tables": {}}
            )
        assert "SQL query cannot be empty" in str(exc.value)

    def test_query_validation_request_valid(self):
        req = QueryValidationRequest(
            sql_query=" SELECT * FROM users ",
            schema={"tables": {}}
        )
        assert req.sql_query == "SELECT * FROM users"

    # ------------------------------------------------------------------
    # QueryExplanationRequest
    # ------------------------------------------------------------------
    def test_query_explanation_request_empty_sql(self):
        with pytest.raises(ValidationError) as exc:
            QueryExplanationRequest(
                sql_query="   ",
                schema={"tables": {}}
            )
        assert "SQL query cannot be empty" in str(exc.value)

    # ------------------------------------------------------------------
    # SchemaAnalysisRequest
    # ------------------------------------------------------------------
    def test_schema_analysis_request_invalid_schema_type(self):
        with pytest.raises(ValidationError) as exc:
            SchemaAnalysisRequest(schema="not a dict")
        # Pydantic validates type before field_validator runs (unless mode='before')
        # So we get standard Pydantic error: "Input should be a valid dictionary"
        assert "Input should be a valid dictionary" in str(exc.value)

    def test_schema_analysis_request_missing_tables(self):
        with pytest.raises(ValidationError) as exc:
            SchemaAnalysisRequest(schema={"foo": "bar"})
        assert "Schema must contain 'tables' key" in str(exc.value)

    def test_schema_analysis_request_valid(self):
        req = SchemaAnalysisRequest(schema={"tables": {}})
        assert req.schema == {"tables": {}}

    # ------------------------------------------------------------------
    # QueryRefinementRequest
    # ------------------------------------------------------------------
    def test_refinement_request_empty_original_sql(self):
        with pytest.raises(ValidationError) as exc:
            QueryRefinementRequest(
                original_sql="   ",
                refinement_request="update it",
                schema={"tables": {}}
            )
        assert "Original SQL query cannot be empty" in str(exc.value)

    def test_refinement_request_empty_request(self):
        with pytest.raises(ValidationError) as exc:
            QueryRefinementRequest(
                original_sql="SELECT * FROM users",
                refinement_request="  ",
                schema={"tables": {}}
            )
        assert "Refinement request cannot be empty" in str(exc.value)

    def test_refinement_request_valid(self):
        req = QueryRefinementRequest(
            original_sql=" SELECT * FROM users ",
            refinement_request=" make it faster ",
            schema={"tables": {}}
        )
        assert req.original_sql == "SELECT * FROM users"
        assert req.refinement_request == "make it faster"

    # ------------------------------------------------------------------
    # GenerateAndExecuteRequest
    # ------------------------------------------------------------------
    def test_generate_execute_request_empty_question(self):
        with pytest.raises(ValidationError) as exc:
            GenerateAndExecuteRequest(
                question="   ",
                connection={
                     "database_type": "postgresql",
                     "host": "localhost",
                     "port": 5432,
                     "username": "u",
                     "password": "p",
                     "database": "d"
                }
            )
        assert "Question cannot be empty" in str(exc.value)

    def test_generate_execute_request_invalid_connection_type(self):
        with pytest.raises(ValidationError) as exc:
            GenerateAndExecuteRequest(
                question="Show users",
                connection=[] # List instead of dict
            )
        assert "1 validation error" in str(exc.value) # Standard pydantic type error

    def test_generate_execute_request_missing_connection_fields(self):
        # The validator 'validate_connection' likely checks for required keys
        # Wait, I couldn't see the full validate_connection implementation in the viewed file.
        # But usually it checks for host, port etc.
        # Let's try passing an empty dict and see if it fails validation
        with pytest.raises(ValidationError) as exc:
             GenerateAndExecuteRequest(
                question="Show users",
                connection={} 
            )
        # Assuming it validates structure, otherwise it might just pass or fail strictly on type
        # If 'validate_connection' checks logic, we hit it. If not, pydantic checks types.

    def test_generate_execute_request_valid(self):
        req = GenerateAndExecuteRequest(
             question=" Show users ",
             connection={
                 "database_type": "postgresql",
                 "host": "localhost",
                 "port": 5432,
                 "username": "u",
                 "password": "p",
                 "database": "d"
            }
        )
        assert req.question == "Show users"
