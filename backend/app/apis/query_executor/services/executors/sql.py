"""
Shared SQL Utilities

Common utilities and helper functions for SQL-based database executors
(PostgreSQL, MySQL, SQLite).
"""

import re
from typing import List, Dict, Optional

from app.core.constants import (
    ERROR_MULTIPLE_STATEMENTS,
    MSG_MALFORMED_QUERY,
)
from app.core.exceptions import DatabaseConnectionException

# Regex patterns for SQL query parsing
REGEX_INSERT_TABLE = r'INSERT INTO (\w+)'
REGEX_UPDATE_TABLE = r'UPDATE (\w+)'
REGEX_CREATE_TABLE = r'CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+(\w+)'
REGEX_DROP_TABLE = r'DROP\s+TABLE(?:\s+IF\s+EXISTS)?\s+(\w+)'


class SQLUtils:
    """Utility class for SQL query processing and validation."""

    @staticmethod
    def validate_query_format(sql_query: str) -> None:
        """
        Validate SQL query format and prevent multiple statements.
        
        Args:
            sql_query (str): SQL query to validate.
            
        Raises:
            DatabaseConnectionException: If query is invalid.
        """
        # Sanitize query to prevent multiple statements
        if ';' in sql_query.strip()[:-1]:
            raise DatabaseConnectionException(
                ERROR_MULTIPLE_STATEMENTS,
                "INVALID_QUERY",
                {"query": sql_query}
            )

    @staticmethod
    def validate_malformed_query(sql_query: str) -> None:
        """
        Check for malformed SQL queries.
        
        Args:
            sql_query (str): SQL query to validate.
            
        Raises:
            DatabaseConnectionException: If query is malformed.
        """
        query_upper = sql_query.strip().upper()

        # Check for malformed SQL queries (like "with the current database schema")
        malformed_indicators = [
            "WITH THE CURRENT DATABASE SCHEMA",
            "WITH THE CURRENT",  # Catch partial matches
            "CURRENT DATABASE SCHEMA",  # Catch without "with"
            "NEAR \"CURRENT\"",
            "SYNTAX ERROR",
            "INVALID SQL",
            "MALFORMED"
        ]

        # Check for queries that start with "WITH" but aren't proper SQL WITH clauses
        # Proper WITH clauses should be: WITH cte AS (SELECT ...) SELECT ...
        # Malformed ones are just: "with the current database schema"
        if query_upper.startswith("WITH") and "SELECT" not in query_upper:
            # This is likely a malformed query, not a proper CTE
            if any(indicator in query_upper for indicator in ["CURRENT", "DATABASE", "SCHEMA"]):
                raise DatabaseConnectionException(
                    "Your question cannot be answered with the current database schema. Please ask a question related to the available data.",
                    "MALFORMED_QUERY",
                    {"query": sql_query}
                )

        if any(indicator in query_upper for indicator in malformed_indicators):
            raise DatabaseConnectionException(
                MSG_MALFORMED_QUERY,
                "MALFORMED_QUERY",
                {"query": sql_query}
            )

    @staticmethod
    def convert_to_count_query(sql_query: str) -> Optional[str]:
        """
        Convert a SELECT query to a COUNT query.
        
        Args:
            sql_query (str): Original SELECT query.
        
        Returns:
            str | None: COUNT query string or None if conversion fails.
        """
        try:
            # Remove LIMIT and OFFSET clauses
            query_without_limit = re.sub(r'\s+LIMIT\s+\d+', '', sql_query, flags=re.IGNORECASE)
            query_without_offset = re.sub(r'\s+OFFSET\s+\d+', '', query_without_limit, flags=re.IGNORECASE)

            # Replace SELECT ... FROM with SELECT COUNT(*) FROM (use non-greedy match)
            count_query = re.sub(
                r'SELECT\s+.+?\s+FROM',
                'SELECT COUNT(*) FROM',
                query_without_offset,
                flags=re.IGNORECASE | re.DOTALL
            )

            # Remove ORDER BY clause as it's not needed for counting
            count_query = re.sub(r'\s+ORDER\s+BY\s+[^;]+(?=WHERE|GROUP|HAVING|LIMIT|$)', '', count_query,
                                 flags=re.IGNORECASE)

            return count_query.strip()
        except Exception:
            return None

    @staticmethod
    def extract_table_name(sql_query: str, query_type: str = "INSERT") -> str:
        """
        Extract table name from INSERT or UPDATE query.
        
        Args:
            sql_query (str): SQL query.
            query_type (str): Type of query (INSERT or UPDATE).
        
        Returns:
            str: Table name or "unknown_table" if not found.
        """
        if query_type == "INSERT":
            pattern = REGEX_INSERT_TABLE
        elif query_type == "CREATE":
            pattern = REGEX_CREATE_TABLE
        elif query_type == "DROP":
            pattern = REGEX_DROP_TABLE
        else:
            pattern = REGEX_UPDATE_TABLE
        table_match = re.search(pattern, sql_query, re.IGNORECASE)
        return table_match.group(1) if table_match else "unknown_table"

    @staticmethod
    def generate_unique_column_names(column_names: List[str], sql_query: Optional[str] = None) -> List[str]:
        """
        Generate unique column names while preserving original order.

        Args:
            column_names (List[str]): Raw column names returned by the cursor.
            sql_query (str | None): Original SQL query used to enrich column labels.

        Returns:
            List[str]: A list of column names where duplicates receive numeric suffixes.
        """
        derived_names = SQLUtils._derive_column_aliases(sql_query, column_names)
        base_names = derived_names or column_names

        seen: Dict[str, int] = {}
        unique_names: List[str] = []

        for name in base_names:
            if name is None or name == "":
                base_name = "column"
            else:
                base_name = name

            if base_name not in seen:
                seen[base_name] = 1
                unique_names.append(base_name)
                continue

            seen[base_name] += 1
            unique_name = f"{base_name}_{seen[base_name]}"
            unique_names.append(unique_name)

        return unique_names

    @staticmethod
    def _derive_column_aliases(sql_query: Optional[str], column_names: List[str]) -> Optional[List[str]]:
        """
        Derive descriptive column aliases using table names when possible.

        Args:
            sql_query (str | None): Executed SQL statement.
            column_names (List[str]): Raw names from cursor.description.

        Returns:
            List[str] | None: List of derived column labels or None if parsing fails.
        """
        if not sql_query:
            return None

        select_clause = SQLUtils._extract_select_clause(sql_query)
        if not select_clause:
            return None

        select_items = SQLUtils._split_select_items(select_clause)
        if len(select_items) != len(column_names):
            return None

        alias_map = SQLUtils._extract_table_aliases(sql_query)
        derived_names: List[str] = []

        for item, fallback_name in zip(select_items, column_names):
            alias = SQLUtils._parse_select_item_alias(item)
            if alias:
                derived_names.append(alias)
                continue

            table_column = SQLUtils._parse_table_and_column(item, alias_map)
            if table_column:
                derived_names.append(table_column)
                continue

            derived_names.append(fallback_name or "column")

        return derived_names

    @staticmethod
    def _extract_select_clause(sql_query: str) -> Optional[str]:
        """
        Extract the SELECT clause from a SQL query.
        
        Args:
            sql_query (str): SQL query string.
        
        Returns:
            str | None: SELECT clause or None if not found.
        """
        match = re.search(r'\bSELECT\b(.*?)\bFROM\b', sql_query, flags=re.IGNORECASE | re.DOTALL)
        if not match:
            return None
        return match.group(1)

    @staticmethod
    def _split_select_items(select_clause: str) -> List[str]:
        """
        Split the SELECT clause into individual expressions.
        
        Args:
            select_clause (str): SELECT clause string.
        
        Returns:
            List[str]: List of individual select items.
        """
        items: List[str] = []
        current = []
        depth = 0
        for char in select_clause:
            if char == '(':
                depth += 1
            elif char == ')':
                depth = max(0, depth - 1)
            if char == ',' and depth == 0:
                item = ''.join(current).strip()
                if item:
                    items.append(item)
                current = []
                continue
            current.append(char)
        trailing = ''.join(current).strip()
        if trailing:
            items.append(trailing)
        return items

    @staticmethod
    def _extract_table_aliases(sql_query: str) -> Dict[str, str]:
        """
        Extract mapping of table aliases to table names from a SQL query.
        
        Args:
            sql_query (str): SQL query string.
        
        Returns:
            Dict[str, str]: Mapping of alias (lowercase) to table name.
        """
        alias_map: Dict[str, str] = {}
        for match in re.finditer(
                r'\b(FROM|JOIN)\s+([a-zA-Z_][\w]*)\s+(?:AS\s+)?([a-zA-Z_][\w]*)',
                sql_query,
                flags=re.IGNORECASE,
        ):
            table_name = match.group(2)
            alias = match.group(3)
            alias_map[alias.lower()] = table_name
        return alias_map

    @staticmethod
    def _parse_select_item_alias(select_item: str) -> Optional[str]:
        """
        Parse explicit alias defined via AS keyword in a select item.
        
        Args:
            select_item (str): Select item string.
        
        Returns:
            str | None: Alias name or None if not found.
        """
        parts = re.split(r'\s+AS\s+', select_item, flags=re.IGNORECASE)
        if len(parts) != 2:
            return None
        alias = parts[1].strip().strip('`"[]')
        return alias or None

    @staticmethod
    def _parse_table_and_column(select_item: str, alias_map: Dict[str, str]) -> Optional[str]:
        """
        Parse table alias and column from a select item.
        
        Args:
            select_item (str): Select item string.
            alias_map (Dict[str, str]): Mapping of aliases to table names.
        
        Returns:
            str | None: Table_column format string or None if not found.
        """
        match = re.search(r'([a-zA-Z_][\w]*)\.([a-zA-Z_][\w]*)', select_item)
        if not match:
            return None
        alias = match.group(1)
        column = match.group(2)
        table_name = alias_map.get(alias.lower(), alias)
        return f"{table_name}_{column}"
