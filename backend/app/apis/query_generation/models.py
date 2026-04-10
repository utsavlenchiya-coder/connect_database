"""
AI/NLP SQLAlchemy Models

This module defines the database models for AI/NLP operations, usage tracking,
and query history.

Models:
    - NLPQueryHistory: Log of NLP query operations
    - NLPUsageStats: Track API usage and costs per user
    - PromptTemplate: Store custom prompt templates

Features:
    - Track all NLP operations (generation, validation, explanation)
    - Monitor API usage and costs
    - Store and manage custom prompts
    - Performance analytics
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, JSON, Enum as SQLEnum
from datetime import datetime, timezone
from typing import Dict, Any

from app.database import Base
from app.apis.query_generation.schemas import NLPProvider, QueryType


class NLPQueryHistory(Base):
    """NLPQueryHistory model for logging all NLP query operations.
    
    Attributes:
        id: Primary key.
        session_id: Optional session tracking identifier.
        query_type: Type of NLP operation (SQL generation, validation, etc.).
        provider: NLP provider used (openai, claude, gemini).
        input_text: User's natural language input (truncated).
        database_type: Target database type.
        schema_snapshot: Database schema at time of query (JSON).
        output_text: Generated SQL or response (truncated).
        success: Whether the operation succeeded.
        confidence_score: Confidence score (0.0 - 1.0).
        processing_time_ms: Processing time in milliseconds.
        tokens_used: Total tokens consumed.
        prompt_tokens: Tokens in prompt.
        completion_tokens: Tokens in completion.
        estimated_cost: Estimated cost in USD.
        error_message: Error message if failed.
        additional_metadata: Additional metadata (JSON).
        created_at: Timestamp of the operation.
    """
    
    __tablename__ = "nlp_query_histories"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(255), nullable=True, index=True)  # Optional session tracking
    
    # Operation details
    query_type = Column(SQLEnum(QueryType), nullable=False, index=True)
    provider = Column(SQLEnum(NLPProvider), nullable=False, index=True)
    
    # Input data (truncated for storage)
    input_text = Column(Text, nullable=False)  # First 2000 chars
    database_type = Column(String(50), nullable=True)
    schema_snapshot = Column(JSON, nullable=True)  # Store schema structure
    
    # Output data (truncated for storage)
    output_text = Column(Text, nullable=True)  # First 2000 chars
    success = Column(Boolean, nullable=False, index=True)
    confidence_score = Column(Float, nullable=True)
    
    # Performance metrics
    processing_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    estimated_cost = Column(Float, nullable=True)  # In USD
    
    # Error tracking
    error_message = Column(Text, nullable=True)
    
    # Additional metadata
    additional_metadata = Column(JSON, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    
    
    def __repr__(self):
        """Return string representation of the NLP query history object.
        
        Returns:
            str: String representation of NLPQueryHistory.
        """
        return f"<NLPQueryHistory(id={self.id}, type='{self.query_type}', provider='{self.provider}', success={self.success})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the NLP query history.
        """
        return {
            "id": self.id,
            "session_id": self.session_id,
            "query_type": self.query_type.value if hasattr(self.query_type, 'value') else str(self.query_type),
            "provider": self.provider.value if hasattr(self.provider, 'value') else str(self.provider),
            "input_text": self.input_text[:200] + "..." if len(self.input_text) > 200 else self.input_text,
            "database_type": self.database_type,
            "output_text": self.output_text[:200] + "..." if self.output_text and len(self.output_text) > 200 else self.output_text,
            "success": self.success,
            "confidence_score": self.confidence_score,
            "processing_time_ms": self.processing_time_ms,
            "tokens_used": self.tokens_used,
            "estimated_cost": self.estimated_cost,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class NLPUsageStats(Base):
    """NLPUsageStats model for tracking API usage and costs per user.
    
    Attributes:
        id: Primary key.
        session_id: Optional session tracking identifier.
        provider: NLP provider.
        total_queries: Total number of queries.
        successful_queries: Number of successful queries.
        failed_queries: Number of failed queries.
        total_tokens: Total tokens used.
        total_prompt_tokens: Total prompt tokens.
        total_completion_tokens: Total completion tokens.
        total_cost: Total cost in USD.
        average_cost_per_query: Average cost per query.
        average_processing_time_ms: Average processing time.
        period_start: Start of tracking period.
        period_end: End of tracking period.
        last_updated: Last update timestamp.
    """
    
    __tablename__ = "nlp_usage_stats"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(255), nullable=True, index=True)  # Optional session tracking
    provider = Column(SQLEnum(NLPProvider), nullable=False, index=True)
    
    # Usage metrics
    total_queries = Column(Integer, default=0, nullable=False)
    successful_queries = Column(Integer, default=0, nullable=False)
    failed_queries = Column(Integer, default=0, nullable=False)
    
    # Token usage
    total_tokens = Column(Integer, default=0, nullable=False)
    total_prompt_tokens = Column(Integer, default=0, nullable=False)
    total_completion_tokens = Column(Integer, default=0, nullable=False)
    
    # Cost tracking (in USD)
    total_cost = Column(Float, default=0.0, nullable=False)
    average_cost_per_query = Column(Float, default=0.0, nullable=False)
    
    # Performance metrics
    average_processing_time_ms = Column(Float, default=0.0, nullable=False)
    
    # Time period
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=True)
    last_updated = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    
    def __repr__(self):
        """Return string representation of the NLP usage stats object.
        
        Returns:
            str: String representation of NLPUsageStats.
        """
        return f"<NLPUsageStats(session_id={self.session_id}, provider='{self.provider}', queries={self.total_queries})>"
    
    def update_stats(
        self,
        success: bool,
        tokens: int = 0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        cost: float = 0.0,
        processing_time_ms: int = 0
    ):
        """Update usage statistics.
        
        Args:
            success: Whether the query succeeded.
            tokens: Total tokens used.
            prompt_tokens: Prompt tokens used.
            completion_tokens: Completion tokens used.
            cost: Cost in USD.
            processing_time_ms: Processing time in milliseconds.
        
        Returns:
            None: This method updates the instance in place.
        """
        self.total_queries += 1
        if success:
            self.successful_queries += 1
        else:
            self.failed_queries += 1
        
        self.total_tokens += tokens
        self.total_prompt_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_cost += cost
        
        # Update averages
        if self.total_queries > 0:
            self.average_cost_per_query = self.total_cost / self.total_queries
            
            # Update average processing time (running average)
            if processing_time_ms > 0:
                self.average_processing_time_ms = (
                    (self.average_processing_time_ms * (self.total_queries - 1) + processing_time_ms) / 
                    self.total_queries
                )
        
        self.last_updated = datetime.now(timezone.utc)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the NLP usage stats.
        """
        return {
            "id": self.id,
            "session_id": self.session_id,
            "provider": self.provider.value if hasattr(self.provider, 'value') else str(self.provider),
            "total_queries": self.total_queries,
            "successful_queries": self.successful_queries,
            "failed_queries": self.failed_queries,
            "success_rate": round(self.successful_queries / self.total_queries * 100, 2) if self.total_queries > 0 else 0,
            "total_tokens": self.total_tokens,
            "total_cost": round(self.total_cost, 4),
            "average_cost_per_query": round(self.average_cost_per_query, 6),
            "average_processing_time_ms": round(self.average_processing_time_ms, 2),
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }


class PromptTemplate(Base):
    """PromptTemplate model for storing custom prompt templates.
    
    Attributes:
        id: Primary key.
        name: Template name.
        description: Template description.
        template_type: Type of template (sql_generation, validation, etc.).
        template_text: The actual prompt template.
        variables: Required variables (JSON array).
        is_active: Whether the template is active.
        is_system: Whether it's a system template (not user-editable).
        usage_count: Number of times used.
        success_rate: Success rate when using this template.
        created_at: When the template was created.
        updated_at: Last update timestamp.
    """
    
    __tablename__ = "prompt_templates"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # Template details
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    template_type = Column(SQLEnum(QueryType), nullable=False, index=True)
    template_text = Column(Text, nullable=False)
    variables = Column(JSON, nullable=True)  # List of required variables
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)  # System templates can't be edited
    
    # Usage statistics
    usage_count = Column(Integer, default=0, nullable=False)
    success_rate = Column(Float, default=0.0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    
    def __repr__(self):
        """Return string representation of the prompt template object.
        
        Returns:
            str: String representation of PromptTemplate.
        """
        return f"<PromptTemplate(id={self.id}, name='{self.name}', type='{self.template_type}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the prompt template.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "template_type": self.template_type.value if hasattr(self.template_type, 'value') else str(self.template_type),
            "template_text": self.template_text,
            "variables": self.variables,
            "is_active": self.is_active,
            "is_system": self.is_system,
            "usage_count": self.usage_count,
            "success_rate": round(self.success_rate, 2),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


__all__ = [
    "NLPQueryHistory",
    "NLPUsageStats",
    "PromptTemplate",
]


