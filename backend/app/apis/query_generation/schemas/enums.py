"""
Enums for Query Generation Module

This module defines all enum types used across the query generation module.
"""

from enum import Enum

from app.core.settings import settings


class NLPProvider(str, Enum):
    """Supported NLP providers for AI-powered query generation.
    
    This enum defines the available natural language processing providers that
    can be used for SQL query generation, explanation, and validation. Each
    provider offers different models with varying capabilities, performance
    characteristics, and pricing.
    
    Supported Providers:
        - GROQ: Fast inference with low latency, supports various Llama models
        - GEMINI: Google's Gemini models with strong reasoning capabilities
        - OPENAI: OpenAI's GPT models with high accuracy and context understanding
    """
    GROQ = "groq"
    GEMINI = "gemini"
    OPENAI = "openai"

    @classmethod
    def from_settings(cls) -> "NLPProvider":
        """Get default NLP provider.
        
        Returns:
            NLPProvider: The default provider enum value (GROQ).
        """
        return cls.GROQ


class QueryType(str, Enum):
    """Types of NLP query operations supported by the system.
    
    This enum defines the different types of natural language processing
    operations that can be performed, each corresponding to a specific
    use case in the query generation workflow.
    
    Query Types:
        - SQL_GENERATION: Convert natural language to SQL query
        - QUERY_EXPLANATION: Explain what a SQL query does
        - QUERY_VALIDATION: Validate SQL query syntax and safety
        - SCHEMA_ANALYSIS: Analyze database schema structure
        - QUERY_REFINEMENT: Refine or modify an existing SQL query
    """
    SQL_GENERATION = "sql_generation"
    QUERY_EXPLANATION = "query_explanation"
    QUERY_VALIDATION = "query_validation"
    SCHEMA_ANALYSIS = "schema_analysis"
    QUERY_REFINEMENT = "query_refinement"


class ValidationStatus(str, Enum):
    """Validation status values for SQL query validation results.
    
    Represents the outcome of query validation operations, indicating
    whether a query is valid, invalid, or has warnings that should
    be addressed.
    
    Status Values:
        - VALID: Query is syntactically correct and safe to execute
        - INVALID: Query has errors and cannot be executed
        - WARNING: Query is valid but has potential issues or risks
    """
    VALID = "valid"
    INVALID = "invalid"
    WARNING = "warning"
