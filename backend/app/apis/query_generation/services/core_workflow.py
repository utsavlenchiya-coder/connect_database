"""
Core Query Workflow

Contains the shared business logic for query generation workflows.
This module is database-agnostic and input-agnostic - it only knows
about the standardized CoreWorkflowInput format.

Following Hexagonal Architecture principles - this is the "core" that
doesn't know about HTTP, files, or database specifics.
"""

import logging
import time
from datetime import datetime, timezone
from typing import Tuple, Optional, Dict

from app.apis.query_generation import schemas
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.analysis.intent import IntentDetector, IntentType
from app.apis.query_generation.services.analysis.schema_analyzer import SchemaAnalyzer
from app.apis.query_generation.services.execution.sqlite_executor import (
    generate_sqlite_query_helper,
)
from app.apis.query_generation.services.generation.engine import (
    generate_sql_query,
    handle_relationship_explanation,
    query_generator_service,
)
from app.apis.query_generation.services.safety.query_safety_validator import QueryValidator
from app.apis.query_generation.services.strategies import get_strategy
from app.apis.query_generation.services.strategies.exceptions import StrategyExecutionError
from app.apis.query_generation.services.generation.providers import get_nlp_client
from app.apis.query_generation.utils.responses import error_handler as default_error_handler
from app.core.constants import ERROR_NEED_MORE_INFORMATION
from app.core.schemas import DetailedResponse
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class CoreWorkflow:
    """Core query processing workflow.
    
    This class contains the shared business logic that is used by both
    standard and SQLite workflows. It operates on CoreWorkflowInput,
    which is a standardized format produced by adapters.
    
    Database-specific execution logic is delegated to strategies,
    making this workflow database-agnostic.
    """

    def __init__(
            self,
            intent_detector=None,
            query_validator=None,
            schema_analyzer=None,
            error_handler=None
    ):
        """Initialize the core workflow.
        
        Args:
            intent_detector: Optional IntentDetector instance (default created if None).
            query_validator: Optional QueryValidator instance (default created if None).
            schema_analyzer: Optional SchemaAnalyzer instance (default created if None).
            error_handler: Optional ErrorHandler instance (default created if None).
        """
        self.logger = logger
        # Use provided error handler or default (dependency injection for testing)
        self.error_handler = error_handler if error_handler is not None else default_error_handler
        # Services with defaults (dependency injection for testing)
        self._intent_detector_class = intent_detector
        self._query_validator_class = query_validator
        self._schema_analyzer_class = schema_analyzer

    async def process(
            self,
            workflow_input: CoreWorkflowInput,
            db: Session
    ) -> DetailedResponse:
        """Process query workflow from standardized input.
        
        Steps:
        1. Intent Detection (if SQL database)
        2. Intent Handling (ASK_USER, RELATIONSHIP_EXPLANATION)
        3. Query Generation
        4. Safety Checks
        5. Query Execution
        
        Args:
            workflow_input: Standardized workflow input from adapter.
            db: Database session for logging.
            
        Returns:
            DetailedResponse: Query result or error response.
        """
        request_id = workflow_input.request_id

        try:
            # Step 1: Intent Detection (PostgreSQL, MySQL, SQLite only)
            if workflow_input.conn_request.database_type.lower() in ["postgresql", "mysql", "sqlite"]:
                intent_result = await self._detect_and_handle_intent(workflow_input, db)
                if intent_result:
                    return intent_result

            # Step 2: Generate Query
            generated_query, explanation, insert_warning = await self._generate_query(workflow_input, db)

            # Step 3: Handle LLM-generated hard-stop error messages
            create_table_response = self._check_create_table_error(generated_query, workflow_input)
            if create_table_response:
                return create_table_response

            # Step 4: Get execution strategy for database type
            strategy = get_strategy(workflow_input.conn_request.database_type)

            # Step 5: Fix query format if needed (database-specific)
            generated_query = strategy.fix_query_format(generated_query, workflow_input)

            # Step 6: Check Safety Restrictions (database-specific)
            safety_response = await strategy.check_safety_restrictions(
                generated_query, explanation, insert_warning, workflow_input
            )
            if safety_response:
                return safety_response

            # Step 7: Execute Query (database-specific, only safe queries reach here)
            self.logger.info(f"[{request_id}] ✅ No safety restrictions - executing query")
            return await strategy.execute_query(generated_query, explanation, workflow_input)

        except StrategyExecutionError as e:
            # Strategy-specific errors - already formatted
            self.logger.error(f"[{request_id}] Strategy execution error: {e}", exc_info=True)
            return self.error_handler.build_error_response(
                error=e,
                error_code=e.error_code,
                request_id=request_id,
                question=workflow_input.question,
                start_time=workflow_input.start_time,
                additional_details=e.details
            )
        except Exception as e:
            # General errors
            return self.error_handler.handle_critical_error(
                error=e,
                request_id=request_id,
                question=workflow_input.question,
                start_time=workflow_input.start_time
            )

    async def _detect_and_handle_intent(
            self,
            workflow_input: CoreWorkflowInput,
            db: Session
    ) -> Optional[DetailedResponse]:
        """Detect user intent and handle special cases.
        
        Args:
            workflow_input: Standardized workflow input from adapter.
            db: Database session for logging.
            
        Returns:
            Optional[DetailedResponse]: DetailedResponse if intent requires early return
                (ASK_USER, RELATIONSHIP_EXPLANATION), None if intent is QUERY_EXECUTION
                (continue normal flow).
        """
        request_id = workflow_input.request_id

        intent_start = time.time()

        # Get NLP client
        model_config_dict = workflow_input.model_config.dict() if workflow_input.model_config else None
        nlp_client = get_nlp_client(
            workflow_input.provider if not workflow_input.model_config else None,
            model_config=model_config_dict
        )

        # Use injected intent detector or create default
        if self._intent_detector_class is not None:
            # Use injected detector (for testing)
            intent_detector = self._intent_detector_class
        else:
            # Create default detector with NLP client
            intent_detector = IntentDetector(nlp_client)
        detected_intent = await intent_detector.detect_intent(
            workflow_input.question,
            workflow_input.conn_request.database_type
        )

        intent_time = time.time() - intent_start
        self.logger.info(f"[{request_id}] 🎯 Intent detected: {detected_intent} ({intent_time:.2f}s)")

        # Handle ASK_USER intent
        if detected_intent == IntentType.ASK_USER:
            self.logger.info(f"[{request_id}] ❓ Intent unclear - asking user to clarify")
            processing_time_ms = int(
                (datetime.now(timezone.utc) - workflow_input.start_time).total_seconds() * 1000
            )
            return DetailedResponse(
                success=True,
                message=ERROR_NEED_MORE_INFORMATION,
                data={
                    "intent": "ask_user",
                    "clarification_needed": True,
                    "question": workflow_input.question,
                    "options": [
                        {
                            "type": "QUERY_EXECUTION",
                            "label": "Generate a Query",
                            "description": "I want to retrieve, insert, update, or delete data from the database"
                        },
                        {
                            "type": "RELATIONSHIP_EXPLANATION",
                            "label": "Explain Relationships",
                            "description": "I want to understand how tables are connected in the database"
                        }
                    ],
                    "schema": workflow_input.schema,
                    "processing_time_ms": processing_time_ms
                }
            )

        # Handle RELATIONSHIP_EXPLANATION intent
        if detected_intent == IntentType.RELATIONSHIP_EXPLANATION:
            self.logger.info(f"[{request_id}] 🔗 Detected relationship explanation intent")
            # Convert model_config to dict if it's an object
            model_config_dict = workflow_input.model_config.dict() if workflow_input.model_config else None
            return await handle_relationship_explanation(
                question=workflow_input.question,
                schema=workflow_input.schema,
                database_type=workflow_input.conn_request.database_type,
                provider=workflow_input.provider,
                start_time=workflow_input.start_time,
                db=db,
                model_config=model_config_dict
            )

        # Intent is QUERY_EXECUTION - continue normal flow
        return None

    async def _generate_query(
            self,
            workflow_input: CoreWorkflowInput,
            db: Session
    ) -> Tuple[str, str, Optional[Dict]]:
        """Generate SQL query using unified interface.

        Args:
            workflow_input: Standardized workflow input from adapter.
            db: Database session for logging.

        Returns:
            Tuple[str, str, Optional[Dict]]: Tuple of (generated_query, explanation, insert_warning).
        """
        request_id = workflow_input.request_id

        sql_start = time.time()

        try:
            if workflow_input.temp_file_path:
                # SQLite path
                model_config_dict = workflow_input.model_config.dict() if workflow_input.model_config else None
                generated_query, explanation = await generate_sqlite_query_helper(
                    question=workflow_input.question,
                    schema=workflow_input.schema,
                    provider=workflow_input.provider,
                    temp_file_path=workflow_input.temp_file_path,
                    request_id=request_id,
                    logger=self.logger,
                    model_config=model_config_dict
                )
                # Generate insert_warning for SQLite INSERT queries
                from app.apis.query_generation.services.generation.engine import _maybe_generate_insert_warning_safe
                from app.apis.connection.schemas import DatabaseConnectionRequest
                # Create connection request for insert_warning generation
                conn_request_for_warning = DatabaseConnectionRequest(
                    database_type=workflow_input.conn_request.database_type,
                    host=workflow_input.temp_file_path,
                    port=0,
                    username="",
                    password="",
                    database=workflow_input.temp_file_path
                )
                insert_warning = await _maybe_generate_insert_warning_safe(
                    generated_query,
                    workflow_input.schema,
                    workflow_input.question,
                    self.logger,
                    conn_request_for_warning
                )
            else:
                # Standard path - need to create minimal request object
                from app.apis.query_generation.schemas.requests import GenerateAndExecuteRequest
                # Build connection dict from conn_request to satisfy validation
                # The connection dict is not actually used (conn_request is passed separately),
                # but it must contain required fields to pass validation
                conn_dict = {
                    "database_type": workflow_input.conn_request.database_type.value if hasattr(
                        workflow_input.conn_request.database_type, 'value'
                    ) else str(workflow_input.conn_request.database_type),
                    "host": workflow_input.conn_request.host,
                    "username": workflow_input.conn_request.username,
                    "database": workflow_input.conn_request.database
                }
                # Convert AIModelConfig to ModelConfig if needed
                model_config_for_request = None
                if workflow_input.model_config:
                    from app.apis.query_generation.schemas.requests import ModelConfig
                    self.logger.debug(
                        f"[{request_id}] Converting AIModelConfig to ModelConfig: provider={workflow_input.model_config.provider}, api_key_length={len(workflow_input.model_config.api_key)}")
                    model_config_for_request = ModelConfig(
                        provider=workflow_input.model_config.provider,
                        model_name=workflow_input.model_config.model_name,
                        api_key=workflow_input.model_config.api_key
                    )
                    self.logger.debug(
                        f"[{request_id}] ModelConfig created: provider={model_config_for_request.provider}, api_key_length={len(model_config_for_request.api_key)}")
                else:
                    self.logger.warning(f"[{request_id}] workflow_input.model_config is None!")

                request = GenerateAndExecuteRequest(
                    connection=conn_dict,  # Minimal connection dict for validation
                    question=workflow_input.question,
                    limit=workflow_input.limit,
                    provider=workflow_input.provider,
                    model_config=model_config_for_request  # Use alias 'model_config' not 'ai_model_config'
                )
                self.logger.debug(
                    f"[{request_id}] GenerateAndExecuteRequest created: has_ai_model_config={hasattr(request, 'ai_model_config')}, ai_model_config={request.ai_model_config}")

                # For Elasticsearch, analyze the question before generating the query
                if workflow_input.conn_request.database_type.lower() == "elasticsearch":
                    from app.apis.query_generation.services.orchestrator import query_orchestration_service
                    from app.apis.query_generation.schemas.requests import QuestionExplanationRequest

                    # Create the explanation request
                    explanation_request = QuestionExplanationRequest(
                        question=workflow_input.question,
                        database_type="elasticsearch",
                        schema=workflow_input.schema,
                        model_config=model_config_for_request
                    )

                    try:
                        self.logger.info(f"[{request_id}] 🔍 Analyzing question for Elasticsearch before query generation")
                        explanation_result = await query_orchestration_service.explain_question(explanation_request, db)

                        if explanation_result.success:
                            explanation_data = explanation_result.data
                            self.logger.info(f"[{request_id}] ✅ Question analysis complete")
                            self.logger.info(f"[{request_id}] 📊 Analysis results: operation_type={explanation_data.get('operation_type')}, required_fields={explanation_data.get('required_fields', [])}, allowed_ops={explanation_data.get('allowed_operations', [])}")
                            self.logger.debug(f"[{request_id}] 📝 Full analysis: {explanation_data}")
                            # Store analysis results for potential use in query generation
                            workflow_input.analysis_results = explanation_data
                        else:
                            self.logger.warning(f"[{request_id}] ⚠️ Question explanation failed: {explanation_result.message}")

                    except Exception as explain_error:
                        self.logger.warning(f"[{request_id}] ⚠️ Question explanation error (non-blocking): {str(explain_error)}")
                        # Continue with normal query generation even if explanation fails

                generated_query, explanation, insert_warning = await generate_sql_query(
                    request_id,
                    request,
                    workflow_input.schema,
                    workflow_input.conn_request,
                    self.logger
                )

            sql_time = time.time() - sql_start
            self.logger.info(f"[{request_id}] ⏱️ SQL generation: {sql_time:.2f}s")
            return generated_query, explanation, insert_warning

        except Exception as gen_error:
            self.logger.error(f"[{request_id}] SQL generation error: {gen_error}", exc_info=True)
            raise

    def _check_create_table_error(
            self,
            generated_query: str,
            workflow_input: CoreWorkflowInput
    ) -> Optional[DetailedResponse]:
        """Check if LLM generated a hard-stop schema-management error message.
        
        Args:
            generated_query: The generated SQL query string.
            workflow_input: Standardized workflow input from adapter.
            
        Returns:
            Optional[DetailedResponse]: DetailedResponse if a generated hard-stop
                error is detected,
                None otherwise.
        """
        request_id = workflow_input.request_id
        generated_query_lower = generated_query.lower()

        blocked_phrases = (
            "create table operations are not supported",
            "drop table operations are not supported",
            "table creation not supported",
            "cannot create table",
            "cannot drop table",
        )

        if any(phrase in generated_query_lower for phrase in blocked_phrases):
            self.logger.info(f"[{request_id}] 🚫 Schema-management request blocked by generated message")
            from app.apis.query_generation.utils.messages import get_execution_error_message
            user_message, error_code = get_execution_error_message(generated_query, workflow_input.schema)

            processing_time_ms = int(
                (datetime.now(timezone.utc) - workflow_input.start_time).total_seconds() * 1000
            )

            return DetailedResponse(
                success=False,
                message=user_message,
                data={
                    "generated_query": generated_query,
                    "explanation": f"Schema-management operation requested for: '{workflow_input.question}'",
                    "rows": [],
                    "columns": [],
                    "row_count": 0,
                    "total_count": 0,
                    "safety_warning": False,
                    "execution_blocked": True,
                    "provider": workflow_input.provider,
                    "processing_time_ms": processing_time_ms,
                    "database_type": workflow_input.conn_request.database_type.value if hasattr(
                        workflow_input.conn_request.database_type, 'value'
                    ) else str(workflow_input.conn_request.database_type),
                    "limit": workflow_input.limit,
                    "error_details": {
                        "original_error": generated_query,
                        "error_type": error_code
                    }
                },
                error_code=error_code,
                details={
                    "request_id": request_id,
                    "original_error": generated_query,
                    "generated_query": generated_query,
                    "processing_time_ms": processing_time_ms
                },
                timestamp=datetime.now(timezone.utc).isoformat()
            )

        return None


# Create singleton instance
core_workflow = CoreWorkflow()
