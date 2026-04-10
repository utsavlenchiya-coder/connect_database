"""
Question Preprocessor Service

Cleans and validates user questions BEFORE sending to LLM for SQL generation.

Part of the generation pipeline: Preprocess → Generate → Validate → Execute

Handles:
- Double negative detection and simplification
- Paradox detection (logically impossible questions)
- Ambiguity detection (too vague questions)
- Question normalization
"""

import logging
import re
from typing import Tuple, Optional, Dict, Any

logger = logging.getLogger(__name__)


class QuestionPreprocessor:
    """Preprocesses natural language questions before SQL generation.
    
    Handles preprocessing of natural language questions to improve SQL
    generation quality by detecting and fixing common issues:
    - Double negative detection and simplification
    - Paradox detection (logically impossible questions)
    - Ambiguity detection (too vague questions)
    - Question normalization
    
    Attributes:
        logger: Logger instance for this class.
        DOUBLE_NEGATIVE_PATTERNS: List of (pattern, replacement) tuples for
            double negative simplification.
        PARADOX_PATTERNS: List of regex patterns for paradox detection.
        AMBIGUITY_PATTERNS: List of regex patterns for ambiguity detection.
    """

    # Double negative patterns (pattern, replacement)
    DOUBLE_NEGATIVE_PATTERNS = [
        (r"\bdon't not\b", "do"),
        (r"\bdoesn't not\b", "does"),
        (r"\bdidn't not\b", "did"),
        (r"\bnot not\b", ""),
        (r"\bnever not\b", "always"),
        (r"\bwon't not\b", "will"),
        (r"\bcannot not\b", "must"),
        (r"\bcan't not\b", "must"),
        (r"\bwouldn't not\b", "would"),
        (r"\bshouldn't not\b", "should"),
    ]

    # Paradox patterns - questions that are logically impossible
    PARADOX_PATTERNS = [
        r"(?:show|find|list|get|display|select).*(?:do not|don't|does not|doesn't)\s+exist",
        r"(data|records|rows|customers|users|employees|products).*\band not \1",  # "customers and not customers"
        r"(?:everything|all).* and (?:nothing|none)",
        r"show.*\bbut not.*\bshow",
        r"\bdata\b.*\bbut not.*\bdata\b",
        r"(?:all|every).*that (?:do not|don't|does not|doesn't) exist",
    ]

    # Ambiguity patterns - questions that are too vague
    # Note: Patterns mentioning specific index/table names are NOT ambiguous
    # (e.g., "from test_comparison" is clear, not ambiguous)
    AMBIGUITY_PATTERNS = [
        r"^(?:get|show|find|display)\s+(?:me\s+)?(?:the\s+)?(?:thing|stuff|data|things|items)\b(?!\s+(?:from|in|index|table)\s+[a-zA-Z0-9_-]+)",
        r"\bthat table\b(?!\s+[a-zA-Z0-9_-]+)",
        r"\bthose records\b(?!\s+(?:from|in)\s+[a-zA-Z0-9_-]+)",
        r"\bthose tables\b(?!\s+[a-zA-Z0-9_-]+)",
        r"\bsome (?:data|stuff|things)\b(?!\s+(?:from|in)\s+[a-zA-Z0-9_-]+)",
        r"^(?:get|show|find)\s+(?:me\s+)?(?:it|them)\b(?!\s+(?:from|in)\s+[a-zA-Z0-9_-]+)",
    ]

    def __init__(self):
        """Initialize the preprocessor.
        
        Sets up the logger instance for the preprocessor.
        """
        self.logger = logger

    def preprocess(self, question: str, database_type: Optional[str] = None) -> Dict[str, Any]:
        """Preprocess a question and return analysis.
        
        Performs comprehensive preprocessing including double negative
        simplification, paradox detection, and ambiguity checking.
        
        Args:
            question (str): Natural language question string to preprocess.
            database_type (Optional[str]): Type of database (e.g., 'elasticsearch', 'postgresql').
                For Elasticsearch, ambiguity checks are relaxed since index is already selected.
            
        Returns:
            Dictionary containing:
                - processed_question: Preprocessed question string (simplified)
                - original_question: Original question string
                - has_double_negative: Boolean indicating if double negative
                    was detected and simplified
                - is_paradox: Boolean indicating if paradox was detected
                - is_ambiguous: Boolean indicating if question is too ambiguous
                - warnings: List of warning message strings
                - should_reject: Boolean indicating if question should be rejected
                - rejection_reason: Optional rejection message string if
                    should_reject is True
        """
        result = {
            "processed_question": question,
            "original_question": question,
            "has_double_negative": False,
            "is_paradox": False,
            "is_ambiguous": False,
            "warnings": [],
            "should_reject": False,
            "rejection_reason": None
        }

        normalized_question = self._normalize_schema_management_request(question)
        if normalized_question != question:
            result["processed_question"] = normalized_question
            result["warnings"].append(
                f"Interpreted schema-management request as: '{normalized_question}'"
            )
            self.logger.info(
                f"Normalized schema-management request: '{question}' -> '{normalized_question}'"
            )

        # Check for double negatives first (simplify before other checks)
        has_double_neg, simplified = self.detect_double_negative(result["processed_question"])
        if has_double_neg:
            result["has_double_negative"] = True
            result["processed_question"] = simplified
            result["warnings"].append(
                f"Double negative detected. Interpreted as: '{simplified}'"
            )
            self.logger.info(f"Simplified double negative: '{question}' -> '{simplified}'")

        # Check for paradoxes
        if self.detect_paradox(result["processed_question"]):
            result["is_paradox"] = True
            result["should_reject"] = True
            result["rejection_reason"] = (
                "Your question contains a logical paradox (e.g., 'show data that doesn't exist'). "
                "Please rephrase your question to ask about existing data with specific conditions."
            )
            self.logger.warning(f"Paradox detected in question: {question}")

        # Check for ambiguity (only if not already rejected)
        # Skip ambiguity check for Elasticsearch since index is already selected from dropdown
        if not result["should_reject"] and database_type and database_type.lower() != "elasticsearch":
            if self.detect_ambiguity(result["processed_question"]):
                result["is_ambiguous"] = True
                result["should_reject"] = True
                result["rejection_reason"] = (
                    "Your question is too vague to generate an accurate query. "
                    "Please specify: 1) Which table? 2) Which columns? 3) What conditions? "
                    "Example: 'Show all customers from the customers table' or "
                    "'Get customer names and emails where city is Boston'"
                )
                self.logger.warning(f"Ambiguous question detected: {question}")
        elif not result["should_reject"] and (not database_type or database_type.lower() == "elasticsearch"):
            # For Elasticsearch, only check for truly vague questions (no field/condition mentioned)
            # Questions like "show me the data where price is 10 to 100" are valid for Elasticsearch
            # since index is already known from context
            if self.detect_ambiguity(result["processed_question"]):
                # Additional check: if question has field names or conditions, it's not ambiguous for Elasticsearch
                has_field_or_condition = bool(
                    re.search(r'\b(where|with|having|and|or|price|id|name|category|field|column)\b', 
                             result["processed_question"], re.IGNORECASE) or
                    re.search(r'\b(is|are|between|greater|less|equal|contains|matches)\b', 
                             result["processed_question"], re.IGNORECASE) or
                    re.search(r'\d+', result["processed_question"])  # Has numbers (like "10 to 100")
                )
                if not has_field_or_condition:
                    result["is_ambiguous"] = True
                    result["should_reject"] = True
                    result["rejection_reason"] = (
                        "Your question is too vague to generate an accurate query. "
                        "Please specify: 1) Which columns? 2) What conditions? "
                        "Example: 'Show products where price is between 10 and 100'"
                    )
                    self.logger.warning(f"Ambiguous question detected (Elasticsearch): {question}")

        return result

    def _normalize_schema_management_request(self, question: str) -> str:
        """Normalize rough CREATE/INSERT prompts into clearer instructions."""
        lowered = question.lower()

        if "create" not in lowered:
            return question

        if "table" not in lowered:
            return question

        if not any(keyword in lowered for keyword in ["insert", "fake data", "sample data", "dummy data"]):
            return question

        table_match = re.search(r'(?:into|in|for)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+table', question, re.IGNORECASE)
        if not table_match:
            table_match = re.search(r'(?:table\s+)([a-zA-Z_][a-zA-Z0-9_]*)', question, re.IGNORECASE)
        if not table_match:
            return question

        table_name = table_match.group(1)
        min_records_match = re.search(
            r'(?:more than|at least|minimum of|minimum)\s+(\d+)',
            question,
            re.IGNORECASE
        )

        if min_records_match:
            min_records = int(min_records_match.group(1)) + (
                1 if "more than" in question.lower() else 0
            )
            return (
                f"Create table {table_name} using sensible columns inferred from the existing schema "
                f"and populate it with at least {min_records} fake records."
            )

        return (
            f"Create table {table_name} using sensible columns inferred from the existing schema "
            f"and populate it with fake records."
        )

    def detect_double_negative(self, question: str) -> Tuple[bool, str]:
        """Detect and simplify double negatives.
        
        Detects common double negative patterns in questions and simplifies
        them to their positive equivalents for better SQL generation.
        
        Args:
            question (str): Natural language question string to check.
            
        Returns:
            Tuple containing:
                - has_double_negative: Boolean indicating if double negative
                    was found and simplified
                - simplified_question: Simplified question string with double
                    negatives removed, or original question if none found
            
        Examples:
            >>> preprocessor = QuestionPreprocessor()
            >>> preprocessor.detect_double_negative("Show users who don't not exist")
            (True, "Show users who do exist")
        """
        simplified = question
        found_double_negative = False

        for pattern, replacement in self.DOUBLE_NEGATIVE_PATTERNS:
            if re.search(pattern, simplified, re.IGNORECASE):
                simplified = re.sub(pattern, replacement, simplified, flags=re.IGNORECASE)
                found_double_negative = True
                self.logger.debug(f"Replaced '{pattern}' with '{replacement}' in question")

        # Clean up extra spaces
        simplified = re.sub(r'\s+', ' ', simplified).strip()

        return found_double_negative, simplified

    def detect_paradox(self, question: str) -> bool:
        """Detect logically impossible or paradoxical questions.
        
        Detects questions that are logically impossible to answer, such as
        asking to show data that doesn't exist.
        
        Args:
            question (str): Natural language question string to check.
            
        Returns:
            bool: True if a paradox pattern is detected, False otherwise.
            
        Examples:
            >>> preprocessor = QuestionPreprocessor()
            >>> preprocessor.detect_paradox("Show me users who do not exist")
            True
            >>> preprocessor.detect_paradox("Show me active users")
            False
        """
        for pattern in self.PARADOX_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                self.logger.debug(f"Paradox pattern matched: {pattern}")
                return True
        return False

    def detect_ambiguity(self, question: str) -> bool:
        """Detect highly ambiguous questions.
        
        Detects questions that are too vague to generate accurate SQL queries,
        such as using generic terms like "thing" or "stuff".
        
        Args:
            question (str): Natural language question string to check.
            
        Returns:
            bool: True if question matches ambiguity patterns, False otherwise.
            
        Examples:
            >>> preprocessor = QuestionPreprocessor()
            >>> preprocessor.detect_ambiguity("Get me the thing")
            True
            >>> preprocessor.detect_ambiguity("Get me all customers")
            False
        """
        for pattern in self.AMBIGUITY_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                self.logger.debug(f"Ambiguity pattern matched: {pattern}")
                return True
        return False

    def validate_question_length(
            self,
            question: str,
            min_length: int = 3,
            max_length: int = 500
    ) -> Tuple[bool, Optional[str]]:
        """Validate question length.
        
        Validates that the question length is within acceptable bounds.
        
        Args:
            question (str): Natural language question string to validate.
            min_length (int): Minimum allowed length in characters (default: 3).
            max_length (int): Maximum allowed length in characters (default: 500).
    
        Returns:
            Tuple containing:
                - is_valid: Boolean indicating if length is valid
                - error_message: Optional error message string if invalid,
                    None if valid
        """
        if len(question) < min_length:
            return False, f"Question is too short (minimum {min_length} characters)"

        if len(question) > max_length:
            return False, f"Question is too long (maximum {max_length} characters)"

        return True, None

    def normalize_question(self, question: str) -> str:
        """Normalize question text (trim whitespace, fix spacing, etc.).
        
        Normalizes question text by trimming whitespace, fixing multiple
        spaces, and ensuring proper punctuation.
        
        Args:
            question (str): Natural language question string to normalize.
    
        Returns:
            str: Normalized question string with whitespace cleaned and proper
        punctuation (adds '?' if missing).
        """
        # Trim whitespace
        normalized = question.strip()

        # Fix multiple spaces
        normalized = re.sub(r'\s+', ' ', normalized)

        # Ensure question ends with proper punctuation
        if normalized and normalized[-1] not in '.?!':
            normalized += '?'

        return normalized


# Singleton instance for easy import
question_preprocessor = QuestionPreprocessor()
