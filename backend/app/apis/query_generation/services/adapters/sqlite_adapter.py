"""
SQLite Request Adapter

Converts file upload + form parameters into CoreWorkflowInput for
processing by the core workflow.
"""

import logging
from datetime import datetime
from typing import Tuple, Optional

from app.apis.query_generation.schemas.internal import CoreWorkflowInput
from app.apis.query_generation.services.execution.sqlite_executor import (
    setup_sqlite_file_and_connection,
    fetch_sqlite_schema_helper,
)
from app.apis.query_generation.utils.model_config import (
    model_config_extractor,
    ModelConfigExtractor,
)
from fastapi import UploadFile

logger = logging.getLogger(__name__)


class SQLiteAdapter:
    """
    Adapter for SQLite file upload requests.
    
    Handles the conversion of file upload + form parameters to CoreWorkflowInput
    by performing file handling, connection setup, schema fetching, and config extraction.
    """

    def __init__(self):
        """Initialize the SQLite adapter."""
        self.config_extractor = model_config_extractor
        self.logger = logger

    async def adapt(
            self,
            file: UploadFile,
            question: str,
            provider: str,
            limit: int,
            model_config_str: str,
            request_id: str,
            start_time: datetime
    ) -> Tuple[CoreWorkflowInput, Optional[str]]:
        """
        Convert SQLite file upload request to CoreWorkflowInput.
        
        Args:
            file: Uploaded SQLite database file
            question: Natural language question
            provider: AI provider name
            limit: Maximum rows to return
            model_config_str: JSON string containing model config
            request_id: Unique request identifier
            start_time: Request start timestamp
            
        Returns:
            Tuple of (CoreWorkflowInput, temp_file_path):
            - CoreWorkflowInput: Standardized workflow input
            - temp_file_path: Path to temporary file (for cleanup)
            
        Raises:
            HTTPException: If file handling, connection setup, or schema fetch fails
        """
        self.logger.info(f"[{request_id}] 🔄 Adapting SQLite request to CoreWorkflowInput")

        # Step 1: Setup file and connection
        temp_file_path, file_info, conn_request = await setup_sqlite_file_and_connection(
            file, request_id, self.logger
        )

        # Step 2: Fetch schema
        schema = await fetch_sqlite_schema_helper(
            conn_request, temp_file_path, request_id, self.logger
        )

        # Step 3: Extract model configuration from JSON string
        model_config = self.config_extractor.extract_from_json_string(
            model_config_str, request_id
        )
        model_config_dict = model_config.dict() if model_config else None

        if model_config:
            self.logger.info(f"[{request_id}] ✅ Using provided model config for {model_config.provider}")

        # Step 4: Get provider with fallback
        provider = ModelConfigExtractor.get_provider_with_fallback(
            provider, model_config
        )
        self.logger.info(f"[{request_id}] 🔧 Using provider: {provider}")

        # Step 5: Build CoreWorkflowInput
        workflow_input = CoreWorkflowInput(
            question=question,
            provider=provider,
            model_config=model_config,
            conn_request=conn_request,
            schema=schema,
            limit=limit,
            request_id=request_id,
            start_time=start_time,
            temp_file_path=temp_file_path,
            file_info=file_info
        )

        self.logger.info(f"[{request_id}] ✅ SQLite request adapted successfully")
        return workflow_input, temp_file_path


# Create singleton instance
sqlite_adapter = SQLiteAdapter()
