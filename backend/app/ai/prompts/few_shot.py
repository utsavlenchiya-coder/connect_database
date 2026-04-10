"""
Few-Shot Prompt Utilities

This module provides utilities for creating and managing few-shot examples
for prompt engineering, including example selection and formatting.
"""

import random
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

from app.core.constants import (
    SQL_GROUP_BY,
    SQL_ORDER_BY,
    SQL_HAVING,
    SQL_LIMIT,
    SQL_WHERE,
    SQL_JOIN,
    SQL_SELECT,
    SQL_COUNT,
    SQL_SUM,
    SQL_AVG,
    SQL_MAX,
    SQL_MIN,
)


@dataclass
class FewShotExample:
    """Represents a few-shot example for prompt engineering."""

    question: str
    sql: str
    explanation: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = None
    tags: Optional[List[str]] = None


class FewShotManager:
    """
    Manager for few-shot examples.
    
    Handles selection, formatting, and management of few-shot examples
    for prompt engineering.
    """

    def __init__(self):
        """Initialize few-shot manager."""
        self.examples = []
        self._load_default_examples()

    def _load_default_examples(self) -> None:
        """Load default few-shot examples.
        
        Loads predefined examples into self.examples list.
        """
        self.examples = [
            FewShotExample(
                question="Show me all users",
                sql="SELECT * FROM users;",
                explanation="Retrieves all records from the users table",
                category="basic_select",
                difficulty="easy",
                tags=["users", "select", "basic"]
            ),
            FewShotExample(
                question="Count the number of orders by status",
                sql="SELECT status, COUNT(*) as order_count FROM orders GROUP BY status;",
                explanation="Groups orders by status and counts them",
                category="aggregation",
                difficulty="medium",
                tags=["orders", "count", "group_by", "aggregation"]
            ),
            FewShotExample(
                question="Find users who have placed more than 5 orders",
                sql="SELECT u.*, COUNT(o.id) as order_count FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id HAVING COUNT(o.id) > 5;",
                explanation="Joins users and orders, groups by user, and filters for users with more than 5 orders",
                category="join_filter",
                difficulty="hard",
                tags=["users", "orders", "join", "having", "count"]
            ),
            FewShotExample(
                question="What is the average order value?",
                sql="SELECT AVG(total_amount) as average_order_value FROM orders WHERE total_amount IS NOT NULL;",
                explanation="Calculates the average of non-null order values",
                category="aggregation",
                difficulty="medium",
                tags=["orders", "avg", "aggregation", "null_check"]
            ),
            FewShotExample(
                question="Show me the top 10 customers by total spending",
                sql="SELECT u.name, SUM(o.total_amount) as total_spent FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id, u.name ORDER BY total_spent DESC LIMIT 10;",
                explanation="Joins users and orders, sums spending per user, and shows top 10",
                category="ranking",
                difficulty="hard",
                tags=["users", "orders", "join", "sum", "order_by", "limit"]
            ),
            FewShotExample(
                question="Find all products that are out of stock",
                sql="SELECT * FROM products WHERE stock_quantity = 0;",
                explanation="Filters products where stock quantity is zero",
                category="filtering",
                difficulty="easy",
                tags=["products", "stock", "filtering", "equality"]
            ),
            FewShotExample(
                question="Show me orders from the last 30 days",
                sql="SELECT * FROM orders WHERE order_date >= CURRENT_DATE - INTERVAL '30 days';",
                explanation="Filters orders from the last 30 days using date arithmetic",
                category="date_filtering",
                difficulty="medium",
                tags=["orders", "date", "filtering", "interval"]
            ),
            FewShotExample(
                question="List all categories with their product counts",
                sql="SELECT c.name, COUNT(p.id) as product_count FROM categories c LEFT JOIN products p ON c.id = p.category_id GROUP BY c.id, c.name;",
                explanation="Joins categories with products and counts products per category",
                category="join_aggregation",
                difficulty="medium",
                tags=["categories", "products", "left_join", "count", "group_by"]
            )
        ]

    def add_example(self, example: FewShotExample) -> None:
        """
        Add a new few-shot example.
        
        Args:
            example (FewShotExample): Few-shot example to add
        """
        self.examples.append(example)

    def get_examples_by_category(self, category: str) -> List[FewShotExample]:
        """
        Get examples by category.
        
        Args:
            category (str): Example category
            
        Returns:
            List[FewShotExample]: List of examples in the category
        """
        return [ex for ex in self.examples if ex.category == category]

    def get_examples_by_difficulty(self, difficulty: str) -> List[FewShotExample]:
        """
        Get examples by difficulty level.
        
        Args:
            difficulty (str): Difficulty level (easy, medium, hard)
            
        Returns:
            List[FewShotExample]: List of examples with the difficulty
        """
        return [ex for ex in self.examples if ex.difficulty == difficulty]

    def get_examples_by_tags(self, tags: List[str]) -> List[FewShotExample]:
        """
        Get examples by tags.
        
        Args:
            tags (List[str]): List of tags to match
            
        Returns:
            List[FewShotExample]: List of examples with matching tags
        """
        return [ex for ex in self.examples if ex.tags and any(tag in ex.tags for tag in tags)]

    def select_examples(
            self,
            count: int = 3,
            category: Optional[str] = None,
            difficulty: Optional[str] = None,
            tags: Optional[List[str]] = None,
            exclude_questions: Optional[List[str]] = None
    ) -> List[FewShotExample]:
        """
        Select few-shot examples based on criteria.
        
        Args:
            count (int): Number of examples to select
            category (Optional[str]): Filter by category
            difficulty (Optional[str]): Filter by difficulty
            tags (Optional[List[str]]): Filter by tags
            exclude_questions (Optional[List[str]]): Questions to exclude
            
        Returns:
            List[FewShotExample]: Selected examples
        """
        # Start with all examples
        candidates = self.examples.copy()

        # Apply filters
        if category:
            candidates = [ex for ex in candidates if ex.category == category]

        if difficulty:
            candidates = [ex for ex in candidates if ex.difficulty == difficulty]

        if tags:
            candidates = [ex for ex in candidates if ex.tags and any(tag in ex.tags for tag in tags)]

        if exclude_questions:
            candidates = [ex for ex in candidates if ex.question not in exclude_questions]

        # Select random examples
        if len(candidates) <= count:
            return candidates

        return random.sample(candidates, count)  # NOSONAR

    def format_examples_for_prompt(self, examples: List[FewShotExample]) -> str:
        """
        Format few-shot examples for use in prompts.
        
        Args:
            examples (List[FewShotExample]): List of examples to format
            
        Returns:
            str: Formatted examples string
        """
        if not examples:
            return ""

        formatted = "Here are some examples:\n\n"

        for i, example in enumerate(examples, 1):
            formatted += f"Example {i}:\n"
            formatted += f"Question: {example.question}\n"
            formatted += f"SQL: {example.sql}\n"

            if example.explanation:
                formatted += f"Explanation: {example.explanation}\n"

            formatted += "\n"

        return formatted

    def get_similar_examples(self, question: str, count: int = 3) -> List[FewShotExample]:
        """
        Get examples similar to the given question.
        
        Args:
            question (str): Question to find similar examples for
            count (int): Number of similar examples to return
            
        Returns:
            List[FewShotExample]: Similar examples
        """
        # Simple similarity based on keywords
        question_words = set(question.lower().split())

        scored_examples = []
        for example in self.examples:
            example_words = set(example.question.lower().split())
            similarity = len(question_words.intersection(example_words))
            scored_examples.append((similarity, example))

        # Sort by similarity and return top examples
        scored_examples.sort(key=lambda x: x[0], reverse=True)
        return [ex for _, ex in scored_examples[:count]]

    def create_example_from_query(
            self,
            question: str,
            sql: str,
            explanation: str = None
    ) -> FewShotExample:
        """
        Create a new few-shot example from a query.
        
        Args:
            question (str): Natural language question
            sql (str): Generated SQL query
            explanation (Optional[str]): Optional explanation
            
        Returns:
            FewShotExample: Created example
        """
        # Determine category and difficulty based on SQL complexity
        category = self._determine_category(sql)
        difficulty = self._determine_difficulty(sql)
        tags = self._extract_tags(sql)

        return FewShotExample(
            question=question,
            sql=sql,
            explanation=explanation,
            category=category,
            difficulty=difficulty,
            tags=tags
        )

    def _determine_category(self, sql: str) -> str:
        """
        Determine the category of a SQL query.
        
        Args:
            sql (str): SQL query
            
        Returns:
            str: Category name
        """
        sql_upper = sql.upper()

        if SQL_JOIN in sql_upper:
            if SQL_GROUP_BY in sql_upper:
                return 'join_aggregation'
            return 'join_filter'
        if SQL_GROUP_BY in sql_upper:
            return 'aggregation'
        if SQL_ORDER_BY in sql_upper and SQL_LIMIT in sql_upper:
            return 'ranking'
        if SQL_WHERE in sql_upper:
            return 'filtering'
        return 'basic_select'

    def _determine_difficulty(self, sql: str) -> str:
        """
        Determine the difficulty of a SQL query.
        
        Args:
            sql (str): SQL query
            
        Returns:
            str: Difficulty level
        """
        sql_upper = sql.upper()

        # Count complexity indicators
        complexity_score = 0

        if SQL_JOIN in sql_upper:
            complexity_score += 2
        if SQL_GROUP_BY in sql_upper:
            complexity_score += 1
        if SQL_HAVING in sql_upper:
            complexity_score += 2
        if SQL_ORDER_BY in sql_upper:
            complexity_score += 1
        if SQL_LIMIT in sql_upper:
            complexity_score += 1
        if SQL_WHERE in sql_upper:
            complexity_score += 1

        if complexity_score <= 1:
            return 'easy'
        if complexity_score <= 3:
            return 'medium'
        return 'hard'

    def _extract_tags(self, sql: str) -> List[str]:
        """
        Extract tags from a SQL query.
        
        Args:
            sql (str): SQL query
            
        Returns:
            List[str]: List of tags
        """
        tags = []
        sql_upper = sql.upper()

        # SQL operation tags
        if SQL_SELECT in sql_upper:
            tags.append('select')
        if SQL_JOIN in sql_upper:
            tags.append('join')
        if SQL_GROUP_BY in sql_upper:
            tags.append('group_by')
        if SQL_ORDER_BY in sql_upper:
            tags.append('order_by')
        if SQL_HAVING in sql_upper:
            tags.append('having')
        if SQL_LIMIT in sql_upper:
            tags.append('limit')
        if SQL_WHERE in sql_upper:
            tags.append('where')

        # Aggregate function tags
        if SQL_COUNT in sql_upper:
            tags.append('count')
        if SQL_SUM in sql_upper:
            tags.append('sum')
        if SQL_AVG in sql_upper:
            tags.append('avg')
        if SQL_MAX in sql_upper:
            tags.append('max')
        if SQL_MIN in sql_upper:
            tags.append('min')

        return tags

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the few-shot examples.
        
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        total_examples = len(self.examples)

        categories = {}
        difficulties = {}
        tags = {}

        for example in self.examples:
            # Count categories
            if example.category:
                categories[example.category] = categories.get(example.category, 0) + 1

            # Count difficulties
            if example.difficulty:
                difficulties[example.difficulty] = difficulties.get(example.difficulty, 0) + 1

            # Count tags
            if example.tags:
                for tag in example.tags:
                    tags[tag] = tags.get(tag, 0) + 1

        return {
            'total_examples': total_examples,
            'categories': categories,
            'difficulties': difficulties,
            'tags': tags
        }
