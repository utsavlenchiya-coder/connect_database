"""
Query Executor Dependencies

FastAPI dependencies for query execution endpoints.
"""

from app.apis.query_executor.services.query_service import QueryService
from app.database import get_db
from fastapi import Depends
from sqlalchemy.orm import Session


def get_query_service() -> QueryService:
    """
    Dependency that provides the Query Service.
    This makes testing easier (we can override this dependency).
    
    Returns:
        QueryService: Query service instance.
    """
    return QueryService()


def require_execute_query(db: Session = Depends(get_db)):
    """
    Dependency for executing queries - public access.
    
    Args:
        db (Session): SQLAlchemy database session.
    
    Returns:
        Session: Database session for query execution.
    """
    return db


__all__ = [
    'get_query_service',
    'require_execute_query',
]
