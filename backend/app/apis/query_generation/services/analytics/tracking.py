"""
Analytics Service

Tracks usage, logging, and statistics for NLP queries.
This service handles all analytics and usage tracking logic.
"""

import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, TYPE_CHECKING

from app.apis.query_generation.models import NLPQueryHistory, NLPUsageStats
from app.apis.query_generation.schemas.enums import NLPProvider
from app.apis.query_generation.utils.response_formatting import truncate_text
from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from app.apis.query_generation.schemas.internal import NLPQueryLogData
else:
    # Import at runtime to avoid circular dependency
    try:
        from app.apis.query_generation.schemas.internal import NLPQueryLogData
    except ImportError:
        NLPQueryLogData = Any  # Fallback for type hints
from app.core.constants import (
    ERROR_LOGGING_NLP_QUERY,
    ERROR_UPDATING_USAGE_STATS,
)

logger = logging.getLogger(__name__)


def log_nlp_query(
        db: Session,
        log_data: "NLPQueryLogData"
) -> NLPQueryHistory:
    """Log an NLP query to the database.
    
    Creates a new NLPQueryHistory record in the database with the provided
    log data. Also updates usage statistics if tokens or cost information
    is provided.
    
    Args:
        db (Session): SQLAlchemy database session for creating the record.
        log_data (NLPQueryLogData): NLPQueryLogData instance containing all logging parameters
            including query type, provider, input/output text, tokens, cost, etc.
        
    Returns:
        NLPQueryHistory: Created NLPQueryHistory record instance.
        
    Raises:
        Exception: If database operation fails, rolls back transaction and
            re-raises the exception.
    """
    try:
        # Truncate text fields
        input_text = truncate_text(log_data.input_text, 2000)
        output_text = truncate_text(log_data.output_text, 2000) if log_data.output_text else None
        error_message = truncate_text(log_data.error_message, 1000) if log_data.error_message else None

        # Create history record
        history = NLPQueryHistory(
            session_id=log_data.session_id,
            query_type=log_data.query_type,
            provider=log_data.provider,
            input_text=input_text,
            database_type=log_data.database_type,
            schema_snapshot=log_data.schema_snapshot,
            output_text=output_text,
            success=log_data.success,
            confidence_score=log_data.confidence_score,
            processing_time_ms=log_data.processing_time_ms,
            tokens_used=log_data.tokens_used,
            prompt_tokens=log_data.prompt_tokens,
            completion_tokens=log_data.completion_tokens,
            estimated_cost=log_data.estimated_cost,
            error_message=error_message,
            metadata=log_data.metadata
        )

        db.add(history)
        db.commit()
        db.refresh(history)

        # Update usage stats
        if log_data.tokens_used or log_data.estimated_cost:
            update_usage_stats(
                db=db,
                session_id=log_data.session_id,
                provider=log_data.provider,
                success=log_data.success,
                tokens=log_data.tokens_used or 0,
                prompt_tokens=log_data.prompt_tokens or 0,
                completion_tokens=log_data.completion_tokens or 0,
                cost=log_data.estimated_cost or 0.0,
                processing_time_ms=log_data.processing_time_ms or 0
            )

        logger.info(
            f"Logged NLP query: type={log_data.query_type}, provider={log_data.provider}, success={log_data.success}")

        return history

    except Exception as e:
        logger.error(ERROR_LOGGING_NLP_QUERY.format(error=str(e)), exc_info=True)
        db.rollback()
        raise


def update_usage_stats(
        db: Session,
        session_id: Optional[str] = None,
        provider: NLPProvider = None,
        success: bool = True,
        tokens: int = 0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cost: float = 0.0,
        processing_time_ms: int = 0
) -> NLPUsageStats:
    """
    Update usage statistics for a session and provider.
    
    Args:
        db (Session): Database session
        session_id (Optional[str]): Session ID
        provider (NLPProvider): NLP provider
        success (bool): Whether the query succeeded
        tokens (int): Total tokens used
        prompt_tokens (int): Prompt tokens used
        completion_tokens (int): Completion tokens used
        cost (float): Cost in USD
        processing_time_ms (int): Processing time in milliseconds
        
    Returns:
        NLPUsageStats: Updated NLPUsageStats record
    """
    try:
        # Get or create usage stats for current period (monthly)
        now = datetime.now(timezone.utc)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        stats = db.query(NLPUsageStats).filter(
            NLPUsageStats.session_id == session_id,
            NLPUsageStats.provider == provider,
            NLPUsageStats.period_start == period_start,
            NLPUsageStats.period_end == None
        ).first()

        if not stats:
            stats = NLPUsageStats(
                session_id=session_id,
                provider=provider,
                period_start=period_start
            )
            db.add(stats)

        # Update stats
        stats.update_stats(
            success=success,
            tokens=tokens,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost=cost,
            processing_time_ms=processing_time_ms
        )

        db.commit()
        db.refresh(stats)

        return stats

    except Exception as e:
        logger.error(ERROR_UPDATING_USAGE_STATS.format(error=str(e)), exc_info=True)
        db.rollback()
        raise


def get_user_usage_stats(
        db: Session,
        user_id: int,
        provider: Optional[NLPProvider] = None
) -> Dict[str, Any]:
    """Get usage statistics for a user.
    
    Retrieves usage statistics for a specific user, optionally filtered
    by provider. Calculates aggregate statistics across all providers.
    
    Args:
        db (Session): SQLAlchemy database session for querying statistics.
        user_id (int): User ID to get statistics for.
        provider (Optional[NLPProvider]): Optional provider filter (groq, gemini, openai).
            If None, returns statistics for all providers.
        
    Returns:
        Dict[str, Any]: Dictionary containing:
            - by_provider: List of statistics dictionaries per provider
            - aggregate: Dictionary with:
                - total_queries: Total number of queries
                - total_cost: Total cost in USD
                - total_tokens: Total tokens used
                - average_cost_per_query: Average cost per query
    """
    query = db.query(NLPUsageStats).filter(
        NLPUsageStats.user_id == user_id
    )

    if provider:
        query = query.filter(NLPUsageStats.provider == provider)

    stats = query.all()

    # Calculate aggregates
    total_queries = sum(s.total_queries for s in stats)
    total_cost = sum(s.total_cost for s in stats)
    total_tokens = sum(s.total_tokens for s in stats)

    return {
        "by_provider": [s.to_dict() for s in stats],
        "aggregate": {
            "total_queries": total_queries,
            "total_cost": round(total_cost, 4),
            "total_tokens": total_tokens,
            "average_cost_per_query": round(total_cost / total_queries, 6) if total_queries > 0 else 0
        }
    }

