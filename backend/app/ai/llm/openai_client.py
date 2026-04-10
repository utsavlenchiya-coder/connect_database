"""
OpenAI Client for NLP Services

This module provides OpenAI-specific implementation for NLP services.
All common logic (schema formatting, prompt building, orchestration) is
handled by BaseNLPService and utility classes. This client only implements
the OpenAI-specific API calling logic.
"""

import asyncio
from typing import Dict, Any

from app.ai.llm.base import BaseNLPService
from app.core.constants import (
    ERROR_OPENAI_API_KEY_NOT_FOUND,
    ERROR_NO_RESPONSE_OPENAI_API,
    ERROR_FAILED_TO_GENERATE_SQL_QUERY,
    ERROR_PROVIDER_NOT_FOUND_IN_CONFIG,
)
from app.core.settings import settings
from openai import OpenAI


class OpenAIClient(BaseNLPService):
    """
    OpenAI client for NLP services.
    
    Minimal implementation that only handles OpenAI-specific API calls.
    All other functionality is inherited from BaseNLPService.
    """

    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize OpenAI client.
        
        Args:
            config (Optional[Dict[str, Any]]): Configuration dictionary (optional)
        """
        # Initialize base class (sets up prompt_builder, schema_formatter, etc.)
        super().__init__(config)

        if not self.config:
             raise ValueError(ERROR_PROVIDER_NOT_FOUND_IN_CONFIG.format(provider='openai'))

        # Get OpenAI-specific configuration
        self.openai_config = self._get_model_config('openai')

        # Validate API key
        api_key = self.openai_config.get('api_key')
        if not api_key:
            raise ValueError(ERROR_OPENAI_API_KEY_NOT_FOUND)

        # Initialize OpenAI client
        self.client = OpenAI(api_key=api_key, timeout=settings.AI_REQUEST_TIMEOUT)
        self.model = self.openai_config['model']
        self.max_tokens = self.openai_config['max_tokens']
        self.temperature = self.openai_config['temperature']
        self.max_retries = self.openai_config.get('max_retries', settings.DEFAULT_MAX_RETRIES)

    async def _call_api(
            self,
            prompt: str,
            system_prompt: str = None,
            temperature: float = None,
            max_tokens: int = None
    ) -> str:
        """
        Call OpenAI API with retry logic.
        
        This is the ONLY method that differs from other LLM clients.
        All other methods are inherited from BaseNLPService.
        
        Args:
            prompt (str): User prompt
            system_prompt (Optional[str]): System prompt (optional)
            temperature (Optional[float]): Temperature for generation (optional)
            max_tokens (Optional[int]): Max tokens for generation (optional)
            
        Returns:
            str: Generated text response
            
        Raises:
            Exception: If API call fails after retries
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        # Build messages for OpenAI Chat API
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        # Retry logic
        for attempt in range(self.max_retries):
            try:

                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temp,
                    max_tokens=tokens,
                )

                if response.choices and len(response.choices) > 0:
                    return response.choices[0].message.content
                else:
                    raise RuntimeError(ERROR_NO_RESPONSE_OPENAI_API)

            except (RuntimeError, ValueError, ConnectionError) as e:
                if attempt < self.max_retries - 1:
                    wait_time = (settings.RETRY_BACKOFF_BASE ** attempt)
                    await asyncio.sleep(wait_time)
                else:
                    raise RuntimeError(ERROR_FAILED_TO_GENERATE_SQL_QUERY.format(error=str(e))) from e

    def _get_model_config(self, provider: str) -> Dict[str, Any]:
        """
        Get model configuration for specified provider.
        
        Args:
            provider (str): NLP provider name
            
        Returns:
            Dict[str, Any]: Configuration dictionary
            
        Raises:
            ValueError: If provider not found in configuration
        """
        models_config = self.config.get('models', {})
        if provider not in models_config:
            raise ValueError(ERROR_PROVIDER_NOT_FOUND_IN_CONFIG.format(provider=provider))
        return models_config[provider]
