"""
Utils Package

Utility functions organized by purpose. This package re-exports utilities
from both utils/ folder and services/ for backward compatibility.
"""

# Re-export from services (for backward compatibility)
from app.apis.query_generation.services.analytics.tracking import (
    log_nlp_query,
    update_usage_stats,
    get_user_usage_stats,
)
from app.apis.query_generation.services.analytics.cost import (
    estimate_cost,
    count_tokens,
)
from app.apis.query_generation.services.generation.providers import (
    get_nlp_client,
    validate_provider,
    validate_query_type,
    validate_model_config,
)

# Re-export from utils folder
from .response_formatting import truncate_text, format_nlp_response
from .messages import (
    get_user_friendly_error_message,
    append_warnings_section,
    append_recommendations_section,
    append_risk_level_section,
    build_insert_impact_message,
    build_delete_impact_message,
    build_legacy_impact_message,
    build_impact_warning_message,
    get_execution_error_message,
)
from .db_connection_helpers import (
    create_connection_request,
    build_connection_request_from_dict,
    is_insert_query,
    validate_database_type_for_insert,
)
from .model_config import (
    model_config_extractor,
    ModelConfigExtractor,
    AIModelConfig,
)
from .responses import (
    error_handler,
    ErrorHandler,
    QueryGenerationError,
    SafetyViolationError,
    SchemaFetchError,
    QueryExecutionError,
    APIKeyError,
)

# Note: NLPQueryLogData is not imported here to avoid circular dependency
# Users should import directly: from app.apis.query_generation.schemas.internal import NLPQueryLogData

__all__ = [
    # From services (backward compatibility)
    'log_nlp_query',
    'update_usage_stats',
    'get_user_usage_stats',
    'estimate_cost',
    'count_tokens',
    'get_nlp_client',
    'validate_provider',
    'validate_query_type',
    'validate_model_config',
    # From utils folder
    'truncate_text',
    'format_nlp_response',
    'get_user_friendly_error_message',
    'append_warnings_section',
    'append_recommendations_section',
    'append_risk_level_section',
    'build_insert_impact_message',
    'build_delete_impact_message',
    'build_legacy_impact_message',
    'build_impact_warning_message',
    'get_execution_error_message',
    'create_connection_request',
    'build_connection_request_from_dict',
    'is_insert_query',
    'validate_database_type_for_insert',
    # Configuration utilities
    'model_config_extractor',
    'ModelConfigExtractor',
    'AIModelConfig',
    # Error handling utilities
    'error_handler',
    'ErrorHandler',
    'QueryGenerationError',
    'SafetyViolationError',
    'SchemaFetchError',
    'QueryExecutionError',
    'APIKeyError',
    # Note: NLPQueryLogData removed from __all__ to avoid circular import
    # Import directly: from app.apis.query_generation.schemas.internal import NLPQueryLogData
]

