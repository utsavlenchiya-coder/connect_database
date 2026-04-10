"""
Unit tests for app.ai.llm.gemini_client module.

Tests GeminiClient functionality.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from app.ai.llm.gemini_client import GeminiClient


@pytest.mark.unit
class TestGeminiClient:
    """Unit tests for GeminiClient."""
    
    def test_gemini_client_initialization(self):
        """Test GeminiClient initialization."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_genai.GenerativeModel.return_value = mock_model
            
            client = GeminiClient(config)
            
            assert client.config == config
            assert client.gemini_config.get('api_key') == "test-api-key-1234567890"
    

    
    def test_gemini_client_initialization_no_api_key(self):
        """Test GeminiClient initialization without API key."""
        config = {
            "models": {
                "gemini": {
                    "api_key": None,
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_genai.GenerativeModel.return_value = mock_model
            
            with pytest.raises(ValueError) as exc_info:
                GeminiClient(config)
            
            assert "API key" in str(exc_info.value) or "key" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_call_api_success(self):
        """Test successful API call."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        # Mock the Gemini API
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = "Test response"
            mock_model.generate_content_async = AsyncMock(return_value=mock_response)
            mock_genai.GenerativeModel.return_value = mock_model
            
            client = GeminiClient(config)
            
            result = await client._call_api("test prompt")
            
            # Should return the response text
            assert result == "Test response"
    
    @pytest.mark.asyncio
    async def test_call_api_with_system_prompt(self):
        """Test API call with system prompt."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = "Test response"
            mock_model.generate_content_async = AsyncMock(return_value=mock_response)
            mock_genai.GenerativeModel.return_value = mock_model
            
            client = GeminiClient(config)
            
            result = await client._call_api("test prompt", system_prompt="System prompt")
            
            # Verify system prompt was combined
            call_args = mock_model.generate_content_async.call_args[0][0]
            assert "System prompt" in call_args
            assert "test prompt" in call_args
    
    @pytest.mark.asyncio
    async def test_call_api_no_response(self):
        """Test API call with no response."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_response = Mock()
            mock_response.text = None
            mock_model.generate_content_async = AsyncMock(return_value=mock_response)
            mock_genai.GenerativeModel.return_value = mock_model
            
            client = GeminiClient(config)
            
            with pytest.raises(RuntimeError) as exc_info:
                await client._call_api("test prompt")
            
            assert "response" in str(exc_info.value).lower() or "no response" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_call_api_retry_logic(self):
        """Test API call retry logic."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7,
                    "max_retries": 2
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            with patch('asyncio.sleep') as mock_sleep:
                mock_model = Mock()
                mock_response = Mock()
                mock_response.text = "Test response"
                
                # First call fails, second succeeds
                mock_model.generate_content_async = AsyncMock(side_effect=[
                    ConnectionError("Connection error"),
                    mock_response
                ])
                mock_genai.GenerativeModel.return_value = mock_model
                
                client = GeminiClient(config)
                
                result = await client._call_api("test prompt")
                
                assert result == "Test response"
                assert mock_model.generate_content_async.call_count == 2
                mock_sleep.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_call_api_retry_exhausted(self):
        """Test API call with retries exhausted."""
        config = {
            "models": {
                "gemini": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gemini-2.0-flash-exp",
                    "max_tokens": 2048,
                    "temperature": 0.7,
                    "max_retries": 2
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            with patch('asyncio.sleep'):
                mock_model = Mock()
                mock_model.generate_content_async = AsyncMock(side_effect=ConnectionError("Connection error"))
                mock_genai.GenerativeModel.return_value = mock_model
                
                client = GeminiClient(config)
                
                with pytest.raises(RuntimeError) as exc_info:
                    await client._call_api("test prompt")
                
                assert "error" in str(exc_info.value).lower() or "failed" in str(exc_info.value).lower()
                assert mock_model.generate_content_async.call_count == 2
    
    def test_get_model_config_provider_not_found(self):
        """Test _get_model_config with provider not found."""
        config = {
            "models": {
                "other": {
                    "api_key": "test-key"
                }
            }
        }
        
        with patch('app.ai.llm.gemini_client.genai') as mock_genai:
            mock_model = Mock()
            mock_genai.GenerativeModel.return_value = mock_model
            
            # The error occurs during initialization when trying to get 'gemini' config
            with pytest.raises(ValueError) as exc_info:
                GeminiClient(config)
            
            assert "provider" in str(exc_info.value).lower() or "not found" in str(exc_info.value).lower() or "gemini" in str(exc_info.value).lower()

