"""
Query Generation Module

This module handles AI-powered SQL query generation including:
- Natural language to SQL conversion
- Query validation and explanation
- Schema analysis
- Template-based query generation
- Multiple AI provider support (Gemini, OpenAI, Claude)
"""

from app.apis.query_generation.routes import router

__all__ = ['router']

