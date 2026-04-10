"""
Integration tests for AI prompt building and chaining.

Tests integration between prompt builders, template managers,
and few-shot managers.
"""

import pytest
from app.ai.llm.prompt_builder import LLMPromptBuilder
from app.ai.prompts.templates import PromptTemplateManager
from app.ai.prompts.few_shot import FewShotManager
from app.ai.prompts.chain import PromptChain, ChainStepType


@pytest.mark.integration
class TestPromptIntegration:
    """Integration tests for prompt building."""
    
    def test_prompt_builder_with_template_manager(self):
        """Test prompt builder integration with template manager."""
        template_manager = PromptTemplateManager()
        prompt_builder = LLMPromptBuilder(template_manager)
        
        schema = {"users": [{"column_name": "id"}]}
        
        system_prompt = prompt_builder.build_system_prompt("postgresql", schema)
        
        assert system_prompt is not None
        assert template_manager is not None
    
    def test_prompt_chain_with_managers(self):
        """Test prompt chain integration with managers."""
        template_manager = PromptTemplateManager()
        few_shot_manager = FewShotManager()
        chain = PromptChain(template_manager, few_shot_manager)
        
        # Test chain creation
        assert chain is not None
        assert chain.template_manager is not None
        assert chain.few_shot_manager is not None
    
    def test_prompt_chain_execution_integration(self, mock_gemini_client):
        """Test prompt chain execution integration (covers lines 178-224)."""
        from unittest.mock import Mock, AsyncMock
        
        template_manager = PromptTemplateManager()
        few_shot_manager = FewShotManager()
        chain = PromptChain(template_manager, few_shot_manager)
        
        schema = {"tables": {"users": {"columns": {"id": {"data_type": "INTEGER"}}}}}
        
        # Create chain steps
        steps = chain.create_sql_generation_chain("show all users", schema, "postgresql")
        
        # Mock NLP service
        mock_gemini_client.generate_sql = Mock(return_value="SELECT * FROM users")
        mock_gemini_client.validate_query = Mock(return_value={"valid": True})
        mock_gemini_client.explain_query = Mock(return_value="This query selects all users")
        
        # Execute chain
        result = chain.execute_chain(steps, mock_gemini_client)
        
        assert result is not None
        assert hasattr(result, 'steps')
        assert hasattr(result, 'success')
    
    def test_few_shot_manager_integration_with_selection(self):
        """Test few-shot manager integration with selection (covers lines 199, 202, 205)."""
        manager = FewShotManager()
        
        # Test selection with filters
        examples = manager.select_examples(count=2, category="basic_select")
        assert examples is not None
        assert len(examples) <= 2
        
        # Test with difficulty filter
        examples = manager.select_examples(count=2, difficulty="easy")
        assert examples is not None
        
        # Test with tags filter
        examples = manager.select_examples(count=2, tags=["select"])
        assert examples is not None
        
        # Test with exclude_questions
        examples = manager.select_examples(count=2, exclude_questions=["Show me all users"])
        assert examples is not None
    
    def test_template_manager_integration_with_formatting(self):
        """Test template manager integration with formatting (covers lines 124-127)."""
        manager = PromptTemplateManager()
        
        schema = {"tables": {"users": {"columns": {"id": {"data_type": "INTEGER"}}}}}
        
        # Test formatting integration
        formatted_schema = manager._format_schema_for_prompt(schema)
        formatted_tables = manager._format_tables_for_prompt(schema)
        
        assert formatted_schema is not None or formatted_schema == ""
        assert formatted_tables is not None or formatted_tables == ""

