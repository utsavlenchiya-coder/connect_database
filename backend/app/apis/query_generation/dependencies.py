"""
Query Generation Dependencies

This module provides dependency injection functions for FastAPI endpoints.
"""

from app.apis.query_generation.services.orchestrator import query_orchestration_service


def get_orchestrator():
    """Get the query orchestration service instance.
    
    Returns:
        QueryOrchestrationService: The query orchestration service singleton.
    """
    return query_orchestration_service
