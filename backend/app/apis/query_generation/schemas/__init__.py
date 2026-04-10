"""
Query Generation Schemas Package

This package contains all Pydantic models organized by type:
- enums: Enum types (NLPProvider, QueryType, ValidationStatus)
- requests: Request models for API endpoints
- responses: Response models for API endpoints  
- internal: Internal data structures (NLPQueryLogData)

For backward compatibility, this __init__.py re-exports everything.
"""

# Import enums
from app.apis.query_generation.schemas.enums import (
    NLPProvider,
    QueryType,
    ValidationStatus,
)
# Import internal
from app.apis.query_generation.schemas.internal import (
    NLPQueryLogData,
    CoreWorkflowInput,
)
# Import requests
from app.apis.query_generation.schemas.requests import (
    ModelConfig,
    NLPQueryRequest,
    QueryValidationRequest,
    QueryExplanationRequest,
    SchemaAnalysisRequest,
    QueryRefinementRequest,
    GenerateAndExecuteRequest,
    GenerateQueryRequest,
    ManualExecuteRequest,
    ManualExecuteQueryRequest,
    ModelConfigValidationRequest,
    QuestionExplanationRequest,
)
# Import responses
from app.apis.query_generation.schemas.responses import (
    NLPQueryResponse,
    QueryValidationResponse,
    QueryExplanationResponse,
    SchemaAnalysisResponse,
    QueryRefinementResponse,
    NLPApiResponse,
    ModelConfigValidationResponse,
    QuestionExplanationResponse,
)

# Re-export everything for backward compatibility
__all__ = [
    # Enums
    "NLPProvider",
    "QueryType",
    "ValidationStatus",
    # Requests
    "ModelConfig",
    "NLPQueryRequest",
    "QueryValidationRequest",
    "QueryExplanationRequest",
    "SchemaAnalysisRequest",
    "QueryRefinementRequest",
    "GenerateAndExecuteRequest",
    "GenerateQueryRequest",
    "ManualExecuteRequest",
    "ManualExecuteQueryRequest",
    "ModelConfigValidationRequest",
    "QuestionExplanationRequest",
    # Responses
    "NLPQueryResponse",
    "QueryValidationResponse",
    "QueryExplanationResponse",
    "SchemaAnalysisResponse",
    "QueryRefinementResponse",
    "NLPApiResponse",
    "ModelConfigValidationResponse",
    "QuestionExplanationResponse",
    # Internal
    "NLPQueryLogData",
    "CoreWorkflowInput",
]
