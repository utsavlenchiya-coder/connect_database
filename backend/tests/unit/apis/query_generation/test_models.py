"""
Unit tests for app.apis.query_generation.models module.

Tests database models for NLP operations.
"""

import pytest
from datetime import datetime, timezone
from app.apis.query_generation.models import NLPQueryHistory, NLPUsageStats, PromptTemplate
from app.apis.query_generation.schemas import NLPProvider, QueryType


@pytest.mark.unit
class TestNLPQueryHistory:
    """Unit tests for NLPQueryHistory model."""

    def test_nlp_query_history_creation(self):
        """Test creating NLPQueryHistory instance."""
        history = NLPQueryHistory(
            query_type=QueryType.SQL_GENERATION,
            provider=NLPProvider.GROQ,
            input_text="Show all users",
            database_type="sqlite",
            output_text="SELECT * FROM users",
            success=True,
            confidence_score=0.95,
            processing_time_ms=150,
            tokens_used=50
        )

        assert history.query_type == QueryType.SQL_GENERATION
        assert history.provider == NLPProvider.GROQ
        assert history.input_text == "Show all users"
        assert history.success is True

    def test_nlp_query_history_repr(self):
        """Test __repr__ method of NLPQueryHistory."""
        history = NLPQueryHistory(
            query_type=QueryType.SQL_GENERATION,
            provider=NLPProvider.GROQ,
            input_text="Test",
            success=True
        )

        repr_str = repr(history)
        assert "NLPQueryHistory" in repr_str
        assert "sql_generation" in repr_str
        assert "groq" in repr_str

    def test_nlp_query_history_to_dict(self):
        """Test to_dict method of NLPQueryHistory."""
        created_at = datetime.now(timezone.utc)
        history = NLPQueryHistory(
            query_type=QueryType.SQL_GENERATION,
            provider=NLPProvider.GROQ,
            input_text="Show all users from database",
            database_type="sqlite",
            output_text="SELECT * FROM users",
            success=True,
            confidence_score=0.95,
            processing_time_ms=150,
            tokens_used=50,
            created_at=created_at
        )

        result = history.to_dict()

        assert result["query_type"] == "sql_generation"
        assert result["provider"] == "groq"
        assert result["input_text"] == "Show all users from database"
        assert result["success"] is True
        assert result["confidence_score"] == 0.95
        assert result["processing_time_ms"] == 150
        assert result["tokens_used"] == 50


@pytest.mark.unit
class TestNLPUsageStats:
    """Unit tests for NLPUsageStats model."""

    def test_nlp_usage_stats_creation(self):
        """Test creating NLPUsageStats instance."""
        start_time = datetime.now(timezone.utc)
        stats = NLPUsageStats(
            provider=NLPProvider.GROQ,
            period_start=start_time,
            total_queries=0,
            total_cost=0.0
        )

        assert stats.provider == NLPProvider.GROQ
        assert stats.total_queries == 0
        assert stats.total_cost == 0.0

    def test_nlp_usage_stats_repr(self):
        """Test __repr__ method of NLPUsageStats."""
        stats = NLPUsageStats(
            session_id="test_session",
            provider=NLPProvider.GROQ,
            period_start=datetime.now(timezone.utc),
            total_queries=0
        )

        repr_str = repr(stats)
        assert "NLPUsageStats" in repr_str
        assert "test_session" in repr_str
        assert "groq" in repr_str

    def test_nlp_usage_stats_update_stats(self):
        """Test update_stats method of NLPUsageStats."""
        stats = NLPUsageStats(
            provider=NLPProvider.GROQ,
            period_start=datetime.now(timezone.utc),
            total_queries=0,
            successful_queries=0,
            failed_queries=0,
            total_tokens=0,
            total_prompt_tokens=0,
            total_completion_tokens=0,
            total_cost=0.0,
            average_cost_per_query=0.0,
            average_processing_time_ms=0.0
        )

        # Update with successful query
        stats.update_stats(
            success=True,
            tokens=100,
            prompt_tokens=50,
            completion_tokens=50,
            cost=0.002,
            processing_time_ms=200
        )

        assert stats.total_queries == 1
        assert stats.successful_queries == 1
        assert stats.failed_queries == 0
        assert stats.total_tokens == 100
        assert stats.total_prompt_tokens == 50
        assert stats.total_completion_tokens == 50
        assert stats.total_cost == 0.002
        assert stats.average_cost_per_query == 0.002
        assert stats.average_processing_time_ms == 200

        # Update with failed query
        stats.update_stats(
            success=False,
            tokens=50,
            cost=0.001,
            processing_time_ms=100
        )

        assert stats.total_queries == 2
        assert stats.successful_queries == 1
        assert stats.failed_queries == 1
        assert stats.total_tokens == 150
        assert stats.total_cost == 0.003
        assert stats.average_cost_per_query == 0.0015
        assert stats.average_processing_time_ms == 150  # (200 + 100) / 2

    def test_nlp_usage_stats_to_dict(self):
        """Test to_dict method of NLPUsageStats."""
        start_time = datetime.now(timezone.utc)
        stats = NLPUsageStats(
            provider=NLPProvider.GROQ,
            period_start=start_time,
            total_queries=10,
            successful_queries=8,
            failed_queries=2,
            total_cost=0.05,
            average_processing_time_ms=150.5,
            average_cost_per_query=0.005
        )

        result = stats.to_dict()

        assert result["provider"] == "groq"
        assert result["total_queries"] == 10
        assert result["successful_queries"] == 8
        assert result["failed_queries"] == 2
        assert result["success_rate"] == 80.0
        assert result["total_cost"] == 0.05
        assert result["average_processing_time_ms"] == 150.5


@pytest.mark.unit
class TestPromptTemplate:
    """Unit tests for PromptTemplate model."""

    def test_prompt_template_creation(self):
        """Test creating PromptTemplate instance."""
        template = PromptTemplate(
            name="SQL Generation Template",
            template_type=QueryType.SQL_GENERATION,
            template_text="Generate SQL for: {question}",
            variables=["question"],
            is_active=True,
            is_system=False
        )

        assert template.name == "SQL Generation Template"
        assert template.template_type == QueryType.SQL_GENERATION
        assert template.template_text == "Generate SQL for: {question}"
        assert template.variables == ["question"]
        assert template.is_active is True
        assert template.is_system is False

    def test_prompt_template_repr(self):
        """Test __repr__ method of PromptTemplate."""
        template = PromptTemplate(
            name="Test Template",
            template_type=QueryType.SQL_GENERATION,
            template_text="Test"
        )

        repr_str = repr(template)
        assert "PromptTemplate" in repr_str
        assert "Test Template" in repr_str
        assert "sql_generation" in repr_str

    def test_prompt_template_to_dict(self):
        """Test to_dict method of PromptTemplate."""
        created_at = datetime.now(timezone.utc)
        updated_at = datetime.now(timezone.utc)
        template = PromptTemplate(
            name="SQL Generation Template",
            description="Template for generating SQL",
            template_type=QueryType.SQL_GENERATION,
            template_text="Generate SQL for: {question}",
            variables=["question"],
            is_active=True,
            is_system=False,
            usage_count=100,
            success_rate=0.85,
            created_at=created_at,
            updated_at=updated_at
        )

        result = template.to_dict()

        assert result["name"] == "SQL Generation Template"
        assert result["description"] == "Template for generating SQL"
        assert result["template_type"] == "sql_generation"
        assert result["template_text"] == "Generate SQL for: {question}"
        assert result["variables"] == ["question"]
        assert result["is_active"] is True
        assert result["is_system"] is False
        assert result["usage_count"] == 100
        assert result["success_rate"] == 0.85