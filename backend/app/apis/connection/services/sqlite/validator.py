"""
SQLite Query Validator Service

Validates SQL queries against database schema before execution.
Provides helpful error messages when columns don't exist.

Uses sqlglot for reliable SQL parsing instead of regex patterns.
"""

import logging
import re
from typing import Dict, Any, List, Tuple, Optional, Set

import sqlglot
from app.core.constants import WARNING_ERROR_VALIDATING_QUERY
from sqlglot import expressions as exp

logger = logging.getLogger(__name__)


class SQLiteQueryValidator:
    """Validates SQLite queries against database schema.
    
    Provides validation of SQL queries to ensure they reference valid tables
    and columns before execution. Helps prevent runtime errors by catching
    schema mismatches early.
    """

    def __init__(self):
        """Initialize the SQLite query validator.
        
        Sets up the validator with a logger instance for error reporting
        and debugging.
        """
        self.logger = logger

    def _extract_table_column_refs(self, sql_query: str) -> Dict[str, List[str]]:
        """
        Extract explicit table.column references using sqlglot parser.
        
        Args:
            sql_query (str): SQL query string.
    
        Returns:
            Dict[str, List[str]]: Dict mapping table names to column lists.
        """
        column_refs = {}

        try:
            # Parse SQL query into AST
            parsed = sqlglot.parse_one(sql_query, dialect="sqlite")
            if not parsed:
                return column_refs

            # Build alias map (table AS alias or table alias)
            alias_map = self._build_alias_map(parsed)

            # Extract all column references from the AST
            for column in parsed.find_all(exp.Column):
                table_name = None
                column_name = column.name.lower() if column.name else None

                if not column_name:
                    continue

                # Check if column has explicit table reference (table.column)
                if column.table:
                    table_name = column.table.lower()
                else:
                    # Implicit column - try to resolve from context
                    # For now, we'll handle this in the calling method
                    continue

                # Resolve alias if needed
                if table_name in alias_map:
                    table_name = alias_map[table_name]

                if table_name and column_name:
                    if table_name not in column_refs:
                        column_refs[table_name] = []
                    if column_name not in column_refs[table_name]:
                        column_refs[table_name].append(column_name)

        except Exception as e:
            # If parsing fails, fall back to regex (for backwards compatibility)
            self.logger.debug(f"sqlglot parsing failed, falling back to regex: {e}")
            pattern = r'[`"]?(\w+)[`"]?\s*\.\s*[`"]?(\w+)[`"]?'
            for match in re.finditer(pattern, sql_query, re.IGNORECASE):
                table_name = match.group(1).lower()
                column_name = match.group(2).lower()
                if table_name not in column_refs:
                    column_refs[table_name] = []
                if column_name not in column_refs[table_name]:
                    column_refs[table_name].append(column_name)

        return column_refs

    def _extract_columns_from_select(
            self,
            sql_upper: str,
            from_tables: List[str],
            column_refs: Dict
    ):
        """Extract column references from SELECT clause.
        
        Parses the SELECT clause of a SQL query and extracts column names,
        excluding SQL keywords and wildcards. Updates the column_refs dictionary
        with found columns for the first table in from_tables.
        
        Args:
            sql_upper (str): Uppercase SQL query string for case-insensitive
                parsing.
            from_tables (List[str]): List of table names extracted from FROM
                clause. Uses the first table if multiple tables are present.
            column_refs (Dict[str, List[str]]): Dictionary to update with found
                columns. Keys are table names, values are lists of column names.
                Modified in place.
    
        Returns:
            None: Modifies column_refs in place and returns nothing.
        """
        select_match = re.search(r'SELECT\s+(.*?)\s+FROM', sql_upper, re.DOTALL)
        if not select_match or not from_tables:
            return

        select_clause = select_match.group(1)
        columns = re.findall(r'(\w+)', select_clause)
        table = from_tables[0].lower()

        if table not in column_refs:
            column_refs[table] = []

        excluded = ['*', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN']
        for col in columns:
            col_lower = col.lower()
            if col_lower not in excluded and col_lower not in column_refs[table]:
                column_refs[table].append(col_lower)

    def _extract_columns_from_where(
            self,
            sql_upper: str,
            from_tables: List[str],
            column_refs: Dict
    ):
        """Extract column references from WHERE clause.
        
        Parses the WHERE clause of a SQL query and extracts column names used
        in comparison operations. Excludes SQL keywords and operators.
        Updates the column_refs dictionary with found columns.
        
        Args:
            sql_upper (str): Uppercase SQL query string for case-insensitive
                parsing.
            from_tables (List[str]): List of table names extracted from FROM
                clause. Uses the first table if multiple tables are present.
            column_refs (Dict[str, List[str]]): Dictionary to update with found
                columns. Keys are table names, values are lists of column names.
                Modified in place.
    
        Returns:
            None: Modifies column_refs in place and returns nothing.
        """
        # Simplified regex: match WHERE clause content
        pattern = r'WHERE\s+(.+?)(?:\s+(?:GROUP|ORDER)\s+BY|\s+LIMIT|$)'
        where_match = re.search(pattern, sql_upper, re.DOTALL | re.IGNORECASE)

        if not where_match or not from_tables:
            return

        where_clause = where_match.group(1)
        where_columns = re.findall(r'\b(\w+)\s*[=<>!]', where_clause)
        table = from_tables[0].lower()

        if table not in column_refs:
            column_refs[table] = []

        excluded = ['AND', 'OR', 'NOT', 'IN', 'LIKE', 'IS', 'NULL']
        for col in where_columns:
            col_lower = col.lower()
            if col_lower not in excluded and col_lower not in column_refs[table]:
                column_refs[table].append(col_lower)

    def _get_available_columns(self, table_schema) -> Set[str]:
        """Extract available column names from table schema.
        
        Handles multiple schema formats (list of dictionaries, list of strings,
        or dictionary) and extracts column names into a normalized set.
        
        Args:
            table_schema (Union[List[Dict[str, Any]], List[str], Dict[str, Any]]): Table schema in one
                of the following formats:
                - List[Dict[str, Any]]: List of dictionaries with 'column_name', 'name', or 'col' keys
                - List[str]: List of strings (column names directly)
                - Dict[str, Any]: Dictionary with column names as keys
    
        Returns:
            Set[str]: Set of available column names in lowercase for
                case-insensitive comparison.
        """
        available_columns = set()

        if isinstance(table_schema, list):
            for col_info in table_schema:
                if isinstance(col_info, dict):
                    col_name = (col_info.get("column_name") or
                                col_info.get("name") or
                                col_info.get("col"))
                    if col_name:
                        available_columns.add(col_name.lower())
                elif isinstance(col_info, str):
                    available_columns.add(col_info.lower())
        elif isinstance(table_schema, dict):
            available_columns = {key.lower() for key in table_schema.keys()}

        return available_columns

    def _validate_table_columns(
            self,
            columns: List[str],
            available_columns: Set[str]
    ) -> List[str]:
        """Validate columns exist for a table.
        
        Checks if each column in the provided list exists in the available
        columns set. Wildcard (*) is always considered valid.
        
        Args:
            columns (List[str]): List of column names to validate against
                the schema.
            available_columns (Set[str]): Set of valid column names from the
                table schema (typically lowercase for case-insensitive comparison).
    
        Returns:
            List[str]: List of invalid column names that don't exist in
                available_columns. Returns empty list if all columns are valid.
        """
        invalid = []
        for col_name in columns:
            col_lower = col_name.lower()
            if col_lower not in available_columns and col_lower != '*':
                invalid.append(col_name)
        return invalid

    def extract_column_references(self, sql_query: str) -> Dict[str, List[str]]:
        """Extract column references from SQL query grouped by table.
        
        Parses a SQL query to extract all column references, grouping them
        by table name. Handles explicit table.column references as well as
        implicit column references in SELECT and WHERE clauses.
        
        Args:
            sql_query (str): SQL query string to parse for column references.
    
        Returns:
            Dict[str, List[str]]: Dictionary mapping table names (lowercase)
                to lists of column names (lowercase) referenced in the query.
                Empty dictionary if no column references found.
        """
        sql_upper = sql_query.upper()

        # Extract explicit table.column references
        column_refs = self._extract_table_column_refs(sql_query)

        # Extract table names from FROM and JOIN clauses
        from_tables = re.findall(r'(?:FROM|JOIN)\s+[`"]?(\w+)[`"]?', sql_upper)

        # Extract columns from SELECT clause
        self._extract_columns_from_select(sql_upper, from_tables, column_refs)

        # Extract columns from WHERE clause
        self._extract_columns_from_where(sql_upper, from_tables, column_refs)

        return column_refs

    def validate_query_against_schema(
            self,
            sql_query: str,
            schema: Dict[str, Any]
    ) -> Tuple[bool, Optional[str], Optional[Dict[str, List[str]]]]:
        """Validate SQL query against database schema.
        
        Checks if all tables and columns referenced in the SQL query exist
        in the provided database schema. Returns detailed error messages
        with suggestions for invalid references.
        
        Args:
            sql_query (str): SQL query string to validate against the schema.
            schema (Dict[str, Any]): Database schema dictionary with structure:
                {
                    "tables": {
                        "table_name": [list of column dictionaries or column info]
                    }
                }
    
        Returns:
            Tuple[bool, Optional[str], Optional[Dict[str, List[str]]]]: A tuple
                containing:
                - bool: True if query is valid, False if validation errors found.
                - Optional[str]: Error message describing validation failures,
                    or None if query is valid.
                - Optional[Dict[str, List[str]]]: Dictionary mapping table names
                    to lists of available columns (for suggestions), or None if
                    query is valid or validation failed due to parsing errors.
        """
        try:
            # Extract table names from query
            table_pattern = r'(?:FROM|JOIN)\s+[`"]?(\w+)[`"]?'
            tables_in_query = set(re.findall(table_pattern, sql_query, re.IGNORECASE))

            if not tables_in_query:
                return True, None, None

            # Check if all tables exist
            schema_tables = {key.lower() for key in schema.get("tables", {}).keys()}
            missing_tables = [t for t in tables_in_query if t.lower() not in schema_tables]

            if missing_tables:
                available_tables = sorted(schema_tables)
                return False, f"Table(s) not found: {', '.join(missing_tables)}. Available tables: {', '.join(available_tables)}", None

            # Extract column references
            column_refs = self.extract_column_references(sql_query)

            # Validate columns exist in their respective tables
            invalid_columns = {}
            suggestions = {}

            for table_name, columns in column_refs.items():
                table_name_lower = table_name.lower()
                if table_name_lower not in schema.get("tables", {}):
                    continue

                table_schema = schema["tables"][table_name_lower]

                # Extract available columns from schema
                available_columns = self._get_available_columns(table_schema)
                suggestions[table_name_lower] = sorted(available_columns)

                # Validate columns
                invalid = self._validate_table_columns(
                    columns,
                    available_columns
                )
                if invalid:
                    invalid_columns[table_name_lower] = invalid

            if invalid_columns:
                error_parts = []
                for table, cols in invalid_columns.items():
                    available = suggestions.get(table, [])
                    error_parts.append(
                        f"Column(s) '{', '.join(cols)}' not found in table '{table}'. "
                        f"Available columns: {', '.join(available[:10])}"
                        + (f" (and {len(available) - 10} more)" if len(available) > 10 else "")
                    )
                return False, "; ".join(error_parts), suggestions

            return True, None, suggestions

        except Exception as e:
            self.logger.warning(WARNING_ERROR_VALIDATING_QUERY.format(error=e))
            # Don't fail validation if we can't parse - let database handle it
            return True, None, None

    def get_table_columns(self, table_name: str, schema: Dict[str, Any]) -> List[str]:
        """Get list of column names for a table from schema.
        
        Extracts column names from the schema for a specific table, handling
        multiple schema formats (list of dictionaries, list of strings, or
        dictionary).
        
        Args:
            table_name (str): Name of the table to get columns for. Case-insensitive.
            schema (Dict[str, Any]): Database schema dictionary with structure:
                {
                    "tables": {
                        "table_name": [list of column dictionaries or column info]
                    }
                }
    
        Returns:
            List[str]: List of column names for the specified table. Returns
                empty list if table not found in schema.
        """
        table_name_lower = table_name.lower()
        tables = schema.get("tables", {})

        if table_name_lower not in tables:
            return []

        table_schema = tables[table_name_lower]
        columns = []

        if isinstance(table_schema, list):
            for col_info in table_schema:
                if isinstance(col_info, dict):
                    col_name = col_info.get("column_name") or col_info.get("name") or col_info.get("col")
                    if col_name:
                        columns.append(col_name)
                elif isinstance(col_info, str):
                    columns.append(col_info)
        elif isinstance(table_schema, dict):
            columns = list(table_schema.keys())

        return columns


__all__ = ['SQLiteQueryValidator']
