"""
Unit tests for app.ai.llm.openai_client module.

Tests OpenAIClient functionality.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch
from app.ai.llm.openai_client import OpenAIClient


@pytest.mark.unit
class TestOpenAIClient:
    """Unit tests for OpenAIClient."""
    
    def test_openai_client_initialization(self):
        """Test OpenAIClient initialization."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7
                }
            }
        }
        
        # Mock the OpenAI client
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_openai_class.return_value = mock_client
            
            client = OpenAIClient(config)
            
            assert client.config == config
            assert client.openai_config.get('api_key') == "test-api-key-1234567890"
    

    
    def test_openai_client_initialization_no_api_key(self):
        """Test OpenAIClient initialization without API key."""
        config = {
            "models": {
                "openai": {
                    "api_key": None,
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_openai_class.return_value = mock_client
            
            with pytest.raises(ValueError) as exc_info:
                OpenAIClient(config)
            
            assert "API key" in str(exc_info.value) or "key" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_call_api_success(self):
        """Test successful API call."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        # Mock the OpenAI API
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_response = Mock()
            mock_choice = Mock()
            mock_message = Mock()
            mock_message.content = "Test response"
            mock_choice.message = mock_message
            mock_response.choices = [mock_choice]
            
            # Create a mock chat completions structure
            mock_chat = Mock()
            mock_completions = Mock()
            mock_completions.create.return_value = mock_response
            mock_chat.completions = mock_completions
            mock_client.chat = mock_chat
            
            mock_openai_class.return_value = mock_client
            
            client = OpenAIClient(config)
            
            result = await client._call_api("test prompt")
            
            # Should return the response content
            assert result == "Test response"
    
    @pytest.mark.asyncio
    async def test_call_api_with_system_prompt(self):
        """Test API call with system prompt."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_response = Mock()
            mock_choice = Mock()
            mock_message = Mock()
            mock_message.content = "Test response"
            mock_choice.message = mock_message
            mock_response.choices = [mock_choice]
            
            mock_chat = Mock()
            mock_completions = Mock()
            mock_completions.create.return_value = mock_response
            mock_chat.completions = mock_completions
            mock_client.chat = mock_chat
            mock_openai_class.return_value = mock_client
            
            client = OpenAIClient(config)
            
            result = await client._call_api("test prompt", system_prompt="System prompt")
            
            # Verify system prompt was added to messages
            call_args = mock_completions.create.call_args
            messages = call_args[1]['messages']
            assert len(messages) == 2
            assert messages[0]["role"] == "system"
            assert messages[0]["content"] == "System prompt"
            assert messages[1]["role"] == "user"
            assert messages[1]["content"] == "test prompt"
    
    @pytest.mark.asyncio
    async def test_call_api_no_response(self):
        """Test API call with no response."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "max_retries": 1
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = []
            
            mock_chat = Mock()
            mock_completions = Mock()
            mock_completions.create.return_value = mock_response
            mock_chat.completions = mock_completions
            mock_client.chat = mock_chat
            mock_openai_class.return_value = mock_client
            
            client = OpenAIClient(config)
            
            with pytest.raises(RuntimeError) as exc_info:
                await client._call_api("test prompt")
            
            assert "response" in str(exc_info.value).lower() or "no response" in str(exc_info.value).lower()
    
    @pytest.mark.asyncio
    async def test_call_api_retry_logic(self):
        """Test API call retry logic."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "max_retries": 2
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            with patch('asyncio.sleep') as mock_sleep:
                mock_client = Mock()
                mock_response = Mock()
                mock_choice = Mock()
                mock_message = Mock()
                mock_message.content = "Test response"
                mock_choice.message = mock_message
                mock_response.choices = [mock_choice]
                
                mock_chat = Mock()
                mock_completions = Mock()
                # First call fails, second succeeds
                mock_completions.create.side_effect = [
                    ConnectionError("Connection error"),
                    mock_response
                ]
                mock_chat.completions = mock_completions
                mock_client.chat = mock_chat
                mock_openai_class.return_value = mock_client
                
                client = OpenAIClient(config)
                
                result = await client._call_api("test prompt")
                
                assert result == "Test response"
                assert mock_completions.create.call_count == 2
                mock_sleep.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_call_api_retry_exhausted(self):
        """Test API call with retries exhausted."""
        config = {
            "models": {
                "openai": {
                    "api_key": "test-api-key-1234567890",
                    "model": "gpt-4",
                    "max_tokens": 4000,
                    "temperature": 0.7,
                    "max_retries": 2
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            with patch('asyncio.sleep'):
                mock_client = Mock()
                mock_chat = Mock()
                mock_completions = Mock()
                mock_completions.create.side_effect = ConnectionError("Connection error")
                mock_chat.completions = mock_completions
                mock_client.chat = mock_chat
                mock_openai_class.return_value = mock_client
                
                client = OpenAIClient(config)
                
                with pytest.raises(RuntimeError) as exc_info:
                    await client._call_api("test prompt")
                
                assert "error" in str(exc_info.value).lower() or "failed" in str(exc_info.value).lower()
                assert mock_completions.create.call_count == 2
    
    def test_get_model_config_provider_not_found(self):
        """Test _get_model_config with provider not found."""
        config = {
            "models": {
                "other": {
                    "api_key": "test-key"
                }
            }
        }
        
        with patch('app.ai.llm.openai_client.OpenAI') as mock_openai_class:
            mock_client = Mock()
            mock_openai_class.return_value = mock_client
            
            # The error occurs during initialization when trying to get 'openai' config
            with pytest.raises(ValueError) as exc_info:
                OpenAIClient(config)
            
            assert "provider" in str(exc_info.value).lower() or "not found" in str(exc_info.value).lower() or "openai" in str(exc_info.value).lower()

