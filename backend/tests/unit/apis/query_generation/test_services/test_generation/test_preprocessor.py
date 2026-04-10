"""
Unit tests for app.apis.query_generation.services.generation.preprocessor module.

Tests QuestionPreprocessor functionality.
"""

import pytest
from app.apis.query_generation.services.generation.preprocessor import (
    QuestionPreprocessor,
    question_preprocessor
)


@pytest.mark.unit
class TestQuestionPreprocessor:
    """Unit tests for QuestionPreprocessor."""
    
    def test_question_preprocessor_initialization(self):
        """Test QuestionPreprocessor initialization."""
        preprocessor = QuestionPreprocessor()
        
        assert preprocessor is not None
        assert hasattr(preprocessor, 'logger')
        assert hasattr(preprocessor, 'DOUBLE_NEGATIVE_PATTERNS')
    
    def test_preprocess_double_negative(self):
        """Test preprocessing double negative questions."""
        preprocessor = QuestionPreprocessor()
        
        question = "Show me users that don't not exist"
        result = preprocessor.preprocess(question)
        
        assert result is not None
        assert isinstance(result, dict)
        assert "processed_question" in result
        assert "has_double_negative" in result
        assert result["has_double_negative"] is True
    
    def test_preprocess_paradox_detection(self):
        """Test detecting paradox questions."""
        preprocessor = QuestionPreprocessor()
        
        question = "Show me data that does not exist"
        result = preprocessor.preprocess(question)
        
        assert result is not None
        assert isinstance(result, dict)
        assert "is_paradox" in result
        assert "should_reject" in result
    
    def test_preprocess_ambiguity_detection(self):
        """Test detecting ambiguous questions."""
        preprocessor = QuestionPreprocessor()
        
        question = "Show me the thing"
        result = preprocessor.preprocess(question)
        
        assert result is not None
        assert isinstance(result, dict)
        assert "is_ambiguous" in result
        assert "should_reject" in result
    
    def test_preprocess_normal_question(self):
        """Test preprocessing normal question."""
        preprocessor = QuestionPreprocessor()
        
        question = "Show me all users"
        result = preprocessor.preprocess(question)
        
        assert result is not None
        assert isinstance(result, dict)
        assert "processed_question" in result
        assert "original_question" in result
        assert result["processed_question"] == question
    
    def test_question_preprocessor_singleton(self):
        """Test question_preprocessor singleton."""
        assert question_preprocessor is not None
        assert isinstance(question_preprocessor, QuestionPreprocessor)
    
    def test_preprocess_elasticsearch_with_field_condition_not_rejected(self):
        """Test that Elasticsearch questions with fields/conditions are not rejected."""
        preprocessor = QuestionPreprocessor()
        
        # This question would be rejected for SQL databases but should pass for Elasticsearch
        question = "show me the data where price is the 10 to 100"
        result = preprocessor.preprocess(question, database_type="elasticsearch")
        
        assert result is not None
        assert result["should_reject"] is False
        assert result["is_ambiguous"] is False
    
    def test_preprocess_elasticsearch_vague_question_rejected(self):
        """Test that truly vague Elasticsearch questions are still rejected."""
        preprocessor = QuestionPreprocessor()
        
        # This question has no fields or conditions, so should be rejected even for Elasticsearch
        question = "show me the data"
        result = preprocessor.preprocess(question, database_type="elasticsearch")
        
        assert result is not None
        assert result["should_reject"] is True
        assert result["is_ambiguous"] is True
    
    def test_preprocess_postgresql_ambiguous_question_rejected(self):
        """Test that ambiguous questions are still rejected for SQL databases."""
        preprocessor = QuestionPreprocessor()

        # This question should be rejected for SQL databases (needs table name)
        question = "show me the data where price is the 10 to 100"
        result = preprocessor.preprocess(question, database_type="postgresql")

        assert result is not None
        assert result["should_reject"] is True
        assert result["is_ambiguous"] is True

    def test_validate_question_length_too_short(self):
        """Test validate_question_length with too short question."""
        preprocessor = QuestionPreprocessor()

        is_valid, error = preprocessor.validate_question_length("Hi")

        assert is_valid is False
        assert error == "Question is too short (minimum 3 characters)"

    def test_validate_question_length_too_long(self):
        """Test validate_question_length with too long question."""
        preprocessor = QuestionPreprocessor()

        long_question = "A" * 501
        is_valid, error = preprocessor.validate_question_length(long_question)

        assert is_valid is False
        assert error == "Question is too long (maximum 500 characters)"

    def test_validate_question_length_valid(self):
        """Test validate_question_length with valid length question."""
        preprocessor = QuestionPreprocessor()

        is_valid, error = preprocessor.validate_question_length("Show me users")

        assert is_valid is True
        assert error is None

    def test_normalize_question_trim_whitespace(self):
        """Test normalize_question trims whitespace."""
        preprocessor = QuestionPreprocessor()

        normalized = preprocessor.normalize_question("  Show me users  ")

        assert normalized == "Show me users?"

    def test_normalize_question_fix_multiple_spaces(self):
        """Test normalize_question fixes multiple spaces."""
        preprocessor = QuestionPreprocessor()

        normalized = preprocessor.normalize_question("Show  me    users")

        assert normalized == "Show me users?"

    def test_normalize_question_add_question_mark(self):
        """Test normalize_question adds question mark if missing."""
        preprocessor = QuestionPreprocessor()

        normalized = preprocessor.normalize_question("Show me users")

        assert normalized == "Show me users?"

    def test_normalize_question_already_has_punctuation(self):
        """Test normalize_question does not add punctuation if already present."""
        preprocessor = QuestionPreprocessor()

        normalized = preprocessor.normalize_question("Show me users?")

        assert normalized == "Show me users?"

