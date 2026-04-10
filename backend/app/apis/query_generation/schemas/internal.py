"""
Internal Data Structures for Query Generation

This module contains internal data classes and structures used within
the query generation module but not exposed as API models.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, TYPE_CHECKING

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.schemas.enums import NLPProvider, QueryType

if TYPE_CHECKING:
    from app.apis.query_generation.utils.model_config import AIModelConfig
else:
    # Import at runtime to avoid circular dependency
    try:
        from app.apis.query_generation.utils.model_config import AIModelConfig
    except ImportError:
        AIModelConfig = Any  # Fallback for type hints


@dataclass
class NLPQueryLogData:
    """Data class for NLP query logging parameters.
    
    Attributes:
        session_id: Optional session identifier for tracking.
        query_type: Type of NLP query operation.
        provider: NLP provider used (groq, gemini, openai).
        input_text: User's input text (truncated to 2000 chars).
        database_type: Type of database queried.
        schema_snapshot: Optional schema snapshot at time of query.
        output_text: Generated output text (truncated to 2000 chars).
        success: Whether the operation succeeded.
        confidence_score: Optional confidence score (0.0-1.0).
        processing_time_ms: Processing time in milliseconds.
        tokens_used: Total tokens consumed.
        prompt_tokens: Tokens used in prompt.
        completion_tokens: Tokens used in completion.
        estimated_cost: Estimated API cost in USD.
        error_message: Optional error message if failed.
        metadata: Optional additional metadata dictionary.
    """
    session_id: Optional[str] = None
    query_type: QueryType = None
    provider: NLPProvider = None
    input_text: str = ""
    database_type: Optional[str] = None
    schema_snapshot: Optional[Dict[str, Any]] = None
    output_text: Optional[str] = None
    success: bool = True
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    tokens_used: Optional[int] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    estimated_cost: Optional[float] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class CoreWorkflowInput:
    """
    Standardized input for core query workflow.

    This is the "contract" between adapters (input layer) and core workflow
    (business logic layer). All adapters convert their specific input formats
    into this standardized structure.

    Attributes:
        question: Natural language question from user.
        provider: AI provider name (groq, gemini, openai).
        model_config: Optional AI model configuration.
        conn_request: Database connection request object.
        schema: Database schema information.
        limit: Maximum rows to return.
        request_id: Unique request identifier for logging.
        start_time: Request start timestamp.
        temp_file_path: Optional temporary file path (SQLite only).
        file_info: Optional file metadata (SQLite only).
        analysis_results: Optional question analysis results (Elasticsearch only).
    """
    question: str
    provider: str
    model_config: Optional["AIModelConfig"]
    conn_request: DatabaseConnectionRequest
    schema: Dict[str, Any]
    limit: int
    request_id: str
    start_time: datetime
    temp_file_path: Optional[str] = None
    file_info: Optional[Dict[str, Any]] = None
    analysis_results: Optional[Dict[str, Any]] = None
