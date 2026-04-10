"""
Intent Detector Service

This module provides intent detection functionality to determine
user's goal: query execution, relationship explanation, or schema info.

Supported for: PostgreSQL, MySQL, SQLite only
"""

import logging
from typing import Optional

from app.ai.llm.base import BaseNLPService
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import (
    WARNING_UNSUPPORTED_DATABASE_TYPE_RELATIONSHIP,
    ERROR_INTENT_DETECTION_FAILED,
    ERROR_INTENT_DETECTION_PROMPTS_NOT_FOUND,
    ERROR_LLM_INTENT_DETECTION_FAILED
)


class IntentType:
    """Intent type constants."""
    QUERY_EXECUTION = "QUERY_EXECUTION"
    RELATIONSHIP_EXPLANATION = "RELATIONSHIP_EXPLANATION"
    SCHEMA_INFO = "SCHEMA_INFO"
    ASK_USER = "ASK_USER"  # When intent is unclear, ask user to clarify


class IntentDetector:
    """Detects user intent from natural language questions using LLM only.
    
    Uses LLM-based classification (no manual keyword matching) to determine
    if user wants query execution, relationship explanation, or schema
    information. Only supports PostgreSQL, MySQL, and SQLite databases.
    
    Attributes:
        nlp_service: NLP service instance for intent classification.
        template_manager: Template manager for prompt templates.
        logger: Logger instance for this class.
    """

    def __init__(
            self,
            nlp_service: BaseNLPService,
            template_manager: Optional[PromptTemplateManager] = None
    ):
        """Initialize intent detector.
        
        Sets up the intent detector with NLP service and template manager.
        Creates a template manager if none is provided.
        
        Args:
            nlp_service (BaseNLPService): NLP service instance for intent classification.
            template_manager (Optional[PromptTemplateManager]): Optional template manager instance. If None,
                creates a new PromptTemplateManager.
        """
        self.nlp_service = nlp_service
        self.template_manager = (
                template_manager or PromptTemplateManager()
        )
        self.logger = logging.getLogger(self.__class__.__name__)

    async def detect_intent(
            self,
            question: str,
            database_type: str = "postgresql"
    ) -> str:
        """Detect user intent from question.
        
        Detects user intent using LLM-based classification with no pre-checks.
        The LLM decides if the question is about query execution, relationship
        explanation, schema information, or if clarification is needed.
        
        Args:
            question (str): Natural language question from user.
            database_type (str): Type of database (postgresql, mysql, sqlite).
                Defaults to "postgresql".
            
        Returns:
            Intent type string:
                - "QUERY_EXECUTION": User wants to execute a query
                - "RELATIONSHIP_EXPLANATION": User wants relationship info
                - "SCHEMA_INFO": User wants schema information
                - "ASK_USER": Intent is unclear, need user clarification
            
        Raises:
            ValueError: If database_type is not supported (only PostgreSQL,
                MySQL, and SQLite are supported).
        """
        # Only support SQL databases
        if database_type.lower() not in [
            "postgresql", "mysql", "sqlite"
        ]:
            self.logger.warning(
                WARNING_UNSUPPORTED_DATABASE_TYPE_RELATIONSHIP.format(database_type=database_type)
            )
            return IntentType.QUERY_EXECUTION

        # Always use LLM-based detection (NO PRE-CHECK)
        # LLM will decide between QUERY_EXECUTION, RELATIONSHIP_EXPLANATION, or ASK_USER
        self.logger.info(f"🔍 Detecting intent using LLM (no pre-check) for question: {question[:100]}...")

        try:
            llm_intent = await self._llm_intent_detection(question)
            self.logger.info(
                f"✅ LLM detection result: {llm_intent} (question: {question[:80]})"
            )
            return llm_intent

        except Exception as e:
            self.logger.error(ERROR_INTENT_DETECTION_FAILED.format(error=e), exc_info=True)
            # Default to query execution on error
            return IntentType.QUERY_EXECUTION

    # NOTE: _pre_check_intent method removed - we go directly to LLM with no pre-checks
    # This ensures the LLM always makes the decision and can ask the user when unclear

    async def _llm_intent_detection(self, question: str) -> str:
        """LLM-based intent detection using prompt templates.
        
        Uses prompt templates to query the LLM for intent classification.
        Formats the question with system and user prompts, then parses the
        LLM response to extract the intent type.
        
        Args:
            question: User's natural language question.
            
        Returns:
            Detected intent type string (QUERY_EXECUTION, RELATIONSHIP_EXPLANATION,
            SCHEMA_INFO, or ASK_USER). Defaults to QUERY_EXECUTION on error.
        """
        try:
            # Get prompts from template
            system_prompt = self.template_manager.get_template(
                "intent_detection", "system_prompt"
            )
            user_prompt_template = self.template_manager.get_template(
                "intent_detection", "user_prompt"
            )

            if not system_prompt or not user_prompt_template:
                self.logger.error(ERROR_INTENT_DETECTION_PROMPTS_NOT_FOUND)
                return IntentType.QUERY_EXECUTION

            # Format user prompt
            user_prompt = user_prompt_template.format(question=question)

            # Call LLM using explain_query as a workaround
            # Create a simple prompt that forces one-word response
            combined_prompt = f"{system_prompt}\n\n{user_prompt}"

            self.logger.debug(f"LLM prompt (first 200 chars): {combined_prompt[:200]}...")
            response = await self.nlp_service.explain_query(
                sql_query=combined_prompt,
                schema={"tables": {}},
                database_type="postgresql"
            )

            self.logger.debug(f"LLM raw response: {response[:100] if response else 'None'}")

            # Parse response
            intent = self._parse_intent_response(response)
            self.logger.info(f"Parsed intent from LLM: {intent}")
            return intent

        except Exception as e:
            self.logger.error(
                ERROR_LLM_INTENT_DETECTION_FAILED.format(error=e), exc_info=True
            )
            return IntentType.QUERY_EXECUTION

    def _parse_intent_response(self, response: str) -> str:
        """Parse LLM response to extract intent.
        
        Parses the LLM response text to extract the intent type. Uses enhanced
        pattern matching with conservative fallback logic that defaults to
        QUERY_EXECUTION unless the response clearly indicates relationship
        explanation or schema information.
        
        Args:
            response (str): LLM response text to parse.
    
        Returns:
            str: Parsed intent type string. Defaults to QUERY_EXECUTION if response
            is empty or unclear.
        """
        if not response:
            self.logger.warning("Empty LLM response, defaulting to QUERY_EXECUTION")
            return IntentType.QUERY_EXECUTION

        response_upper = response.strip().upper()

        # Remove common prefixes/suffixes that LLMs might add
        # Extract first line or first word for more reliable parsing
        first_line = response_upper.split('\n')[0].strip()
        first_word = first_line.split()[0] if first_line.split() else ""

        # Check for exact matches first (most reliable)
        if first_word in ["QUERY_EXECUTION", "RELATIONSHIP_EXPLANATION", "SCHEMA_INFO", "ASK_USER"]:
            self.logger.info(f"LLM returned exact intent: {first_word}")
            return first_word

        # Check for SCHEMA_INFO first (most specific)
        if "SCHEMA_INFO" in response_upper or ("SCHEMA" in response_upper and "INFO" in response_upper):
            self.logger.info("LLM response indicates SCHEMA_INFO")
            return IntentType.SCHEMA_INFO

        # Check for QUERY_EXECUTION (prioritize this over relationship)
        if "QUERY_EXECUTION" in response_upper:
            self.logger.info("LLM response indicates QUERY_EXECUTION")
            return IntentType.QUERY_EXECUTION

        # Check for RELATIONSHIP_EXPLANATION - but be very conservative
        # Only return this if it's explicitly stated AND not mixed with QUERY_EXECUTION
        if "RELATIONSHIP_EXPLANATION" in response_upper:
            # If QUERY_EXECUTION is also mentioned, prefer QUERY_EXECUTION
            if "QUERY_EXECUTION" not in response_upper:
                self.logger.info("LLM response indicates RELATIONSHIP_EXPLANATION")
                return IntentType.RELATIONSHIP_EXPLANATION
            else:
                # Both mentioned - prefer QUERY_EXECUTION (more common)
                self.logger.info("Both intents mentioned, defaulting to QUERY_EXECUTION")
                return IntentType.QUERY_EXECUTION

        # Fallback: check for relationship-related words (very conservative)
        # Only if it's clearly about EXPLAINING relationships, not querying them
        relationship_keywords = ["RELATIONSHIP", "RELATION", "CONNECTION", "LINK"]
        explanation_keywords = ["EXPLAIN", "DESCRIBE", "TELL ABOUT", "HOW ARE", "WHAT IS THE"]

        has_relationship_word = any(word in response_upper for word in relationship_keywords)
        has_explanation_word = any(word in response_upper for word in explanation_keywords)

        # Only return RELATIONSHIP_EXPLANATION if BOTH relationship AND explanation keywords are present
        # AND no query action words are present
        query_action_words = ["QUERY", "SHOW", "GET", "FIND", "WRITE", "CREATE", "GENERATE", "JOIN", "SELECT"]
        has_query_action = any(word in response_upper for word in query_action_words)

        if has_relationship_word and has_explanation_word and not has_query_action:
            self.logger.info("LLM response suggests RELATIONSHIP_EXPLANATION (conservative fallback)")
            return IntentType.RELATIONSHIP_EXPLANATION

        # Check for ASK_USER (when LLM is unclear)
        if "ASK_USER" in response_upper or "ASK" in response_upper and "USER" in response_upper:
            self.logger.info("LLM response indicates ASK_USER - intent is unclear")
            return IntentType.ASK_USER

        # Default to query execution if unclear (most questions are queries)
        # But prefer ASK_USER if response suggests uncertainty
        uncertainty_keywords = ["UNCLEAR", "UNCERTAIN", "AMBIGUOUS", "NOT SURE", "CANNOT DETERMINE"]
        if any(keyword in response_upper for keyword in uncertainty_keywords):
            self.logger.info("LLM response suggests uncertainty - returning ASK_USER")
            return IntentType.ASK_USER

        self.logger.info(
            f"Unclear intent response: {response[:100]}, "
            f"defaulting to QUERY_EXECUTION (conservative default)"
        )
        return IntentType.QUERY_EXECUTION

    async def is_relationship_query(self, question: str) -> bool:
        """Check if question is about relationships using LLM.
        
        Convenience method to check if a question is specifically about
        relationships by detecting intent and checking if it's
        RELATIONSHIP_EXPLANATION.
        
        Args:
            question: User's natural language question.
            
        Returns:
            True if the detected intent is RELATIONSHIP_EXPLANATION,
            False otherwise.
        """
        intent = await self.detect_intent(question)
        return intent == IntentType.RELATIONSHIP_EXPLANATION
