"""
LLM Module

This module provides LLM (Large Language Model) client implementations
and utility classes for schema formatting and prompt building.

Clients:
    - GroqClient: Groq LLM client (default)
    - GeminiClient: Google Gemini client (optional)
    - OpenAIClient: OpenAI GPT client (optional)
    - BaseNLPService: Base class with template method pattern

Utilities:
    - SchemaFormatter: Utility class for formatting database schemas
    - LLMPromptBuilder: Utility class for building LLM prompts

Usage:
    from app.ai.llm import GroqClient
    
    groq_client = GroqClient()
    
    # Or use utilities directly
    from app.ai.llm import SchemaFormatter
    formatted_schema = SchemaFormatter.format_schema('postgresql', schema)
"""

from .base import BaseNLPService
from .groq_client import GroqClient
from .gemini_client import GeminiClient
from .openai_client import OpenAIClient
from .formatters import SchemaFormatter
from .prompt_builder import LLMPromptBuilder

__all__ = [
    'BaseNLPService',
    'GroqClient',
    'GeminiClient',
    'OpenAIClient',
    'SchemaFormatter',
    'LLMPromptBuilder',
]
