"""
Prompts Module

This module provides prompt engineering utilities.

Components:
    - PromptTemplateManager: Manage prompt templates
    - FewShotManager: Few-shot learning examples
    - PromptChain: Prompt chaining utilities
    - FewShotExample: Few-shot example data class

Usage:
    from app.ai.prompts import PromptTemplateManager, FewShotManager, PromptChain
    
    template_mgr = PromptTemplateManager()
    few_shot_mgr = FewShotManager()
    chain = PromptChain(template_mgr, few_shot_mgr)
"""

from .chain import PromptChain, ChainStep, ChainResult, ChainStepType
from .few_shot import FewShotManager, FewShotExample
from .templates import PromptTemplateManager

__all__ = [
    'PromptTemplateManager',
    'FewShotManager',
    'FewShotExample',
    'PromptChain',
    'ChainStep',
    'ChainResult',
    'ChainStepType',
]
