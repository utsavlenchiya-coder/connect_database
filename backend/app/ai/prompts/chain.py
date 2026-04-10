"""
Prompt Chaining Logic

This module provides functionality for chaining multiple prompts together,
including multi-step query generation and iterative refinement.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any, List, Optional, TYPE_CHECKING

from app.ai.prompts.few_shot import FewShotManager
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import (
    ERROR_NO_SQL_QUERY_FOR_VALIDATION,
    ERROR_NO_SQL_QUERY_FOR_EXPLANATION,
    ERROR_UNKNOWN_STEP_TYPE,
)

# Import BaseNLPService only for type checking to avoid circular import
if TYPE_CHECKING:
    from app.ai.llm.base import BaseNLPService


class ChainStepType(Enum):
    """Types of chain steps."""
    SQL_GENERATION = "sql_generation"
    QUERY_VALIDATION = "query_validation"
    QUERY_EXPLANATION = "query_explanation"
    SCHEMA_ANALYSIS = "schema_analysis"
    QUERY_REFINEMENT = "query_refinement"


@dataclass
class ChainStep:
    """Represents a step in a prompt chain."""

    step_type: ChainStepType
    input_data: Dict[str, Any]
    output_data: Optional[Dict[str, Any]] = None
    success: bool = False
    error_message: Optional[str] = None
    execution_time: Optional[float] = None


@dataclass
class ChainResult:
    """Result of a prompt chain execution."""

    steps: List[ChainStep]
    final_output: Optional[Dict[str, Any]] = None
    success: bool = False
    total_execution_time: Optional[float] = None
    error_message: Optional[str] = None


class PromptChain:
    """
    Manages chaining of multiple prompts for complex operations.
    
    Provides functionality for multi-step prompt execution,
    including SQL generation, validation, and refinement.
    """

    def __init__(self, template_manager: PromptTemplateManager, few_shot_manager: FewShotManager):
        """
        Initialize prompt chain.
        
        Args:
            template_manager (PromptTemplateManager): Template manager instance
            few_shot_manager (FewShotManager): Few-shot manager instance
        """
        self.template_manager = template_manager
        self.few_shot_manager = few_shot_manager
        self.steps = []

    def create_sql_generation_chain(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> List[ChainStep]:
        """
        Create a chain for SQL generation with validation and explanation.
        
        Args:
            question (str): Natural language question
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database
            
        Returns:
            List[ChainStep]: Chain steps
        """
        steps = [
            ChainStep(
                step_type=ChainStepType.SQL_GENERATION,
                input_data={
                    'question': question,
                    'schema': schema,
                    'database_type': database_type
                }
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_VALIDATION,
                input_data={
                    'schema': schema,
                    'database_type': database_type
                }
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_EXPLANATION,
                input_data={
                    'schema': schema,
                    'database_type': database_type
                }
            )
        ]

        return steps

    def create_query_refinement_chain(
            self,
            original_question: str,
            original_sql: str,
            validation_result: Dict[str, Any],
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> List[ChainStep]:
        """
        Create a chain for query refinement based on validation results.
        
        Args:
            original_question (str): Original natural language question
            original_sql (str): Original SQL query
            validation_result (Dict[str, Any]): Validation result with issues
            schema (Dict[str, Any]): Database schema information
            database_type (str): Type of database
            
        Returns:
            List[ChainStep]: Chain steps
        """
        steps = [
            ChainStep(
                step_type=ChainStepType.QUERY_REFINEMENT,
                input_data={
                    'original_question': original_question,
                    'original_sql': original_sql,
                    'validation_result': validation_result,
                    'schema': schema,
                    'database_type': database_type
                }
            ),
            ChainStep(
                step_type=ChainStepType.QUERY_VALIDATION,
                input_data={
                    'schema': schema,
                    'database_type': database_type
                }
            )
        ]

        return steps

    def execute_chain(self, steps: List[ChainStep], nlp_service: BaseNLPService) -> ChainResult:
        """
        Execute a chain of prompt steps.
        
        Args:
            steps (List[ChainStep]): List of chain steps to execute
            nlp_service (BaseNLPService): NLP service for executing prompts
            
        Returns:
            ChainResult: Result of chain execution
        """
        start_time = time.time()
        executed_steps = []

        try:
            for i, step in enumerate(steps):
                step_start_time = time.time()

                try:
                    # Execute the step
                    step_output = self._execute_step(step, nlp_service, executed_steps)

                    # Update step with results
                    step.output_data = step_output
                    step.success = True
                    step.execution_time = time.time() - step_start_time

                    executed_steps.append(step)

                    # If step failed, stop the chain
                    if not step.success:
                        break

                    # Pass output to next step if needed
                    if i < len(steps) - 1:
                        next_step = steps[i + 1]
                        self._update_next_step_input(next_step, step)

                except Exception as e:
                    step.error_message = str(e)
                    step.success = False
                    step.execution_time = time.time() - step_start_time
                    executed_steps.append(step)
                    break

            # Determine overall success
            success = all(step.success for step in executed_steps)
            final_output = executed_steps[-1].output_data if executed_steps else None

            return ChainResult(
                steps=executed_steps,
                final_output=final_output,
                success=success,
                total_execution_time=time.time() - start_time
            )

        except Exception as e:
            return ChainResult(
                steps=executed_steps,
                success=False,
                total_execution_time=time.time() - start_time,
                error_message=str(e)
            )

    def _execute_step(
            self,
            step: ChainStep,
            nlp_service: BaseNLPService,
            previous_steps: List[ChainStep]
    ) -> Dict[str, Any]:
        """
        Execute a single chain step.
        
        Args:
            step (ChainStep): Chain step to execute
            nlp_service (BaseNLPService): NLP service for executing prompts
            previous_steps (List[ChainStep]): Previously executed steps
            
        Returns:
            Dict[str, Any]: Step output data
            
        Raises:
            Exception: If step execution fails
        """
        if step.step_type == ChainStepType.SQL_GENERATION:
            return self._execute_sql_generation_step(step, nlp_service)
        elif step.step_type == ChainStepType.QUERY_VALIDATION:
            return self._execute_query_validation_step(step, nlp_service, previous_steps)
        elif step.step_type == ChainStepType.QUERY_EXPLANATION:
            return self._execute_query_explanation_step(step, nlp_service, previous_steps)
        elif step.step_type == ChainStepType.SCHEMA_ANALYSIS:
            return self._execute_schema_analysis_step(step, nlp_service)
        elif step.step_type == ChainStepType.QUERY_REFINEMENT:
            return self._execute_query_refinement_step(step, nlp_service, previous_steps)
        else:
            raise ValueError(ERROR_UNKNOWN_STEP_TYPE.format(step_type=step.step_type))

    def _execute_sql_generation_step(self, step: ChainStep, nlp_service: BaseNLPService) -> Dict[str, Any]:
        """
        Execute SQL generation step.
        
        Args:
            step (ChainStep): Chain step
            nlp_service (BaseNLPService): NLP service
            
        Returns:
            Dict[str, Any]: Step output
        """
        input_data = step.input_data
        question = input_data['question']
        schema = input_data['schema']
        database_type = input_data['database_type']

        # Generate SQL query
        sql_query = nlp_service.generate_sql(question, schema, database_type)

        return {
            'sql_query': sql_query,
            'question': question,
            'schema': schema,
            'database_type': database_type
        }

    def _execute_query_validation_step(
            self,
            step: ChainStep,
            nlp_service: BaseNLPService,
            previous_steps: List[ChainStep]
    ) -> Dict[str, Any]:
        """
        Execute query validation step.
        
        Args:
            step (ChainStep): Chain step
            nlp_service (BaseNLPService): NLP service
            previous_steps (List[ChainStep]): Previously executed steps
            
        Returns:
            Dict[str, Any]: Step output
        """
        # Get SQL query from previous step
        sql_query = None
        for prev_step in reversed(previous_steps):
            if prev_step.output_data and 'sql_query' in prev_step.output_data:
                sql_query = prev_step.output_data['sql_query']
                break

        if not sql_query:
            raise ValueError(ERROR_NO_SQL_QUERY_FOR_VALIDATION)

        input_data = step.input_data
        schema = input_data['schema']
        database_type = input_data['database_type']

        # Validate query
        validation_result = nlp_service.validate_query(sql_query, schema, database_type)

        return {
            'validation_result': validation_result,
            'sql_query': sql_query,
            'schema': schema,
            'database_type': database_type
        }

    def _execute_query_explanation_step(
            self,
            step: ChainStep,
            nlp_service: BaseNLPService,
            previous_steps: List[ChainStep]
    ) -> Dict[str, Any]:
        """
        Execute query explanation step.
        
        Args:
            step (ChainStep): Chain step
            nlp_service (BaseNLPService): NLP service
            previous_steps (List[ChainStep]): Previously executed steps
            
        Returns:
            Dict[str, Any]: Step output
        """
        # Get SQL query from previous step
        sql_query = None
        for prev_step in reversed(previous_steps):
            if prev_step.output_data and 'sql_query' in prev_step.output_data:
                sql_query = prev_step.output_data['sql_query']
                break

        if not sql_query:
            raise ValueError(ERROR_NO_SQL_QUERY_FOR_EXPLANATION)

        input_data = step.input_data
        schema = input_data['schema']
        database_type = input_data['database_type']

        # Explain query
        explanation = nlp_service.explain_query(sql_query, schema, database_type)

        return {
            'explanation': explanation,
            'sql_query': sql_query,
            'schema': schema,
            'database_type': database_type
        }

    def _execute_schema_analysis_step(self, step: ChainStep, nlp_service: BaseNLPService) -> Dict[str, Any]:
        """
        Execute schema analysis step.
        
        Args:
            step (ChainStep): Chain step
            nlp_service (BaseNLPService): NLP service
            
        Returns:
            Dict[str, Any]: Step output
        """
        input_data = step.input_data
        schema = input_data['schema']
        database_type = input_data['database_type']

        # Analyze schema
        analysis_result = nlp_service.analyze_schema(schema, database_type)

        return {
            'analysis_result': analysis_result,
            'schema': schema,
            'database_type': database_type
        }

    def _execute_query_refinement_step(
            self,
            step: ChainStep,
            _nlp_service: BaseNLPService,
            _previous_steps: List[ChainStep]
    ) -> Dict[str, Any]:
        """
        Execute query refinement step.
        
        Args:
            step (ChainStep): Chain step
            _nlp_service (BaseNLPService): NLP service (unused parameter)
            _previous_steps (List[ChainStep]): Previously executed steps (unused parameter)
            
        Returns:
            Dict[str, Any]: Step output
        """
        input_data = step.input_data
        original_question = input_data['original_question']
        original_sql = input_data['original_sql']
        validation_result = input_data['validation_result']
        schema = input_data['schema']
        database_type = input_data['database_type']

        # Create refinement prompt
        _ = self._create_refinement_prompt(
            original_question, original_sql, validation_result
        )

        # Generate refined SQL (this would need to be implemented in the NLP service)
        # For now, return the original SQL with refinement notes
        refined_sql = original_sql  # Placeholder

        return {
            'refined_sql': refined_sql,
            'original_sql': original_sql,
            'refinement_notes': validation_result.get('suggestions', []),
            'schema': schema,
            'database_type': database_type
        }

    def _update_next_step_input(self, next_step: ChainStep, current_step: ChainStep) -> None:
        """
        Update the input data for the next step based on current step output.
        
        Modifies next_step in place by copying relevant data from current_step output.
        
        Args:
            next_step (ChainStep): Next step to update
            current_step (ChainStep): Current step with output
        """
        if not current_step.output_data:
            return

        # Pass relevant data to next step
        if 'sql_query' in current_step.output_data:
            next_step.input_data['sql_query'] = current_step.output_data['sql_query']

        if 'validation_result' in current_step.output_data:
            next_step.input_data['validation_result'] = current_step.output_data['validation_result']

    def _create_refinement_prompt(
            self,
            original_question: str,
            original_sql: str,
            validation_result: Dict[str, Any]
    ) -> str:
        """
        Create a prompt for query refinement.
        
        Args:
            original_question (str): Original question
            original_sql (str): Original SQL query
            validation_result (Dict[str, Any]): Validation result with issues
            
        Returns:
            str: Refinement prompt
        """
        issues = validation_result.get('issues', [])
        suggestions = validation_result.get('suggestions', [])

        prompt = f"""The following SQL query has validation issues and needs to be refined:

Original Question: {original_question}
Original SQL: {original_sql}

Validation Issues:
{chr(10).join(f"- {issue}" for issue in issues)}

Suggestions:
{chr(10).join(f"- {suggestion}" for suggestion in suggestions)}

Please provide a refined SQL query that addresses these issues while maintaining the original intent."""

        return prompt

    def get_chain_statistics(self, result: ChainResult) -> Dict[str, Any]:
        """
        Get statistics about a chain execution.
        
        Args:
            result (ChainResult): Chain execution result
            
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        if not result.steps:
            return {}

        step_types = [step.step_type.value for step in result.steps]
        execution_times = [step.execution_time for step in result.steps if step.execution_time]

        return {
            'total_steps': len(result.steps),
            'successful_steps': sum(1 for step in result.steps if step.success),
            'failed_steps': sum(1 for step in result.steps if not step.success),
            'step_types': step_types,
            'total_execution_time': result.total_execution_time,
            'average_step_time': sum(execution_times) / len(execution_times) if execution_times else 0,
            'success_rate': sum(1 for step in result.steps if step.success) / len(result.steps)
        }

