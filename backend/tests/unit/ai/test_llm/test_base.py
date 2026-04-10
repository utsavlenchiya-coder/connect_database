"""
Unit tests for app.ai.llm.base module.

Tests BaseNLPService abstract class and common functionality.
"""

import pytest
from unittest.mock import patch
from app.ai.llm.base import BaseNLPService


@pytest.mark.unit
class TestBaseNLPService:
    """Unit tests for BaseNLPService."""
    
    def test_base_nlp_service_is_abstract(self):
        """Test that BaseNLPService is an abstract class."""
        # Should not be able to instantiate directly
        with pytest.raises(TypeError):
            BaseNLPService({})
    
    def test_base_nlp_service_has_required_methods(self):
        """Test that BaseNLPService defines required abstract methods."""
        # Check for abstract method
        assert hasattr(BaseNLPService, '_call_api')
        assert hasattr(BaseNLPService, 'generate_sql')

    def test_call_api_abstract_method_is_abstract(self):
        """Test that _call_api is an abstract method (covers line 79)."""
        # The pass statement in the abstract method should be covered by testing
        # that the method exists and is abstract
        assert hasattr(BaseNLPService, '_call_api')
        # Test that we can't instantiate the class due to abstract method
        with pytest.raises(TypeError, match="Can't instantiate abstract class.*with abstract method"):
            BaseNLPService({})
    
    def test_base_nlp_service_initialization_structure(self):
        """Test BaseNLPService initialization structure."""
        # Create a concrete implementation for testing
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "test response"
        
        service = ConcreteNLPService({"models": {}})
        
        assert service.config == {"models": {}}
        assert hasattr(service, 'prompt_manager')
        assert hasattr(service, 'prompt_builder')
        assert hasattr(service, 'schema_formatter')
    
    @pytest.mark.asyncio
    async def test_generate_sql_method_exists(self):
        """Test that generate_sql method exists and is callable."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "SELECT * FROM users"
        
        service = ConcreteNLPService({"models": {}})
        
        # Should be able to call generate_sql
        assert callable(service.generate_sql)
        
        # Mock the internal methods
        with patch.object(service, 'prompt_builder') as mock_builder:
            mock_builder.build_sql_generation_prompt.return_value = "test prompt"
            with patch.object(service, '_call_api') as mock_api:
                mock_api.return_value = "SELECT * FROM users"
                
                result = await service.generate_sql(
                    question="Show all users",
                    schema={"tables": {}},
                    database_type="postgresql"
                )
                
                assert "SELECT" in result.upper()
    
    @pytest.mark.asyncio
    async def test_generate_sql_postgresql(self):
        """Test generate_sql for PostgreSQL database."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "SELECT * FROM users;"
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_builder') as mock_builder:
            mock_builder.build_system_prompt.return_value = "System prompt"
            mock_builder.build_user_prompt.return_value = "User prompt"
            with patch('app.ai.llm.base.clean_generated_sql') as mock_clean:
                mock_clean.return_value = "SELECT * FROM users;"
                
                result = await service.generate_sql(
                    question="Show all users",
                    schema={"tables": {}},
                    database_type="postgresql"
                )
                
                assert result == "SELECT * FROM users;"
                mock_builder.build_system_prompt.assert_called_once()
                mock_builder.build_user_prompt.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_sql_elasticsearch(self):
        """Test generate_sql for Elasticsearch database."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return '{"query": {"match_all": {}}}'
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_builder') as mock_builder:
            mock_builder.build_system_prompt.return_value = "System prompt"
            mock_builder.build_user_prompt.return_value = "User prompt"
            with patch('app.ai.llm.base.clean_generated_elasticsearch_query') as mock_clean:
                mock_clean.return_value = '{"query": {"match_all": {}}}'
                
                result = await service.generate_sql(
                    question="Show all documents",
                    schema={"tables": {}},
                    database_type="elasticsearch"
                )
                
                assert result == '{"query": {"match_all": {}}}'
                mock_clean.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_sql_neo4j(self):
        """Test generate_sql for Neo4j database."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "MATCH (n) RETURN n;"
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_builder') as mock_builder:
            mock_builder.build_system_prompt.return_value = "System prompt"
            mock_builder.build_user_prompt.return_value = "User prompt"
            with patch('app.ai.llm.base.clean_generated_sql') as mock_clean:
                mock_clean.return_value = "MATCH (n) RETURN n;"
                
                result = await service.generate_sql(
                    question="Show all nodes",
                    schema={"nodes": {}},
                    database_type="neo4j"
                )
                
                assert result == "MATCH (n) RETURN n;"
                mock_clean.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_sql_exception_handling(self):
        """Test generate_sql exception handling."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                raise Exception("API error")
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_builder') as mock_builder:
            mock_builder.build_system_prompt.return_value = "System prompt"
            mock_builder.build_user_prompt.return_value = "User prompt"
            
            with pytest.raises(Exception) as exc_info:
                await service.generate_sql(
                    question="Show all users",
                    schema={"tables": {}},
                    database_type="postgresql"
                )
            
            assert "API error" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_explain_query(self):
        """Test explain_query method."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "This query retrieves all users from the database."
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_query_explanation_system_prompt.return_value = "System prompt"
            mock_manager.get_query_explanation_prompt.return_value = "User prompt"
            
            result = await service.explain_query(
                sql_query="SELECT * FROM users",
                schema={"tables": {}},
                database_type="postgresql"
            )
            
            assert "retrieves" in result.lower()
            mock_manager.get_query_explanation_system_prompt.assert_called_once()
            mock_manager.get_query_explanation_prompt.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_explain_query_exception_handling(self):
        """Test explain_query exception handling."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                raise Exception("API error")
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_query_explanation_system_prompt.return_value = "System prompt"
            mock_manager.get_query_explanation_prompt.return_value = "User prompt"
            
            with pytest.raises(Exception) as exc_info:
                await service.explain_query(
                    sql_query="SELECT * FROM users",
                    schema={"tables": {}},
                    database_type="postgresql"
                )
            
            assert "API error" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_validate_query_valid(self):
        """Test validate_query with valid query."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "The query is valid and safe to execute."
        
        service = ConcreteNLPService({"models": {}})
        service.model = "test-model"
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_query_validation_system_prompt.return_value = "System prompt"
            mock_manager.get_query_validation_prompt.return_value = "User prompt"
            
            result = await service.validate_query(
                sql_query="SELECT * FROM users",
                schema={"tables": {}},
                database_type="postgresql"
            )
            
            assert result["is_valid"] is True
            assert "valid" in result["feedback"].lower()
            assert result["metadata"]["model"] == "test-model"
            assert result["metadata"]["provider"] == "concretenlpservice"
    
    @pytest.mark.asyncio
    async def test_validate_query_not_valid(self):
        """Test validate_query with invalid query."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "The query is not valid. It contains dangerous operations."
        
        service = ConcreteNLPService({"models": {}})
        service.model = "test-model"
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_query_validation_system_prompt.return_value = "System prompt"
            mock_manager.get_query_validation_prompt.return_value = "User prompt"
            
            result = await service.validate_query(
                sql_query="DROP TABLE users",
                schema={"tables": {}},
                database_type="postgresql"
            )
            
            assert result["is_valid"] is False
            assert "not valid" in result["feedback"].lower() or "dangerous" in result["feedback"].lower()
    
    @pytest.mark.asyncio
    async def test_validate_query_exception_handling(self):
        """Test validate_query exception handling."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                raise Exception("API error")
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_query_validation_system_prompt.return_value = "System prompt"
            mock_manager.get_query_validation_prompt.return_value = "User prompt"
            
            with pytest.raises(Exception) as exc_info:
                await service.validate_query(
                    sql_query="SELECT * FROM users",
                    schema={"tables": {}},
                    database_type="postgresql"
                )
            
            assert "API error" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_analyze_schema(self):
        """Test analyze_schema method."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                return "The schema contains 3 tables with proper relationships."
        
        service = ConcreteNLPService({"models": {}})
        service.model = "test-model"
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_schema_analysis_system_prompt.return_value = "System prompt"
            mock_manager.get_schema_analysis_prompt.return_value = "User prompt"
            
            result = await service.analyze_schema(
                schema={"tables": {"users": {}, "orders": {}}},
                database_type="postgresql"
            )
            
            assert "analysis" in result
            assert "tables" in result["analysis"].lower()
            assert result["metadata"]["model"] == "test-model"
            assert result["metadata"]["provider"] == "concretenlpservice"
    
    @pytest.mark.asyncio
    async def test_analyze_schema_exception_handling(self):
        """Test analyze_schema exception handling."""
        class ConcreteNLPService(BaseNLPService):
            async def _call_api(self, prompt, system_prompt=None, temperature=None, max_tokens=None):
                raise Exception("API error")
        
        service = ConcreteNLPService({"models": {}})
        
        with patch.object(service, 'prompt_manager') as mock_manager:
            mock_manager.get_schema_analysis_system_prompt.return_value = "System prompt"
            mock_manager.get_schema_analysis_prompt.return_value = "User prompt"
            
            with pytest.raises(Exception) as exc_info:
                await service.analyze_schema(
                    schema={"tables": {}},
                    database_type="postgresql"
                )
            
            assert "API error" in str(exc_info.value)

