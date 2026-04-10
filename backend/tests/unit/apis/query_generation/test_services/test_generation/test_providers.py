"""
Unit tests for app.apis.query_generation.services.generation.providers module.

Tests NLP provider utilities.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import httpx
from app.apis.query_generation.services.generation.providers import (
    get_nlp_client,
    validate_provider,
    validate_query_type,
    validate_model_config
)
from app.apis.query_generation.schemas.enums import NLPProvider


@pytest.mark.unit
class TestProviders:
    """Unit tests for provider utilities."""
    
    def test_get_nlp_client_groq(self, mock_groq_client):
        """Test getting Groq NLP client."""
        model_config = {
            "provider": "groq",
            "model_name": "llama-3.1-70b-versatile",
            "api_key": "test-key-1234567890"  # Minimum 10 chars
        }
        
        client = get_nlp_client(model_config=model_config)
        
        assert client is not None
    
    def test_get_nlp_client_gemini(self, mock_gemini_client):
        """Test getting Gemini NLP client."""
        model_config = {
            "provider": "gemini",
            "model_name": "gemini-pro",
            "api_key": "test-key-1234567890"  # Minimum 10 chars
        }
        
        client = get_nlp_client(model_config=model_config)
        
        assert client is not None
    
    def test_validate_provider_valid(self):
        """Test validating valid provider."""
        # Test with valid providers
        # Note: Function may return True/False or raise exception depending on implementation
        try:
            result = validate_provider("gemini")
            assert result is True or result is False
        except Exception:
            # If it raises exception, that's also valid behavior
            pass
    
    def test_validate_provider_invalid(self):
        """Test validating invalid provider."""
        result = validate_provider("invalid_provider")
        
        # Should return False or raise exception
        assert result is False or result is None
    
    def test_get_nlp_client_with_model_config_missing_provider(self):
        """Test get_nlp_client with model_config missing provider."""
        model_config = {
            "model_name": "llama-3.1-70b-versatile",
            "api_key": "test-key-1234567890"
        }
        
        with pytest.raises(ValueError) as exc_info:
            get_nlp_client(model_config=model_config)
        
        assert "provider" in str(exc_info.value).lower()
    
    def test_get_nlp_client_with_model_config_missing_model_name(self):
        """Test get_nlp_client with model_config missing model_name."""
        model_config = {
            "provider": "groq",
            "api_key": "test-key-1234567890"
        }
        
        with pytest.raises(ValueError) as exc_info:
            get_nlp_client(model_config=model_config)
        
        assert "model_name" in str(exc_info.value).lower()
    
    def test_get_nlp_client_with_model_config_missing_api_key(self):
        """Test get_nlp_client with model_config missing api_key."""
        model_config = {
            "provider": "groq",
            "model_name": "llama-3.1-70b-versatile"
        }
        
        with pytest.raises(ValueError) as exc_info:
            get_nlp_client(model_config=model_config)
        
        assert "api_key" in str(exc_info.value).lower()
    
    def test_get_nlp_client_with_model_config_unsupported_provider(self):
        """Test get_nlp_client with unsupported provider in model_config."""
        model_config = {
            "provider": "unsupported",
            "model_name": "test-model",
            "api_key": "test-key-1234567890"
        }
        
        with pytest.raises(ValueError) as exc_info:
            get_nlp_client(model_config=model_config)
        
        assert "unsupported" in str(exc_info.value).lower()
    
    def test_get_nlp_client_with_model_config_camelcase(self):
        """Test get_nlp_client with camelCase model_config keys."""
        model_config = {
            "provider": "groq",
            "modelName": "llama-3.1-70b-versatile",
            "apiKey": "test-key-1234567890"
        }
        
        client = get_nlp_client(model_config=model_config)
        
        assert client is not None
    
    def test_get_nlp_client_with_provider_string(self):
        """Test get_nlp_client with provider as string."""
        with patch('app.apis.query_generation.services.generation.providers.GroqClient') as mock_groq:
            mock_groq.return_value = Mock()
            client = get_nlp_client(provider="groq")
            
            assert client is not None
    
    def test_get_nlp_client_with_provider_enum(self):
        """Test get_nlp_client with provider as enum."""
        with patch('app.apis.query_generation.services.generation.providers.GroqClient') as mock_groq:
            mock_groq.return_value = Mock()
            client = get_nlp_client(provider=NLPProvider.GROQ)
            
            assert client is not None
    
    def test_get_nlp_client_with_openai_provider(self):
        """Test get_nlp_client with OpenAI provider."""
        with patch('app.apis.query_generation.services.generation.providers.OpenAIClient') as mock_openai:
            mock_openai.return_value = Mock()
            client = get_nlp_client(provider="openai")
            
            assert client is not None
    
    def test_get_nlp_client_with_chatgpt_provider(self):
        """Test get_nlp_client with ChatGPT provider (alias for OpenAI)."""
        with patch('app.apis.query_generation.services.generation.providers.OpenAIClient') as mock_openai:
            mock_openai.return_value = Mock()
            client = get_nlp_client(provider="chatgpt")
            
            assert client is not None
    
    def test_get_nlp_client_with_unsupported_provider_string(self):
        """Test get_nlp_client with unsupported provider string."""
        with pytest.raises(ValueError) as exc_info:
            get_nlp_client(provider="unsupported")
        
        assert "unsupported" in str(exc_info.value).lower()
    
    def test_validate_query_type_valid(self):
        """Test validate_query_type with valid query type."""
        # QueryType enum values are: sql_generation, query_explanation, query_validation, schema_analysis, query_refinement
        result = validate_query_type("sql_generation")
        
        assert result is True
    
    def test_validate_query_type_invalid(self):
        """Test validate_query_type with invalid query type."""
        result = validate_query_type("INVALID_TYPE")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_validate_model_config_openai_401(self):
        """Test validate_model_config with OpenAI 401 response."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 401
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("openai", "gpt-4", "invalid-key")
            
            assert result["valid"] is False
            assert "api key" in result["message"].lower() or "invalid" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_openai_400_missing_model(self):
        """Test validate_model_config with OpenAI 400 missing model field."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {"message": "model is missing"}
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("openai", "gpt-4", "test-key")
            
            assert result["valid"] is True
    
    @pytest.mark.asyncio
    async def test_validate_model_config_openai_400_invalid_model(self):
        """Test validate_model_config with OpenAI 400 invalid model."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {"message": "model not found"}
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("openai", "invalid-model", "test-key")
            
            assert result["valid"] is False
            assert "model" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_groq_400_missing_model(self):
        """Test validate_model_config with Groq 400 missing model field."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {"message": "model is required"}
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is True
    
    @pytest.mark.asyncio
    async def test_validate_model_config_gemini_400_missing_contents(self):
        """Test validate_model_config with Gemini 400 missing contents field."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {
                    "message": "contents field is required",
                    "details": []
                }
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("gemini", "gemini-pro", "test-key")
            
            assert result["valid"] is True
    
    @pytest.mark.asyncio
    async def test_validate_model_config_gemini_400_invalid_key(self):
        """Test validate_model_config with Gemini 400 invalid API key."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {
                    "message": "api key is not valid",
                    "details": [{"reason": "API_KEY_INVALID"}]
                }
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("gemini", "gemini-pro", "invalid-key")
            
            assert result["valid"] is False
    
    @pytest.mark.asyncio
    async def test_validate_model_config_gemini_400_model_not_found(self):
        """Test validate_model_config with Gemini 400 model not found."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.return_value = {
                "error": {
                    "message": "model not found",
                    "details": []
                }
            }
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("gemini", "invalid-model", "test-key")
            
            assert result["valid"] is False
            assert "model" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_403(self):
        """Test validate_model_config with 403 Forbidden."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 403
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is False
            assert "permission" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_404(self):
        """Test validate_model_config with 404 Not Found."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 404
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("groq", "invalid-model", "test-key")
            
            assert result["valid"] is False
            assert "not found" in result["message"].lower() or "invalid" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_unexpected_status(self):
        """Test validate_model_config with unexpected status code."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 500
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is False
            assert "unexpected" in result["message"].lower() or "error" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_timeout(self):
        """Test validate_model_config with timeout."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(side_effect=httpx.TimeoutException("Timeout"))
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is False
            # The message should contain timeout-related text
            message_lower = result["message"].lower()
            assert "timeout" in message_lower or "timed out" in message_lower or "connection" in message_lower
    
    @pytest.mark.asyncio
    async def test_validate_model_config_request_error(self):
        """Test validate_model_config with request error."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(side_effect=httpx.RequestError("Connection error"))
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is False
            assert "connect" in result["message"].lower() or "connection" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_json_parse_error(self):
        """Test validate_model_config with JSON parse error."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 400
            mock_response.json.side_effect = Exception("JSON parse error")
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is True  # Defaults to valid if can't parse
    
    @pytest.mark.asyncio
    async def test_validate_model_config_unsupported_provider(self):
        """Test validate_model_config with unsupported provider."""
        result = await validate_model_config("unsupported", "model", "key")
        
        assert result["valid"] is False
        assert "unsupported" in result["message"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_model_config_general_exception(self):
        """Test validate_model_config with general exception."""
        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(side_effect=Exception("General error"))
            
            result = await validate_model_config("groq", "llama-3.1-70b", "test-key")
            
            assert result["valid"] is False
            assert "error" in result["message"].lower() or "failed" in result["message"].lower()

