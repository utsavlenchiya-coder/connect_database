"""
Gemini Client for NLP Services

This module provides Google Gemini-specific implementation for NLP services.
All common logic (schema formatting, prompt building, orchestration) is
handled by BaseNLPService and utility classes. This client only implements
the Gemini-specific API calling logic.
"""

import asyncio
from typing import Dict, Any

import google.generativeai as genai
from app.ai.llm.base import BaseNLPService
from app.core.constants import (
    ERROR_GEMINI_API_KEY_NOT_FOUND,
    ERROR_NO_RESPONSE_GEMINI_API,
    ERROR_FAILED_TO_GENERATE_SQL_QUERY,
    ERROR_PROVIDER_NOT_FOUND_IN_CONFIG,
)
from app.core.settings import settings


class GeminiClient(BaseNLPService):
    """
    Gemini client for NLP services.
    
    Minimal implementation that only handles Gemini-specific API calls.
    All other functionality is inherited from BaseNLPService.
    """

    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize Gemini client.
        
        Args:
            config (Optional[Dict[str, Any]]): Configuration dictionary (optional)
        """
        # Initialize base class (sets up prompt_builder, schema_formatter, etc.)
        super().__init__(config)

        # Initialize base class (sets up prompt_builder, schema_formatter, etc.)
        super().__init__(config)

        if not self.config:
             raise ValueError(ERROR_PROVIDER_NOT_FOUND_IN_CONFIG.format(provider='gemini'))

        # Get Gemini-specific configuration
        self.gemini_config = self._get_model_config('gemini')

        # Validate API key
        api_key = self.gemini_config.get('api_key')
        if not api_key:
            raise ValueError(ERROR_GEMINI_API_KEY_NOT_FOUND)

        # Configure Google Generative AI
        genai.configure(api_key=api_key)

        # Initialize Gemini model
        self.model_name = self.gemini_config['model']
        self.model = genai.GenerativeModel(self.model_name)
        self.max_tokens = self.gemini_config['max_tokens']
        self.temperature = self.gemini_config['temperature']
        self.max_retries = self.gemini_config.get('max_retries', settings.DEFAULT_MAX_RETRIES)

    async def _call_api(
            self,
            prompt: str,
            system_prompt: str = None,
            temperature: float = None,
            max_tokens: int = None
    ) -> str:
        """
        Call Gemini API with retry logic.
        
        This is the ONLY method that differs from other LLM clients.
        All other methods are inherited from BaseNLPService.
        
        Args:
            prompt (str): User prompt
            system_prompt (Optional[str]): System prompt (optional, will be combined with user prompt)
            temperature (Optional[float]): Temperature for generation (optional)
            max_tokens (Optional[int]): Max tokens for generation (optional)
            
        Returns:
            str: Generated text response
            
        Raises:
            Exception: If API call fails after retries
        """
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens

        # Combine system and user prompts for Gemini
        # (Gemini doesn't have separate system/user message structure like OpenAI/Groq)
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        generation_config = {
            'temperature': temp,
            'max_output_tokens': tokens,
        }

        # Retry logic
        for attempt in range(self.max_retries):
            try:

                # Execute with timeout
                response = await asyncio.wait_for(
                    self.model.generate_content_async(
                        full_prompt,
                        generation_config=generation_config
                    ),
                    timeout=settings.AI_REQUEST_TIMEOUT
                )

                if response and response.text:
                    return response.text
                else:
                    raise RuntimeError(ERROR_NO_RESPONSE_GEMINI_API)

            except (RuntimeError, ValueError, ConnectionError, asyncio.TimeoutError) as e:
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
