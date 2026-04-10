"""
Query Orchestration Service

This service coordinates all query generation business logic, acting as a
facade over all domain services. It centralizes the workflow coordination
and makes routes.py thin (just HTTP handlers).

The orchestrator pattern allows:
- Business logic separation from HTTP layer
- Reusable workflows across different endpoints
- Easier testing and maintenance
- Single place to change business logic
"""

import json
import logging
import os
from datetime import datetime, timezone

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor import utils as qe_utils
from app.apis.query_executor.services.query_service import query_executor
from app.apis.query_generation import schemas
from app.apis.query_generation.schemas.internal import NLPQueryLogData
from app.apis.query_generation.services.adapters.sqlite_adapter import SQLiteAdapter
from app.apis.query_generation.services.adapters.standard import StandardAdapter
from app.apis.query_generation.services.analysis.schema_analyzer import SchemaAnalyzer
from app.apis.query_generation.services.core_workflow import CoreWorkflow
from app.apis.query_generation.services.generation.engine import (
    execute_insert_query_and_build_response,
)
from app.apis.query_generation.services.safety.query_safety_validator import QueryValidator
from app.apis.query_generation.services.generation.providers import get_nlp_client
from app.apis.query_generation.services.analytics.tracking import log_nlp_query
from app.apis.query_generation.utils.db_connection_helpers import (
    is_insert_query,
    build_connection_request_from_dict,
    validate_database_type_for_insert,
)
from app.apis.query_generation.utils.model_config import (
    model_config_extractor,
    ModelConfigExtractor,
)
from app.apis.query_generation.utils.responses import (
    error_handler,
    ErrorHandler,
)
# Import the question analyzer
from app.apis.query_generation.services.analysis.question_analyzer import QuestionAnalyzer
from app.core.constants import (
    ERROR_INTERNAL_SERVER_ERROR,
    HTTP_INTERNAL_SERVER_ERROR,
    ERROR_FAILED_TO_EXECUTE_INSERT,
    ERROR_FAILED_TO_EXECUTE_UPDATE,
    ERROR_NEED_MORE_INFORMATION,
    ERROR_CRITICAL_GENERATE_AND_EXECUTE,
    ERROR_INSERT_EXECUTION_ERROR,
    ERROR_UPDATE_EXECUTION_ERROR,
    ERROR_EXECUTE_UPDATE_ERROR,
    SUCCESS_UPDATE_EXECUTED,
    ERROR_ONLY_INSERT_ALLOWED,
    ERROR_ONLY_UPDATE_ALLOWED,
    WARNING_INSERT_ONLY_ALLOWED_DATABASES,
    WARNING_FAILED_TO_CLEANUP_TEMP_FILE,
)
from app.core.schemas import DetailedResponse
from app.core.settings import settings
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class QueryOrchestrationService:
    """Orchestrates all query generation business logic.
    
    This service coordinates the workflow across multiple domain services:
    - Connection setup
    - Schema fetching
    - Intent detection
    - Query generation
    - Safety validation
    - Query execution
    - Response building
    """

    def __init__(self):
        """Initialize the orchestrator service.
        
        Sets up the orchestrator with required dependencies including adapters,
        workflow coordinator, configuration extractor, and error handler.
        """
        self.logger = logger
        self.config_extractor = model_config_extractor
        self.error_handler = error_handler
        self.standard_adapter = StandardAdapter()
        self.sqlite_adapter = SQLiteAdapter()
        self.core_workflow = CoreWorkflow()

    async def generate_and_execute(
            self,
            request: schemas.GenerateQueryRequest,
            conn_request: DatabaseConnectionRequest,
            db: Session
    ) -> DetailedResponse:
        """Main workflow: Generate SQL from natural language and execute it.
        
        This method is now a thin coordinator that:
        1. Adapts the request to CoreWorkflowInput
        2. Delegates to core workflow for business logic
        3. Handles HTTP exceptions
        
        Args:
            request: Generate query request schema.
            conn_request: Connection details from JWT.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query result or error response.
        """
        start_time = datetime.now(timezone.utc)
        request_id = f"req_{int(start_time.timestamp() * 1000)}"

        try:
            self.logger.info(
                f"[{request_id}] 🚀 Enhanced Generate-and-Execute request for question: '{request.question}' using {request.provider}")

            # Step 1: Adapt request to CoreWorkflowInput
            workflow_input = await self.standard_adapter.adapt(request, conn_request, request_id, start_time)

            # Step 2: Process using core workflow
            return await self.core_workflow.process(workflow_input, db)

        except HTTPException:
            raise
        except Exception as e:
            # Use unified error handler for critical errors
            error_response = self.error_handler.handle_critical_error(
                error=e,
                request_id=request_id,
                question=request.question,
                start_time=start_time
            )
            raise HTTPException(
                status_code=HTTP_INTERNAL_SERVER_ERROR,
                detail=error_response.message
            )

    async def generate_and_execute_sqlite(
            self,
            file: UploadFile,
            question: str,
            provider: str,
            limit: int,
            model_config_str: str,
            db: Session
    ) -> DetailedResponse:
        """SQLite-specific workflow: Generate SQL from natural language with file upload.
        
        This method is now a thin coordinator that:
        1. Adapts the file upload to CoreWorkflowInput
        2. Delegates to core workflow for business logic
        3. Handles cleanup (file deletion)
        
        Args:
            file: Uploaded SQLite database file.
            question: Natural language question.
            provider: NLP provider name.
            limit: Maximum rows to return.
            model_config_str: Optional model configuration JSON string.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query result or error response.
        """
        start_time = datetime.now(timezone.utc)
        request_id = f"sqlite_req_{int(start_time.timestamp() * 1000)}"
        temp_file_path = None

        try:
            self.logger.info(
                f"[{request_id}] 🗄️ Enhanced SQLite Generate-and-Execute request for question: '{question}'")

            # Step 1: Adapt file upload to CoreWorkflowInput
            workflow_input, temp_file_path = await self.sqlite_adapter.adapt(
                file, question, provider, limit, model_config_str, request_id, start_time
            )

            # Step 2: Process using core workflow
            return await self.core_workflow.process(workflow_input, db)

        except HTTPException:
            raise
        except Exception as e:
            # Use unified error handler for critical errors
            additional_context = {}
            if temp_file_path:
                additional_context["temp_file_path"] = temp_file_path

            return self.error_handler.handle_critical_error(
                error=e,
                request_id=request_id,
                question=question,
                start_time=start_time,
                additional_context=additional_context
            )
        finally:
            # Clean up temporary file (SQLite-specific cleanup)
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.unlink(temp_file_path)
                except Exception as e:
                    self.logger.warning(
                        WARNING_FAILED_TO_CLEANUP_TEMP_FILE.format(file_path=temp_file_path, error=str(e)))

    async def execute_insert(
            self,
            conn_request: DatabaseConnectionRequest,
            sql_query: str,
            db: Session
    ) -> DetailedResponse:
        """Execute INSERT query manually.
        
        Args:
            conn_request: Connection details from JWT.
            sql_query: SQL INSERT query to execute.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query execution result.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info(f"Manual INSERT execution request: {sql_query[:100]}...")

            # Validate query type
            if not is_insert_query(sql_query):
                raise HTTPException(
                    status_code=400,
                    detail=ERROR_ONLY_INSERT_ALLOWED
                )

            # Validate database type for INSERT
            validate_database_type_for_insert(conn_request.database_type)

            # Execute INSERT query
            self.logger.info("Executing INSERT query manually...")
            return await execute_insert_query_and_build_response(conn_request, sql_query, start_time)
        except HTTPException:
            raise
        except Exception as exec_error:
            self.logger.error(ERROR_INSERT_EXECUTION_ERROR.format(error=str(exec_error)))
            processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            return DetailedResponse(
                success=False,
                message=ERROR_FAILED_TO_EXECUTE_INSERT.format(error=str(exec_error)),
                data={
                    "generated_query": sql_query,
                    "rows": [],
                    "columns": [],
                    "row_count": 0,
                    "execution_blocked": True,
                    "processing_time_ms": processing_time_ms,
                    "error_details": {
                        "original_error": str(exec_error),
                        "error_type": "EXECUTION_ERROR"
                    }
                },
                error_code="INSERT_EXECUTION_FAILED",
                details={"original_error": str(exec_error), "query": sql_query}
            )

    async def execute_update(
            self,
            conn_request: DatabaseConnectionRequest,
            sql_query: str,
            db: Session
    ) -> DetailedResponse:
        """Execute UPDATE query manually.
        
        Args:
            conn_request: Connection details from JWT.
            sql_query: SQL UPDATE query to execute.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query execution result.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info(f"Manual UPDATE execution request: {sql_query[:100]}...")

            # Passed conn_request is already populated and valid from Token

            # Validate it's an UPDATE query
            query_upper = sql_query.strip().upper()
            is_sql_update = query_upper.startswith("UPDATE")
            is_elasticsearch_update = False

            if conn_request.database_type == "elasticsearch":
                try:
                    query_dict = json.loads(sql_query)
                    is_elasticsearch_update = "script" in query_dict or "update_by_query" in query_dict
                except json.JSONDecodeError:
                    pass

            if not is_sql_update and not is_elasticsearch_update:
                raise HTTPException(
                    status_code=400,
                    detail=ERROR_ONLY_UPDATE_ALLOWED
                )

            # Validate database type
            if conn_request.database_type not in ["postgresql", "mysql", "elasticsearch"]:
                raise HTTPException(
                    status_code=400,
                    detail=WARNING_INSERT_ONLY_ALLOWED_DATABASES.format(database_type=conn_request.database_type)
                )

            # Execute the UPDATE query
            self.logger.info("Executing UPDATE query manually...")
            try:
                rows, columns, total_count = await query_executor.execute_query(
                    request=conn_request,
                    sql_query=sql_query,
                    limit=1,
                    bypass_safety_checks=True
                )

                formatted_results = qe_utils.format_query_results(rows, columns)
                processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
                rows_affected = formatted_results[0].get('rows_affected',
                                                         total_count) if formatted_results else total_count

                return DetailedResponse(
                    success=True,
                    message=SUCCESS_UPDATE_EXECUTED.format(rows_affected=rows_affected),
                    data={
                        "generated_query": sql_query,
                        "rows": formatted_results,
                        "columns": columns,
                        "row_count": len(rows),
                        "total_count": total_count,
                        "safety_warning": False,
                        "execution_blocked": False,
                        "manually_executed": True,
                        "processing_time_ms": processing_time_ms,
                        "database_type": conn_request.database_type
                    }
                )
            except Exception as exec_error:
                self.logger.error(ERROR_UPDATE_EXECUTION_ERROR.format(error=str(exec_error)))
                processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
                return DetailedResponse(
                    success=False,
                    message=ERROR_FAILED_TO_EXECUTE_UPDATE.format(error=str(exec_error)),
                    data={
                        "generated_query": sql_query,
                        "rows": [],
                        "columns": [],
                        "row_count": 0,
                        "execution_blocked": True,
                        "processing_time_ms": processing_time_ms,
                        "error_details": {
                            "original_error": str(exec_error),
                            "error_type": "EXECUTION_ERROR"
                        }
                    },
                    error_code="UPDATE_EXECUTION_FAILED",
                    details={"original_error": str(exec_error), "query": sql_query}
                )

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(ERROR_EXECUTE_UPDATE_ERROR.format(error=str(e)), exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

    async def validate_query(
            self,
            request: schemas.QueryValidationRequest,
            db: Session
    ) -> DetailedResponse:
        """Validate a SQL query.
        
        Args:
            request: Query validation request schema.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Validation result.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info("Validating SQL query")

            # Get NLP client using centralized config extraction
            model_config = self.config_extractor.extract_from_request(request)
            model_config_dict = model_config.dict() if model_config else None

            provider = ModelConfigExtractor.get_provider_with_fallback(
                request.provider, model_config
            )

            nlp_client = get_nlp_client(
                provider if not model_config else None,
                model_config=model_config_dict
            )

            # Initialize validator
            validator = QueryValidator(nlp_client)

            # Validate query
            result = await validator.validate_query(
                sql_query=request.sql_query,
                database_type=request.database_type,
                schema=request.schema
            )

            # Calculate processing time
            processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

            # Log query history
            log_data = NLPQueryLogData(
                session_id=None,
                query_type=schemas.QueryType.QUERY_VALIDATION,
                provider=request.provider,
                input_text=request.sql_query[:2000],
                database_type=request.database_type,
                output_text=str(result.get("valid"))[:2000],
                success=True,
                processing_time_ms=processing_time_ms,
                tokens_used=result.get("tokens_used"),
                estimated_cost=result.get("estimated_cost")
            )
            log_nlp_query(db=db, log_data=log_data)

            from app.core.constants import SUCCESS_QUERY_VALIDATED
            return DetailedResponse(
                success=True,
                message=SUCCESS_QUERY_VALIDATED,
                data=result
            )
        except Exception as e:
            self.logger.error(f"Query validation error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

    async def explain_query(
            self,
            request: schemas.QueryExplanationRequest,
            db: Session
    ) -> DetailedResponse:
        """Get a natural language explanation of a SQL query.
        
        Args:
            request: Query explanation request schema.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query explanation result.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info("Requesting SQL explanation")

            # Get NLP client using centralized config extraction
            model_config = self.config_extractor.extract_from_request(request)
            model_config_dict = model_config.dict() if model_config else None

            provider = ModelConfigExtractor.get_provider_with_fallback(
                request.provider, model_config
            )

            nlp_client = get_nlp_client(
                provider if not model_config else None,
                model_config=model_config_dict
            )

            # Generate explanation
            validator = QueryValidator(nlp_client)
            result = await validator.explain_query(
                sql_query=request.sql_query,
                database_type=request.database_type,
                schema=request.schema
            )

            # Calculate processing time
            processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

            # Log query history
            log_data = NLPQueryLogData(
                session_id=None,
                query_type=schemas.QueryType.QUERY_EXPLANATION,
                provider=request.provider,
                input_text=request.sql_query[:2000],
                database_type=request.database_type,
                output_text=result.get("explanation", "")[:2000],
                success=True,
                processing_time_ms=processing_time_ms,
                tokens_used=result.get("tokens_used"),
                estimated_cost=result.get("estimated_cost")
            )
            log_nlp_query(db=db, log_data=log_data)

            from app.core.constants import SUCCESS_QUERY_EXPLAINED
            return DetailedResponse(
                success=True,
                message=SUCCESS_QUERY_EXPLAINED,
                data=result
            )
        except Exception as e:
            self.logger.error(f"Query explanation error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

    async def analyze_schema(
            self,
            request: schemas.SchemaAnalysisRequest,
            db: Session
    ) -> DetailedResponse:
        """Analyze database schema and provide insights.
        
        Args:
            request: Schema analysis request schema.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Schema analysis result.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info("Analyzing schema")

            # Initialize schema analyzer
            analyzer = SchemaAnalyzer()

            # Analyze schema
            result = analyzer.analyze_schema(
                schema=request.schema,
                database_type=request.database_type
            )

            # Calculate processing time
            processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

            # Log query history
            log_data = NLPQueryLogData(
                session_id=None,
                query_type=schemas.QueryType.SCHEMA_ANALYSIS,
                provider=schemas.NLPProvider.from_settings(),
                input_text=f"Schema analysis for {request.database_type}",
                database_type=request.database_type,
                schema_snapshot=request.schema,
                output_text=str(result)[:2000],
                success=True,
                processing_time_ms=processing_time_ms
            )
            log_nlp_query(db=db, log_data=log_data)

            from app.core.constants import SUCCESS_SCHEMA_ANALYZED
            return DetailedResponse(
                success=True,
                message=SUCCESS_SCHEMA_ANALYZED,
                data=result
            )
        except Exception as e:
            self.logger.error(f"Schema analysis error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )

    async def explain_question(
            self,
            request: schemas.QuestionExplanationRequest,
            db: Session
    ) -> DetailedResponse:
        """Explain a question and identify required columns/operations for Elasticsearch.
        
        Analyzes the user's natural language question and provides:
        - Explanation of what the question is asking for
        - Required fields/columns needed
        - Field type information
        - Allowed operations
        - Detailed guidelines for query generation
        
        Args:
            request: Question explanation request schema.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Question explanation result with guidelines.
        """
        start_time = datetime.now(timezone.utc)

        try:
            self.logger.info(f"Explaining question for Elasticsearch: {request.question[:100]}")

            # Get NLP client using centralized config extraction
            model_config = self.config_extractor.extract_from_request(request)
            model_config_dict = model_config.dict() if model_config else None

            provider = ModelConfigExtractor.get_provider_with_fallback(
                None, model_config
            )

            nlp_client = get_nlp_client(
                provider if not model_config else None,
                model_config=model_config_dict
            )

            # Analyze question using the question analyzer
            # Analyze question
            analyzer = QuestionAnalyzer(nlp_client)
            result = await analyzer.analyze_question(
                question=request.question,
                schema=request.schema,
                database_type=request.database_type
            )

            # Calculate processing time
            processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

            # Add processing metadata
            result["processing_time_ms"] = processing_time_ms
            result["provider"] = provider.value if hasattr(provider, 'value') else str(provider)

            # Log query history
            log_data = NLPQueryLogData(
                session_id=None,
                query_type=schemas.QueryType.SQL_GENERATION,  # Using SQL_GENERATION as closest match
                provider=schemas.NLPProvider.from_settings(),
                input_text=request.question[:2000],
                database_type=request.database_type,
                schema_snapshot=request.schema,
                output_text=str(result.get("guidelines", ""))[:2000],
                success=True,
                processing_time_ms=processing_time_ms
            )
            log_nlp_query(db=db, log_data=log_data)

            from app.core.constants import SUCCESS_QUERY_EXPLAINED
            return DetailedResponse(
                success=True,
                message="Question analyzed successfully",
                data=result
            )
        except Exception as e:
            self.logger.error(f"Question explanation error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=str(e)
            )


# Create singleton instance
query_orchestration_service = QueryOrchestrationService()
