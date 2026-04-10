"""
Standard Request Adapter

Converts GenerateAndExecuteRequest (standard API request) into
CoreWorkflowInput for processing by the core workflow.
"""

import logging
import re
from datetime import datetime, timezone

from app.apis.query_generation import schemas
from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_generation.services.generation.engine import (
    setup_database_connection,
    fetch_and_validate_schema,
)
from app.apis.query_generation.utils.model_config import (
    model_config_extractor,
    ModelConfigExtractor,
)

logger = logging.getLogger(__name__)


def extract_elasticsearch_index_from_question(question: str) -> tuple:
    """
    Extract Elasticsearch index name from question and return normalized question.
    
    If question mentions an index name (e.g., "from test_comparison", "in sample_products"),
    extract it and remove it from the question to normalize it.
    
    Args:
        question: User's natural language question
        
    Returns:
        Tuple of (extracted_index, normalized_question):
        - extracted_index: Index name if found, None otherwise
        - normalized_question: Question with index name removed
    """
    # Patterns to detect index names in questions
    # Examples: "from test_comparison", "in sample_products", "index test_comparison"
    index_patterns = [
        r'\bfrom\s+([a-zA-Z0-9_-]+)',  # "from index_name"
        r'\bin\s+([a-zA-Z0-9_-]+)',   # "in index_name"
        r'\bindex\s+([a-zA-Z0-9_-]+)', # "index index_name"
        r'\btable\s+([a-zA-Z0-9_-]+)', # "table index_name" (common mistake)
    ]
    
    extracted_index = None
    normalized_question = question
    
    for pattern in index_patterns:
        match = re.search(pattern, question, re.IGNORECASE)
        if match:
            potential_index = match.group(1).strip()
            # Validate it looks like an index name (not common words)
            common_words = {'the', 'a', 'an', 'all', 'data', 'records', 'where', 'that', 'this', 'which'}
            if potential_index.lower() not in common_words and len(potential_index) > 1:
                extracted_index = potential_index
                # Remove the index mention from question
                normalized_question = re.sub(pattern, '', normalized_question, flags=re.IGNORECASE)
                # Clean up extra spaces
                normalized_question = re.sub(r'\s+', ' ', normalized_question).strip()
                break
    
    return extracted_index, normalized_question


class StandardAdapter:
    """
    Adapter for standard API requests.
    
    Handles the conversion of GenerateAndExecuteRequest to CoreWorkflowInput
    by performing connection setup, schema fetching, and config extraction.
    """

    def __init__(self):
        """Initialize the standard adapter."""
        self.config_extractor = model_config_extractor
        self.logger = logger

    async def adapt(
            self,
            request: schemas.GenerateQueryRequest,
            conn_request: DatabaseConnectionRequest,
            request_id: str,
            start_time: datetime
    ) -> CoreWorkflowInput:
        """
        Convert standard API request to CoreWorkflowInput.
        
        Args:
            request: GenerateQueryRequest from API endpoint
            conn_request: Connection details from JWT
            request_id: Unique request identifier
            start_time: Request start timestamp
            
        Returns:
            CoreWorkflowInput: Standardized workflow input
            
        Raises:
            HTTPException: If connection setup or schema fetch fails
        """
        self.logger.info(f"[{request_id}] 🔄 Adapting standard request to CoreWorkflowInput")

        # Step 0: For Elasticsearch, extract index from question if mentioned
        # This allows users to mention index in question, overriding dropdown selection
        question_to_use = request.question
        
        # Override connection database if provided in request (e.g. from UI selection)
        if hasattr(request, 'database') and request.database:
             self.logger.info(f"[{request_id}] 🔄 [OVERRIDE] Using database/index from request: '{request.database}' (overriding token default)")
             conn_request.database = request.database
        
        selected_index = conn_request.database or ""
        
        if conn_request.database_type == "elasticsearch":
            extracted_index, normalized_question = extract_elasticsearch_index_from_question(request.question)
            
            if extracted_index:
                # Index found in question - use it instead of selected index
                self.logger.info(
                    f"[{request_id}] 🔍 [ELASTICSEARCH] Index '{extracted_index}' found in question, "
                    f"overriding selected index '{selected_index}'"
                )
                # Update connection object to use extracted index
                conn_request.database = extracted_index
                question_to_use = normalized_question
            elif selected_index:
                # No index in question, use selected index from dropdown
                self.logger.info(
                    f"[{request_id}] 🔍 [ELASTICSEARCH] Using selected index from dropdown: '{selected_index}'"
                )
            else:
                # No index in question and no selection - will fetch first available index
                self.logger.warning(
                    f"[{request_id}] ⚠️ [ELASTICSEARCH] No index specified in question or dropdown, "
                    f"will use first available index"
                )

        # Step 1: Setup connection (Already done via Dependency)
        # We just log it for consistency or debug
        self.logger.info(f"[{request_id}] 🔌 Connection ready: {conn_request.database_type} @ {conn_request.host}")

        # Step 2: Fetch and validate schema
        schema_start = datetime.now(timezone.utc)
        schema = await fetch_and_validate_schema(request_id, conn_request, self.logger)
        schema_time = (datetime.now(timezone.utc) - schema_start).total_seconds()
        self.logger.info(f"[{request_id}] ⏱️ Schema fetch: {schema_time:.2f}s")

        # Step 3: Extract model configuration
        model_config = self.config_extractor.extract_from_request(request, request_id)
        model_config_dict = model_config.dict() if model_config else None
        self.logger.info(f"[{request_id}] 🔧 Model config extracted: {model_config_dict}")

        # Step 4: Get provider with fallback
        provider = ModelConfigExtractor.get_provider_with_fallback(
            request.provider,
            model_config
        )

        # Step 5: Build CoreWorkflowInput
        # Use normalized question (with index name removed if it was in question)
        workflow_input = CoreWorkflowInput(
            question=question_to_use,
            provider=provider,
            model_config=model_config,
            conn_request=conn_request,
            schema=schema,
            limit=request.limit,
            request_id=request_id,
            start_time=start_time
        )

        self.logger.info(f"[{request_id}] ✅ Standard request adapted successfully")
        return workflow_input


# Create singleton instance
standard_adapter = StandardAdapter()
