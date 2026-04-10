import json
from app.apis.query_generation import schemas
from app.apis.query_generation.services.orchestrator import query_orchestration_service
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.deps import get_current_connection, get_ai_config
from app.apis.auth.schemas import AIKeyRequest
from typing import Optional
from app.core.response_helpers import get_request_id
from app.core.schemas import APIResponse
from app.database import get_db
from fastapi import APIRouter, Depends, UploadFile, File, Form, Request, status, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

# Rate Limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

router = APIRouter()


@router.post("/generate-and-execute", response_model=APIResponse)
@limiter.limit("5/minute")  # Prevent AI API cost explosion
async def generate_and_execute_sql(
        request: Request,
        query_request: schemas.GenerateQueryRequest,
        conn_request: DatabaseConnectionRequest = Depends(get_current_connection),
        ai_config: Optional[AIKeyRequest] = Depends(get_ai_config),
        db: Session = Depends(get_db)
):
    """Generate SQL from natural language and execute it."""
    
    # If AI Token is present, override/set model_config
    # If AI Token is present, override/set model_config
    if ai_config:
        try:
            # Create model config from token
            token_config = schemas.ModelConfig(
                provider=ai_config.provider,
                api_key=ai_config.api_key,
                model_name=ai_config.model_name or "default"
            )
            # If request already has config, we could choose to overwrite or fallback
            # Security-wise, Token should probably win or be the default if body is empty
            if not query_request.ai_model_config:
                query_request.ai_model_config = token_config
            else:
                # If body has config but NO api key (common case in new frontend), fill it
                if not query_request.ai_model_config.api_key:
                    query_request.ai_model_config.api_key = ai_config.api_key
                    query_request.ai_model_config.provider = ai_config.provider
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid AI Configuration in token: {str(e)}"
            )
    
    result = await query_orchestration_service.generate_and_execute(query_request, conn_request, db)
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )


@router.post("/generate-and-execute-sqlite", response_model=APIResponse)
@limiter.limit("5/minute")  # Prevent AI API cost explosion
async def generate_and_execute_sqlite_llm(
        request: Request,
        file: UploadFile = File(...),
        question: str = Form(...),
        provider: str = Form(default=""),
        limit: int = Form(100),
        ai_config: Optional[AIKeyRequest] = Depends(get_ai_config),
        db: Session = Depends(get_db)
):
    """Generate SQL from natural language with advanced file handling for SQLite.
    
    This endpoint provides comprehensive LLM-powered query generation specifically
    optimized for SQLite databases:
    1. Secure SQLite file upload with validation and temporary storage
    2. Automatic database schema extraction with comprehensive metadata
    3. Intelligent intent detection for relationship explanations and query execution
    4. Advanced AI query generation using Gemini/Groq with SQLite-specific optimizations
    5. Enhanced safety validation and execution with detailed impact analysis
    6. Comprehensive results with educational error messages and suggestions
    
    Enhanced Safety Features:
    - DELETE queries: Generated with detailed impact analysis but NOT executed
    - UPDATE queries: Generated with comprehensive warnings but NOT executed
    - INSERT queries: Generated with detailed validation and impact analysis
    - SELECT queries: Fully supported with advanced error handling
    - File validation: Secure temporary file handling with automatic cleanup
    - Malformed queries: Detected and handled with user-friendly guidance
    
    SQLite-Specific Optimizations:
    - Native SQLite query optimization and syntax validation
    - Advanced schema introspection with foreign key detection
    - SQLite-specific data type handling and conversion
    - Performance optimization for file-based databases
    - Comprehensive error handling for SQLite limitations
    
    Args:
        request: FastAPI request object for form data access.
        file: SQLite database file (.db, .sqlite, .sqlite3) - Maximum 50MB.
        question: Natural language question.
        provider: NLP provider - groq (fast), gemini (accurate), or openai.
        limit: Maximum rows to return (default: 100, max: 1000).
        db: Database session for logging.
    
    Returns:
        DetailedResponse containing:
            - generated_query: The AI-generated SQL query optimized for SQLite
            - explanation: Detailed explanation of what the query does
            - rows: Query execution results (empty for blocked queries)
            - columns: Column names with SQLite data types
            - row_count: Number of rows returned
            - total_count: Total rows available (for pagination)
            - schema: Complete SQLite schema with relationships
            - available_tables: List of all available tables with suggestions
            - safety_warning: Detailed warnings for blocked operations
            - execution_blocked: True if query was not executed
            - processing_time_ms: Query generation and execution time
            - file_info: Database file metadata and statistics
    """
    # Extract model_config from form data
    model_config_str = ""
    try:
        form_data = await request.form()
        model_config_str = form_data.get("model_config", "")
    except Exception:
        pass

    # If AI Token is present, and no config provided in form, use it
    # If AI Token is present, and no config provided in form, use it
    if ai_config and not model_config_str:
        try:
            # Validate config first by creating model
            schemas.ModelConfig(
                provider=ai_config.provider,
                api_key=ai_config.api_key,
                model_name=ai_config.model_name or "default"
            )
            # Construct a JSON string for model_config if not provided in form
            model_config_data = {
                "provider": ai_config.provider,
                "api_key": ai_config.api_key,
                "model_name": ai_config.model_name or "default"
            }
            model_config_str = json.dumps(model_config_data)
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid AI Configuration in token: {str(e)}"
            )

    result = await query_orchestration_service.generate_and_execute_sqlite(
        file=file,
        question=question,
        provider=provider,
        limit=limit,
        model_config_str=model_config_str,
        db=db
    )
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request) if request else None
    )


@router.post("/explain-question", response_model=APIResponse)
@limiter.limit("10/minute")  # Prevent AI API abuse
async def explain_question(
        request: Request,
        question_request: schemas.QuestionExplanationRequest,
        ai_config: Optional[AIKeyRequest] = Depends(get_ai_config),
        db: Session = Depends(get_db)
):
    """Explain a question and identify required columns/operations for Elasticsearch query generation.
    
    This endpoint analyzes the user's natural language question and provides:
    ... (omitted for brevity, will match actual file) ...
    """
    # Inject AI Config if present
    # Inject AI Config if present
    if ai_config:
        try:
            if not query_request.ai_model_config:
                query_request.ai_model_config = schemas.ModelConfig(
                    provider=ai_config.provider,
                    api_key=ai_config.api_key,
                    model_name=ai_config.model_name or "default"
                )
            elif not query_request.ai_model_config.api_key:
                query_request.ai_model_config.api_key = ai_config.api_key
                query_request.ai_model_config.provider = ai_config.provider
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid AI Configuration in token: {str(e)}"
            )

    result = await query_orchestration_service.explain_question(question_request, db)
    # Convert DetailedResponse to APIResponse
    return APIResponse(
        success=result.success,
        message=result.message,
        data=result.data,
        error_code=result.error_code,
        request_id=get_request_id(request)
    )
