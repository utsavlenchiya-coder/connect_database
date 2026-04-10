"""
AI Core Module

This module provides core AI/LLM functionality for the application.

Components:
    - llm: LLM client implementations (Groq, Gemini, OpenAI)
    - prompts: Prompt engineering utilities (templates, few-shot, chains)

Features:
    - Multiple LLM provider support (default: Groq)
    - Prompt template management
    - Few-shot learning
    - Prompt chaining
    - Token counting and optimization

Version: 1.0.0
"""

__version__ = "1.0.0"

__all__ = ["llm", "prompts"]

