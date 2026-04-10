"""
Rule-Based Query Generator Service

Provides SQL query generation from natural language using pattern matching.
This is a rule-based implementation that uses regex patterns to generate SQL.
For advanced AI-powered generation, use the AI/NLP services instead.

Patterns are loaded from YAML configuration file for easy customization.
"""

import logging
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

import yaml

logger = logging.getLogger(__name__)

# Path to patterns configuration file
PATTERNS_CONFIG_PATH = Path(__file__).parent.parent.parent.parent.parent / "data" / "prompts" / "query_patterns.yaml"


class RuleBasedQueryGenerator:
    """Rule-based SQL generation from natural language questions.
    
    Uses pattern matching and regex to generate SQL queries from natural
    language input. This is a deterministic approach suitable for simple
    queries. For complex queries, use AI-powered query generation services.
    
    Patterns are loaded from YAML configuration file, making it easy to
    customize or extend without modifying code. The generator supports:
    - DELETE queries (with WHERE clause detection)
    - INSERT queries (with column extraction from schema)
    - UPDATE queries (with ID extraction)
    - SELECT queries (for "show all" / "list all" patterns)
    - COUNT queries (for counting records)
    - Raw SQL detection (if input is already SQL)
    
    Example:
        ```python
        generator = RuleBasedQueryGenerator()
        sql = generator.generate_sql_from_question(
            "show all users",
            schemas={"users": [...]},
            tables=[{"name": "users"}]
        )
        # Returns: "SELECT * FROM users"
        ```
    
    Note:
        This is a fallback generator for simple queries. For production
        use with complex queries, integrate with AI/NLP services that
        can understand context and generate more sophisticated SQL.
    """

    def __init__(self, patterns_config_path: Optional[Path] = None):
        """Initialize the rule-based query generator.
        
        Loads query patterns from YAML configuration file. If the file
        doesn't exist or fails to load, falls back to hardcoded default
        patterns.
        
        Args:
            patterns_config_path (Optional[Path]): Path to YAML patterns
                config file. If not provided, uses the default path:
                `backend/data/prompts/query_patterns.yaml`.
        
        Raises:
            FileNotFoundError: If patterns_config_path is provided but
                doesn't exist (only if explicitly provided, not for default).
            yaml.YAMLError: If the YAML file is malformed (falls back to
                defaults in this case).
        
        Note:
            The generator will log a warning if the config file is missing
            and use default patterns. This allows the system to work even
            if the config file is not present.
        """
        self.logger = logger
        self.patterns_config_path = patterns_config_path or PATTERNS_CONFIG_PATH
        self._patterns = self._load_patterns()

    def _load_patterns(self) -> Dict[str, Any]:
        """
        Load query patterns from YAML configuration file.
        
        Returns:
            Dict[str, Any]: Loaded patterns configuration.
        """
        try:
            if self.patterns_config_path.exists():
                with open(self.patterns_config_path, 'r', encoding='utf-8') as f:
                    patterns = yaml.safe_load(f) or {}
                    self.logger.debug(f"Loaded query patterns from {self.patterns_config_path}")
                    return patterns
            else:
                self.logger.warning(
                    f"Patterns config file not found at {self.patterns_config_path}. "
                    "Using default hardcoded patterns."
                )
                return self._get_default_patterns()
        except Exception as e:
            self.logger.error(f"Failed to load patterns config: {e}. Using defaults.")
            return self._get_default_patterns()

    def _get_default_patterns(self) -> Dict[str, Any]:
        """
        Get default hardcoded patterns as fallback.
        
        Returns:
            Dict[str, Any]: Default patterns configuration.
        """
        return {
            "delete": {
                "keywords": ["delete"],
                "templates": {
                    "with_where": "DELETE FROM {table} WHERE id = {id}",
                    "with_where_default": "DELETE FROM {table} WHERE id = 1",
                    "without_where": "DELETE FROM {table}",
                    "default": "DELETE FROM users WHERE id = 1"
                }
            },
            "insert": {
                "keywords": ["insert", "add", "create"],
                "templates": {
                    "with_columns": "INSERT INTO {table} ({columns}) VALUES ({placeholders})",
                    "default": "INSERT INTO {table} (name) VALUES ('New Entry')",
                    "fallback": "INSERT INTO users (name, email) VALUES ('New User', 'user@example.com')"
                }
            },
            "update": {
                "keywords": ["update", "change", "modify"],
                "templates": {
                    "with_id": "UPDATE {table} SET name = 'Updated' WHERE id = {id}",
                    "default": "UPDATE {table} SET name = 'Updated' WHERE id = 1",
                    "fallback": "UPDATE users SET name = 'Updated' WHERE id = 1"
                }
            },
            "select": {
                "keywords": ["show all", "list all"],
                "templates": {
                    "all_columns": "SELECT * FROM {table}",
                    "default_table": "SELECT * FROM users"
                }
            },
            "count": {
                "keywords": ["count"],
                "templates": {
                    "count_all": "SELECT COUNT(*) as count FROM {table}"
                }
            },
            "raw_sql": {
                "patterns": ["select.*from", "SELECT.*FROM"],
                "min_keywords": 2
            }
        }

    def generate_sql_from_question(
            self,
            question: str,
            schemas: Dict[str, Any],
            tables: List[Dict]
    ) -> Optional[str]:
        """Generate SQL query from natural language question.
        
        Analyzes the question using pattern matching against configured
        keywords and generates an appropriate SQL query. The method checks
        for query types in order: DELETE, INSERT, UPDATE, SELECT, COUNT.
        If none match, checks if the input is already raw SQL.
        
        Args:
            question (str): Natural language question from the user.
                Examples: "show all users", "delete user with id 5",
                "insert into products", "count orders".
            schemas (Dict[str, Any]): Database schemas dictionary mapping
                table names to their column definitions. Used for INSERT
                queries to extract column names. Format:
                {"table_name": [{"column_name": "...", "type": "..."}, ...]}
            tables (List[Dict]): List of available tables in the database.
                Each table is a dictionary with at least a "name" key.
                Example: [{"name": "users"}, {"name": "orders"}]
    
        Returns:
            Optional[str]: Generated SQL query string if a pattern matches,
                or None if the question doesn't match any known patterns.
                Returns the original question if it's detected as raw SQL.
        
        Example:
            ```python
            sql = generator.generate_sql_from_question(
                "show all users",
                schemas={"users": [{"column_name": "id"}, {"column_name": "name"}]},
                tables=[{"name": "users"}]
            )
            # Returns: "SELECT * FROM users"
            ```
        
        Note:
            This is a simple pattern-matching approach. It may not handle
            complex queries or ambiguous questions. For production use,
            consider using AI-powered query generation for better accuracy.
        """
        question_lower = question.lower().strip()
        table_names = [table["name"] for table in tables]

        # Pattern matching for different query types using config
        delete_keywords = self._patterns.get("delete", {}).get("keywords", ["delete"])
        if any(keyword in question_lower for keyword in delete_keywords):
            return self._generate_delete_query(question_lower, table_names)

        insert_keywords = self._patterns.get("insert", {}).get("keywords", ["insert", "add", "create"])
        if any(keyword in question_lower for keyword in insert_keywords):
            return self._generate_insert_query(question_lower, table_names, schemas)

        update_keywords = self._patterns.get("update", {}).get("keywords", ["update", "change", "modify"])
        if any(keyword in question_lower for keyword in update_keywords):
            return self._generate_update_query(question_lower, table_names)

        select_keywords = self._patterns.get("select", {}).get("keywords", ["show all", "list all"])
        if any(keyword in question_lower for keyword in select_keywords):
            return self._generate_select_query(question_lower, table_names)

        count_keywords = self._patterns.get("count", {}).get("keywords", ["count"])
        if any(keyword in question_lower for keyword in count_keywords):
            return self._generate_count_query(question_lower, table_names)

        # Check if already raw SQL
        raw_sql = self._check_raw_sql_query(question, question_lower)
        if raw_sql:
            return raw_sql

        return None

    def _generate_delete_query(self, question_lower: str, table_names: List[str]) -> str:
        """
        Generate DELETE query from pattern matching.
        
        Args:
            question_lower (str): Lowercase natural language question.
            table_names (List[str]): List of available table names.
    
        Returns:
            str: Generated DELETE SQL query.
        """
        templates = self._patterns.get("delete", {}).get("templates", {})

        for table_name in table_names:
            if table_name in question_lower:
                if "where" in question_lower or "id" in question_lower:
                    id_match = re.search(r'\b(\d+)\b', question_lower)
                    if id_match:
                        return templates.get("with_where", "DELETE FROM {table} WHERE id = {id}").format(
                            table=table_name, id=id_match.group(1)
                        )
                    return templates.get("with_where_default", "DELETE FROM {table} WHERE id = 1").format(
                        table=table_name
                    )
                else:
                    return templates.get("without_where", "DELETE FROM {table}").format(table=table_name)
        return templates.get("default", "DELETE FROM users WHERE id = 1")

    def _generate_insert_query(
            self,
            question_lower: str,
            table_names: List[str],
            schemas: Dict[str, Any]
    ) -> str:
        """
        Generate INSERT query from pattern matching.
        
        Args:
            question_lower (str): Lowercase natural language question.
            table_names (List[str]): List of available table names.
            schemas (Dict[str, Any]): Database schemas dictionary.
    
        Returns:
            str: Generated INSERT SQL query.
        """
        templates = self._patterns.get("insert", {}).get("templates", {})

        for table_name in table_names:
            if table_name in question_lower:
                if table_name in schemas and schemas[table_name]:
                    columns = [
                        col.get("column_name", col.get("name", ""))
                        for col in schemas[table_name][:3]
                    ]
                    placeholders = ["?" for _ in columns]
                    return templates.get("with_columns",
                                         "INSERT INTO {table} ({columns}) VALUES ({placeholders})").format(
                        table=table_name,
                        columns=', '.join(columns),
                        placeholders=', '.join(placeholders)
                    )
                return templates.get("default", "INSERT INTO {table} (name) VALUES ('New Entry')").format(
                    table=table_name
                )
        return templates.get("fallback", "INSERT INTO users (name, email) VALUES ('New User', 'user@example.com')")

    def _generate_update_query(self, question_lower: str, table_names: List[str]) -> str:
        """
        Generate UPDATE query from pattern matching.
        
        Args:
            question_lower (str): Lowercase natural language question.
            table_names (List[str]): List of available table names.
    
        Returns:
            str: Generated UPDATE SQL query.
        """
        templates = self._patterns.get("update", {}).get("templates", {})

        for table_name in table_names:
            if table_name in question_lower:
                id_match = re.search(r'\b(\d+)\b', question_lower)
                if id_match:
                    return templates.get("with_id", "UPDATE {table} SET name = 'Updated' WHERE id = {id}").format(
                        table=table_name, id=id_match.group(1)
                    )
                return templates.get("default", "UPDATE {table} SET name = 'Updated' WHERE id = 1").format(
                    table=table_name
                )
        return templates.get("fallback", "UPDATE users SET name = 'Updated' WHERE id = 1")

    def _generate_select_query(self, question_lower: str, table_names: List[str]) -> Optional[str]:
        """
        Generate SELECT query from pattern matching.
        
        Args:
            question_lower (str): Lowercase natural language question.
            table_names (List[str]): List of available table names.
    
        Returns:
            Optional[str]: Generated SELECT SQL query or None.
        """
        templates = self._patterns.get("select", {}).get("templates", {})
        select_keywords = self._patterns.get("select", {}).get("keywords", ["show all", "list all"])

        if any(keyword in question_lower for keyword in select_keywords):
            for table_name in table_names:
                if table_name in question_lower:
                    return templates.get("all_columns", "SELECT * FROM {table}").format(table=table_name)
            if "users" in table_names:
                return templates.get("default_table", "SELECT * FROM users")
        return None

    def _generate_count_query(self, question_lower: str, table_names: List[str]) -> Optional[str]:
        """
        Generate COUNT query from pattern matching.
        
        Args:
            question_lower (str): Lowercase natural language question.
            table_names (List[str]): List of available table names.
    
        Returns:
            Optional[str]: Generated COUNT SQL query or None.
        """
        templates = self._patterns.get("count", {}).get("templates", {})

        for table_name in table_names:
            if table_name in question_lower:
                return templates.get("count_all", "SELECT COUNT(*) as count FROM {table}").format(
                    table=table_name
                )
        return None

    def _check_raw_sql_query(self, question: str, question_lower: str) -> Optional[str]:
        """
        Check if question is already a SQL query and return as-is.
        
        Args:
            question (str): Original question text.
            question_lower (str): Lowercase question text.
    
        Returns:
            Optional[str]: SQL query if detected, None otherwise.
        """
        raw_sql_config = self._patterns.get("raw_sql", {})
        patterns = raw_sql_config.get("patterns", ["select.*from"])
        min_keywords = raw_sql_config.get("min_keywords", 2)

        # Check if question matches any raw SQL pattern
        for pattern in patterns:
            if re.search(pattern, question_lower, re.IGNORECASE):
                # Count SQL keywords to ensure it's actually SQL
                sql_keywords = ["select", "from", "where", "insert", "update", "delete", "join"]
                keyword_count = sum(1 for keyword in sql_keywords if keyword in question_lower)
                if keyword_count >= min_keywords:
                    return question
        return None

    def extract_tables_from_sql(self, sql: str) -> List[str]:
        """
        Extract table names from SQL query.
        
        Args:
            sql (str): SQL query string.
    
        Returns:
            List[str]: List of table names.
        """
        # Simple regex to find table names after FROM and JOIN
        pattern = r'(?:FROM|JOIN)\s+(\w+)'
        matches = re.findall(pattern, sql.upper())
        return list(set(matches))


__all__ = ['RuleBasedQueryGenerator']
