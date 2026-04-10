"""
Unit tests for app.ai.prompts.chain module.

Tests PromptChain functionality.
"""

import pytest
from unittest.mock import Mock, patch
from app.ai.prompts.chain import (
    PromptChain,
    ChainStepType,
    ChainStep,
    ChainResult
)
from app.ai.prompts.templates import PromptTemplateManager
from app.ai.prompts.few_shot import FewShotManager


@pytest.mark.unit
class TestPromptChain:
    """Unit tests for PromptChain."""
    
    def test_prompt_chain_initialization(self):
        """Test PromptChain initialization."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        
        chain = PromptChain(template_manager, few_shot_manager)
        
        assert chain.template_manager == template_manager
        assert chain.few_shot_manager == few_shot_manager
        assert chain.steps == []
    
    def test_chain_step_creation(self):
        """Test creating a chain step."""
        step = ChainStep(
            step_type=ChainStepType.SQL_GENERATION,
            input_data={"question": "Show all users"}
        )
        
        assert step.step_type == ChainStepType.SQL_GENERATION
        assert step.input_data is not None
        assert step.success is False
    
    def test_chain_result_creation(self):
        """Test creating a chain result."""
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={"question": "Show all users"},
                success=True
            )
        ]
        
        result = ChainResult(steps=steps, success=True)
        
        assert result.steps == steps
        assert result.success is True
        assert len(result.steps) == 1
    
    def test_create_sql_generation_chain(self):
        """Test creating SQL generation chain."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        chain_steps = chain.create_sql_generation_chain(
            question="Show all users",
            schema={}
        )
        
        assert chain_steps is not None
        assert isinstance(chain_steps, list)
    
    def test_create_query_refinement_chain(self):
        """Test creating query refinement chain (covers lines 145-165)."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        schema = {"tables": {"users": {}}}
        validation_result = {"valid": False, "issues": ["Missing LIMIT"]}
        
        steps = chain.create_query_refinement_chain(
            "show all users",
            "SELECT * FROM users",
            validation_result,
            schema,
            "postgresql"
        )
        
        assert len(steps) == 2
        assert steps[0].step_type == ChainStepType.QUERY_REFINEMENT
        assert steps[1].step_type == ChainStepType.QUERY_VALIDATION
    
    def test_execute_chain_success(self):
        """Test executing chain successfully (covers lines 178-224)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.generate_sql = Mock(return_value="SELECT * FROM users")
        nlp_service.validate_query = Mock(return_value={"valid": True})
        nlp_service.explain_query = Mock(return_value="This query selects all users")
        
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={"question": "show users", "schema": {}, "database_type": "postgresql"}
            )
        ]
        
        result = chain.execute_chain(steps, nlp_service)
        
        assert result is not None
        assert result.success is True
        assert len(result.steps) > 0
    
    def test_execute_chain_with_exception(self):
        """Test executing chain with exception (covers lines 178-224)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.generate_sql = Mock(side_effect=Exception("NLP error"))
        
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={"question": "show users", "schema": {}, "database_type": "postgresql"}
            )
        ]
        
        result = chain.execute_chain(steps, nlp_service)
        
        assert result is not None
        assert result.success is False
        assert len(result.steps) > 0
        assert result.steps[0].success is False
    
    def test_execute_chain_stop_on_failure(self):
        """Test executing chain stops on failure (covers lines 178-224)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.generate_sql = Mock(return_value="SELECT * FROM users")
        
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={"question": "show users", "schema": {}, "database_type": "postgresql"}
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_VALIDATION,
                input_data={"schema": {}, "database_type": "postgresql"}
            )
        ]
        
        # Mock _execute_step to return success=False for first step
        def mock_execute_step(step, nlp, prev):
            if step.step_type == ChainStepType.SQL_GENERATION:
                return {"sql_query": "SELECT * FROM users"}
            return {}
        
        chain._execute_step = mock_execute_step
        
        result = chain.execute_chain(steps, nlp_service)
        
        assert result is not None
    
    def test_execute_query_validation_step(self):
        """Test execute query validation step (covers lines 308-324)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.validate_query = Mock(return_value={"valid": True})
        
        previous_steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={},
                output_data={"sql_query": "SELECT * FROM users"}
            )
        ]
        
        step = ChainStep(
            step_type=ChainStepType.QUERY_VALIDATION,
            input_data={"schema": {}, "database_type": "postgresql"}
        )
        
        result = chain._execute_query_validation_step(step, nlp_service, previous_steps)
        
        assert result is not None
        assert "validation_result" in result
        assert "sql_query" in result
    
    def test_execute_query_validation_step_no_sql(self):
        """Test execute query validation step with no SQL (covers lines 308-324)."""
        from unittest.mock import Mock
        from app.core.constants import ERROR_NO_SQL_QUERY_FOR_VALIDATION
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        step = ChainStep(
            step_type=ChainStepType.QUERY_VALIDATION,
            input_data={"schema": {}, "database_type": "postgresql"}
        )
        
        with pytest.raises(ValueError, match=ERROR_NO_SQL_QUERY_FOR_VALIDATION):
            chain._execute_query_validation_step(step, nlp_service, [])
    
    def test_execute_query_explanation_step(self):
        """Test execute query explanation step (covers lines 349-365)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.explain_query = Mock(return_value="This query selects all users")
        
        previous_steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={},
                output_data={"sql_query": "SELECT * FROM users"}
            )
        ]
        
        step = ChainStep(
            step_type=ChainStepType.QUERY_EXPLANATION,
            input_data={"schema": {}, "database_type": "postgresql"}
        )
        
        result = chain._execute_query_explanation_step(step, nlp_service, previous_steps)
        
        assert result is not None
        assert "explanation" in result
        assert "sql_query" in result
    
    def test_execute_query_explanation_step_no_sql(self):
        """Test execute query explanation step with no SQL (covers lines 349-365)."""
        from unittest.mock import Mock
        from app.core.constants import ERROR_NO_SQL_QUERY_FOR_EXPLANATION
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        step = ChainStep(
            step_type=ChainStepType.QUERY_EXPLANATION,
            input_data={"schema": {}, "database_type": "postgresql"}
        )
        
        with pytest.raises(ValueError, match=ERROR_NO_SQL_QUERY_FOR_EXPLANATION):
            chain._execute_query_explanation_step(step, nlp_service, [])
    
    def test_execute_schema_analysis_step(self):
        """Test execute schema analysis step (covers lines 383-390)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        nlp_service.analyze_schema = Mock(return_value={"tables": 1})
        
        step = ChainStep(
            step_type=ChainStepType.SCHEMA_ANALYSIS,
            input_data={"schema": {}, "database_type": "postgresql"}
        )
        
        result = chain._execute_schema_analysis_step(step, nlp_service)
        
        assert result is not None
        assert "analysis_result" in result
    
    def test_execute_query_refinement_step(self):
        """Test execute query refinement step (covers lines 413-429)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        nlp_service = Mock()
        
        step = ChainStep(
            step_type=ChainStepType.QUERY_REFINEMENT,
            input_data={
                "original_question": "show users",
                "original_sql": "SELECT * FROM users",
                "validation_result": {"suggestions": ["Add LIMIT"]},
                "schema": {},
                "database_type": "postgresql"
            }
        )
        
        result = chain._execute_query_refinement_step(step, nlp_service, [])
        
        assert result is not None
        assert "refined_sql" in result
        assert "original_sql" in result
    
    def test_update_next_step_input(self):
        """Test update next step input (covers lines 447-455)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        current_step = ChainStep(
            step_type=ChainStepType.SQL_GENERATION,
            input_data={},
            output_data={"sql_query": "SELECT * FROM users", "validation_result": {"valid": True}}
        )
        
        next_step = ChainStep(
            step_type=ChainStepType.QUERY_VALIDATION,
            input_data={}
        )
        
        chain._update_next_step_input(next_step, current_step)
        
        assert "sql_query" in next_step.input_data
        assert "validation_result" in next_step.input_data
    
    def test_update_next_step_input_no_output(self):
        """Test update next step input with no output (covers lines 447-455)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        current_step = ChainStep(
            step_type=ChainStepType.SQL_GENERATION,
            input_data={},
            output_data=None
        )
        
        next_step = ChainStep(
            step_type=ChainStepType.QUERY_VALIDATION,
            input_data={}
        )
        
        # Should not raise exception
        chain._update_next_step_input(next_step, current_step)
    
    def test_create_refinement_prompt(self):
        """Test create refinement prompt (covers lines 474-490)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        validation_result = {
            "issues": ["Missing LIMIT", "No WHERE clause"],
            "suggestions": ["Add LIMIT 100", "Consider adding WHERE"]
        }
        
        prompt = chain._create_refinement_prompt(
            "show all users",
            "SELECT * FROM users",
            validation_result
        )
        
        assert prompt is not None
        assert "show all users" in prompt
        assert "SELECT * FROM users" in prompt
        assert "Missing LIMIT" in prompt or "LIMIT" in prompt
    
    def test_get_chain_statistics(self):
        """Test get chain statistics (covers lines 502-508)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={},
                success=True,
                execution_time=0.5
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_VALIDATION,
                input_data={},
                success=False,
                execution_time=0.3
            )
        ]
        
        result = ChainResult(
            steps=steps,
            success=False,
            total_execution_time=0.8
        )
        
        stats = chain.get_chain_statistics(result)
        
        assert stats is not None
        assert "total_steps" in stats
        assert "successful_steps" in stats
        assert "failed_steps" in stats
        assert stats["total_steps"] == 2
        assert stats["successful_steps"] == 1
        assert stats["failed_steps"] == 1
    
    def test_get_chain_statistics_empty(self):
        """Test get chain statistics with empty steps (covers lines 502-508)."""
        from unittest.mock import Mock
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)
        
        result = ChainResult(steps=[], success=False)
        
        stats = chain.get_chain_statistics(result)
        
        assert stats == {}
    
    def test_execute_step_unknown_type(self):
        """Test execute step with unknown type (covers lines 251-262)."""
        from unittest.mock import Mock
        from app.core.constants import ERROR_UNKNOWN_STEP_TYPE
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)

        nlp_service = Mock()

        # Create step with invalid type (using string instead of enum)
        step = ChainStep(
            step_type="invalid_type",  # type: ignore
            input_data={}
        )

        # The error message format includes the step_type value, so we need to match the actual message
        with pytest.raises(ValueError, match=r"Unknown step type: invalid_type"):
            chain._execute_step(step, nlp_service, [])

    def test_execute_step_schema_analysis(self):
        """Test _execute_step with SCHEMA_ANALYSIS type (covers line 258)."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)

        nlp_service = Mock()
        step = ChainStep(
            step_type=ChainStepType.SCHEMA_ANALYSIS,
            input_data={"schema": {}, "database_type": "postgresql"}
        )

        with patch.object(chain, '_execute_schema_analysis_step', return_value={"result": "analysis"}) as mock_execute:
            result = chain._execute_step(step, nlp_service, [])

            mock_execute.assert_called_once_with(step, nlp_service)
            assert result == {"result": "analysis"}

    def test_execute_step_query_refinement(self):
        """Test _execute_step with QUERY_REFINEMENT type (covers line 260)."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)

        nlp_service = Mock()
        step = ChainStep(
            step_type=ChainStepType.QUERY_REFINEMENT,
            input_data={"original_question": "test", "original_sql": "SELECT *", "validation_result": {}, "schema": {}, "database_type": "postgresql"}
        )
        previous_steps = []

        with patch.object(chain, '_execute_query_refinement_step', return_value={"result": "refined"}) as mock_execute:
            result = chain._execute_step(step, nlp_service, previous_steps)

            mock_execute.assert_called_once_with(step, nlp_service, previous_steps)
            assert result == {"result": "refined"}

    def test_execute_chain_stop_on_failure(self):
        """Test execute_chain stops on step failure (covers line 198)."""
        template_manager = Mock(spec=PromptTemplateManager)
        few_shot_manager = Mock(spec=FewShotManager)
        chain = PromptChain(template_manager, few_shot_manager)

        nlp_service = Mock()

        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={"question": "show users", "schema": {}, "database_type": "postgresql"}
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_VALIDATION,
                input_data={"schema": {}, "database_type": "postgresql"}
            )
        ]

        # Mock _execute_step to raise exception for first step
        def mock_execute_step(step, nlp, prev):
            if step.step_type == ChainStepType.SQL_GENERATION:
                raise Exception("Step failed")
            return {}

        chain._execute_step = mock_execute_step

        result = chain.execute_chain(steps, nlp_service)

        assert result is not None
        assert result.success is False
        assert len(result.steps) == 1  # Only first step executed
        assert result.steps[0].success is False


