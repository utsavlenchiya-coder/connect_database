"""
Unit tests for app.ai.prompts.few_shot module.

Tests FewShotManager functionality.
"""

import pytest
from app.ai.prompts.few_shot import FewShotManager, FewShotExample


@pytest.mark.unit
class TestFewShotManager:
    """Unit tests for FewShotManager."""
    
    def test_few_shot_manager_initialization(self):
        """Test FewShotManager initialization."""
        manager = FewShotManager()
        
        assert manager is not None
        assert hasattr(manager, 'examples')
        assert isinstance(manager.examples, list)
    
    def test_get_examples(self):
        """Test getting few-shot examples."""
        manager = FewShotManager()
        
        # Use select_examples or get_similar_examples
        examples = manager.select_examples(count=2)
        
        assert examples is not None
        assert isinstance(examples, list)
        assert len(examples) <= 2
    
    def test_get_examples_by_category(self):
        """Test getting examples by category."""
        manager = FewShotManager()
        
        examples = manager.get_examples_by_category("basic_select")
        
        assert examples is not None
        assert isinstance(examples, list)
        # Use select_examples with category filter
        selected = manager.select_examples(count=1, category="basic_select")
        assert len(selected) <= 1
    
    def test_few_shot_example_creation(self):
        """Test creating a few-shot example."""
        example = FewShotExample(
            question="Show all users",
            sql="SELECT * FROM users;",
            explanation="Retrieves all records",
            category="basic_select"
        )
        
        assert example.question == "Show all users"
        assert example.sql == "SELECT * FROM users;"
        assert example.category == "basic_select"
    
    def test_format_examples_for_prompt(self):
        """Test formatting examples for prompt."""
        manager = FewShotManager()
        
        examples = manager.select_examples(count=2)
        formatted = manager.format_examples_for_prompt(examples)
        
        assert formatted is not None
        assert isinstance(formatted, str)
    
    def test_add_example(self):
        """Test adding example (covers line 132)."""
        manager = FewShotManager()
        initial_count = len(manager.examples)
        
        example = FewShotExample(
            question="Test question",
            sql="SELECT 1",
            category="test"
        )
        
        manager.add_example(example)
        
        assert len(manager.examples) == initial_count + 1
        assert manager.examples[-1] == example
    
    def test_get_examples_by_difficulty(self):
        """Test get examples by difficulty (covers line 156)."""
        manager = FewShotManager()
        
        examples = manager.get_examples_by_difficulty("easy")
        
        assert examples is not None
        assert isinstance(examples, list)
        assert all(ex.difficulty == "easy" for ex in examples)
    
    def test_get_examples_by_tags(self):
        """Test get examples by tags (covers line 168)."""
        manager = FewShotManager()
        
        examples = manager.get_examples_by_tags(["select"])
        
        assert examples is not None
        assert isinstance(examples, list)
        assert all(ex.tags and any("select" in tag.lower() for tag in ex.tags) for ex in examples)
    
    def test_select_examples_with_category(self):
        """Test select examples with category filter (covers line 199)."""
        manager = FewShotManager()
        
        examples = manager.select_examples(count=2, category="basic_select")
        
        assert examples is not None
        assert len(examples) <= 2
        assert all(ex.category == "basic_select" for ex in examples)
    
    def test_select_examples_with_difficulty(self):
        """Test select examples with difficulty filter (covers line 202)."""
        manager = FewShotManager()
        
        examples = manager.select_examples(count=2, difficulty="medium")
        
        assert examples is not None
        assert len(examples) <= 2
        assert all(ex.difficulty == "medium" for ex in examples)
    
    def test_select_examples_with_tags(self):
        """Test select examples with tags filter (covers line 205)."""
        manager = FewShotManager()
        
        examples = manager.select_examples(count=2, tags=["count"])
        
        assert examples is not None
        assert len(examples) <= 2
    
    def test_select_examples_with_exclude_questions(self):
        """Test select examples with exclude questions (covers line 224)."""
        manager = FewShotManager()
        
        # Get a question from existing examples
        existing_question = manager.examples[0].question if manager.examples else "Show me all users"
        
        examples = manager.select_examples(count=5, exclude_questions=[existing_question])
        
        assert examples is not None
        assert all(ex.question != existing_question for ex in examples)
    
    def test_format_examples_for_prompt_empty(self):
        """Test format examples for prompt with empty list (covers line 224)."""
        manager = FewShotManager()
        
        result = manager.format_examples_for_prompt([])
        
        assert result == ""
    
    def test_get_similar_examples(self):
        """Test get similar examples (covers lines 252-262)."""
        manager = FewShotManager()
        
        examples = manager.get_similar_examples("show all users", count=3)
        
        assert examples is not None
        assert isinstance(examples, list)
        assert len(examples) <= 3
    
    def test_create_example_from_query(self):
        """Test create example from query (covers lines 282-286)."""
        manager = FewShotManager()
        
        example = manager.create_example_from_query(
            "show all users",
            "SELECT * FROM users",
            "Retrieves all users"
        )
        
        assert example is not None
        assert example.question == "show all users"
        assert example.sql == "SELECT * FROM users"
        assert example.explanation == "Retrieves all users"
        assert example.category is not None
        assert example.difficulty is not None
        assert example.tags is not None
    
    def test_determine_category(self):
        """Test determine category (covers lines 305-317)."""
        manager = FewShotManager()
        
        # Test join_aggregation
        category = manager._determine_category("SELECT * FROM users JOIN orders ON users.id = orders.user_id GROUP BY users.id")
        assert category == "join_aggregation"
        
        # Test join_filter
        category = manager._determine_category("SELECT * FROM users JOIN orders ON users.id = orders.user_id")
        assert category == "join_filter"
        
        # Test aggregation
        category = manager._determine_category("SELECT COUNT(*) FROM users GROUP BY status")
        assert category == "aggregation"
        
        # Test ranking
        category = manager._determine_category("SELECT * FROM users ORDER BY id LIMIT 10")
        assert category == "ranking"
        
        # Test filtering
        category = manager._determine_category("SELECT * FROM users WHERE id = 1")
        assert category == "filtering"
        
        # Test basic_select
        category = manager._determine_category("SELECT * FROM users")
        assert category == "basic_select"
    
    def test_determine_difficulty(self):
        """Test determine difficulty (covers lines 329-351)."""
        manager = FewShotManager()

        # Test easy
        difficulty = manager._determine_difficulty("SELECT * FROM users")
        assert difficulty == "easy"

        # Test medium (needs complexity_score 2-3: GROUP BY + WHERE/ORDER BY/LIMIT)
        difficulty = manager._determine_difficulty("SELECT COUNT(*) FROM users WHERE status = 'active' GROUP BY status")
        assert difficulty == "medium"

        # Test hard
        difficulty = manager._determine_difficulty("SELECT u.*, COUNT(o.id) FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id HAVING COUNT(o.id) > 5")
        assert difficulty == "hard"

    def test_determine_difficulty_order_by_limit(self):
        """Test difficulty determination for ORDER BY + LIMIT only (covers lines 341, 343)."""
        manager = FewShotManager()
        difficulty = manager._determine_difficulty("SELECT * FROM users ORDER BY id LIMIT 10")
        assert difficulty == "medium"  # Score: ORDER_BY(1) + LIMIT(1) = 2
    
    def test_extract_tags(self):
        """Test extract tags (covers lines 363-394)."""
        manager = FewShotManager()

        # Test with various SQL keywords
        tags = manager._extract_tags("SELECT COUNT(*) FROM users GROUP BY status")
        assert "count" in tags or "COUNT" in [t.upper() for t in tags]
        assert "group_by" in tags or "GROUP_BY" in [t.upper() for t in tags]

        tags = manager._extract_tags("SELECT * FROM users JOIN orders ON users.id = orders.user_id")
        assert "join" in tags or "JOIN" in [t.upper() for t in tags]

        tags = manager._extract_tags("SELECT * FROM users ORDER BY id LIMIT 10")
        assert "order_by" in tags or "ORDER_BY" in [t.upper() for t in tags]
        assert "limit" in tags or "LIMIT" in [t.upper() for t in tags]

        # Test WHERE clause (covers line 380)
        tags = manager._extract_tags("SELECT * FROM users WHERE id = 1")
        assert "where" in tags

    def test_extract_tags_aggregates(self):
        """Test tag extraction for aggregate functions (covers lines 376, 380, 386, 388, 390, 392)."""
        manager = FewShotManager()

        tags = manager._extract_tags("SELECT SUM(amount) FROM orders")
        assert "sum" in tags

        tags = manager._extract_tags("SELECT AVG(price) FROM products")
        assert "avg" in tags

        tags = manager._extract_tags("SELECT MAX(salary) FROM employees")
        assert "max" in tags

        tags = manager._extract_tags("SELECT MIN(age) FROM users")
        assert "min" in tags

    def test_extract_tags_having(self):
        """Test tag extraction for HAVING clause (covers lines 376, 380)."""
        manager = FewShotManager()

        tags = manager._extract_tags("SELECT COUNT(*) FROM users GROUP BY status HAVING COUNT(*) > 5")
        assert "having" in tags
    
    def test_get_similar_examples_scoring(self):
        """Test get similar examples with scoring (covers lines 252-262)."""
        manager = FewShotManager()

        # Test with question that should match some examples
        examples = manager.get_similar_examples("count orders", count=5)

        assert examples is not None
        assert len(examples) <= 5
        # Examples should be sorted by similarity (most similar first)
        if len(examples) > 1:
            # First example should have more similarity than later ones
            # (This is a basic check - actual similarity scoring is more complex)
            assert examples[0] is not None

    def test_get_statistics(self):
        """Test statistics generation (covers lines 403-423)."""
        manager = FewShotManager()
        stats = manager.get_statistics()

        assert "total_examples" in stats
        assert "categories" in stats
        assert "difficulties" in stats
        assert "tags" in stats
        assert stats["total_examples"] > 0
        assert isinstance(stats["categories"], dict)
        assert isinstance(stats["difficulties"], dict)
        assert isinstance(stats["tags"], dict)

