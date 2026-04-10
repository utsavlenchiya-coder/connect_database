"""
Query Executor Models

SQLAlchemy models for query execution history and logs.
"""

from datetime import datetime, timezone
from typing import Dict, Any

from app.database import Base
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text


class ExecutorQueryHistory(Base):
    """
    QueryHistory model for logging executed queries.
    
    Attributes:
        id: Primary key
        connection_id: Foreign key to saved_connections table (optional)
        database_type: Type of database
        query_text: The SQL query executed (first 1000 chars)
        query_type: Type of query (SELECT, INSERT, UPDATE, DELETE, etc.)
        row_count: Number of rows returned/affected
        execution_time_ms: Execution time in milliseconds
        success: Whether the query succeeded
        error_message: Error message if failed
        created_at: When the query was executed
    """

    __tablename__ = "executor_query_histories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    connection_id = Column(Integer, nullable=True, index=True)
    session_id = Column(String(255), nullable=True, index=True)

    # Query information
    database_type = Column(String(50), nullable=False, index=True)
    query_text = Column(Text, nullable=False)
    query_type = Column(String(50), nullable=True, index=True)

    # Execution results
    row_count = Column(Integer, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    success = Column(Boolean, nullable=False, index=True)
    error_message = Column(Text, nullable=True)

    # Timestamp
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    def __repr__(self):
        """
        Return string representation of the query history object.
        
        Returns:
            str: String representation of ExecutorQueryHistory.
        """
        return f"<ExecutorQueryHistory(id={self.id}, type='{self.query_type}', success={self.success})>"

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary.
        
        Returns:
            Dict[str, Any]: Dictionary representation of the query history.
        """
        return {
            "id": self.id,
            "connection_id": self.connection_id,
            "database_type": self.database_type,
            "query_text": self.query_text[:200] + "..." if len(self.query_text) > 200 else self.query_text,
            "query_type": self.query_type,
            "row_count": self.row_count,
            "execution_time_ms": self.execution_time_ms,
            "success": self.success,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


__all__ = [
    "ExecutorQueryHistory",
]
