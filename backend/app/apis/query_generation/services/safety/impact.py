"""
Query Impact Analyzer

Analyzes the potential impact of DELETE/UPDATE/INSERT queries including:
- Affected tables and relationships
- Estimated row count
- Foreign key constraints and cascading effects
- Child tables that might be affected
- INSERT validation and warnings
"""

import logging
import re
from typing import Dict, Any, List, Optional

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.connection_manager import connection_manager
from app.core.constants import (
    TABLE_NAME_EXTRACTION_ERROR,
    WARNING_TABLE_HAS_FK_CONSTRAINTS,
    RECOMMENDATION_ENSURE_REFERENCED_RECORDS,
    WARNING_INSERTING_MULTIPLE_ROWS,
    RECOMMENDATION_BATCH_INSERTION,
    ERROR_ANALYZING_DELETE_IMPACT,
    ERROR_ANALYZING_UPDATE_IMPACT,
    ERROR_ANALYZING_INSERT_IMPACT,
    ERROR_EXTRACTING_TABLE_FROM_INSERT,
    ERROR_EXTRACTING_INSERT_COLUMNS,
    ERROR_COUNTING_INSERT_VALUES,
    ERROR_EXTRACTING_TABLE_FROM_DELETE,
    ERROR_EXTRACTING_TABLE_FROM_UPDATE,
    WARNING_DELETING_FROM_MAY_AFFECT_CHILD_TABLES,
    ERROR_EXTRACTING_UPDATED_COLUMNS,
    ERROR_ESTIMATING_AFFECTED_ROWS,
    ERROR_ESTIMATING_ROWS_WITH_WHERE,
    ERROR_FINDING_RELATED_TABLES
)

logger = logging.getLogger(__name__)


class QueryImpactAnalyzer:
    """Analyzes the potential impact of destructive SQL queries.
    
    Provides detailed information about what would happen if a DELETE,
    UPDATE, or INSERT query were executed, without actually executing it.
    Analyzes affected rows, foreign key relationships, and cascade effects.
    
    Attributes:
        logger: Logger instance for this class.
    """

    def __init__(self):
        """Initialize the impact analyzer.
        
        Sets up the logger instance for the analyzer.
        """
        self.logger = logger

    def _get_warning_level(self, estimated_rows: int) -> str:
        """Get warning level based on estimated affected rows.
        
        Args:
            estimated_rows (int): Estimated number of rows that would be affected.
            
        Returns:
            Warning level string: "HIGH" if >10 rows, "MEDIUM" if >0 rows,
            "LOW" otherwise.
        """
        if estimated_rows > 10:
            return "HIGH"
        if estimated_rows > 0:
            return "MEDIUM"
        return "LOW"

    def analyze_delete_impact(
            self,
            sql_query: str,
            connection_request: DatabaseConnectionRequest,
            schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze the impact of a DELETE query.
        
        Analyzes what would happen if a DELETE query were executed, including
        estimated rows affected, related tables, and cascade effects.
        
        Args:
            sql_query (str): The DELETE SQL query string to analyze.
            connection_request (DatabaseConnectionRequest): Database connection parameters for querying
                table statistics.
            schema (Dict[str, Any]): Database schema information for relationship analysis.
            
        Returns:
            Dictionary containing:
                - analyzed: Boolean indicating if analysis was successful
                - operation: Operation type ("DELETE")
                - target_table: Name of table being deleted from
                - estimated_rows_affected: Estimated number of rows
                - has_where_clause: Whether query has WHERE clause
                - related_tables: Dictionary with 'references' and 'referenced_by'
                - cascade_effects: Dictionary with cascade analysis
                - warning_level: Warning level ("HIGH", "MEDIUM", or "LOW")
                - error: Error message if analysis failed
        """
        try:
            # Extract table name from DELETE query
            table_name = self._extract_table_from_delete(sql_query)

            if not table_name:
                return {
                    "analyzed": False,
                    "error": TABLE_NAME_EXTRACTION_ERROR
                }

            # Get current row count
            estimated_rows = self._get_estimated_affected_rows(
                sql_query, connection_request, table_name
            )

            # Find related tables (foreign key relationships)
            related_tables = self._find_related_tables(table_name, schema)

            # Determine if cascading deletes would occur
            cascade_info = self._analyze_cascade_effects(
                table_name, related_tables
            )

            return {
                "analyzed": True,
                "operation": "DELETE",
                "target_table": table_name,
                "estimated_rows_affected": estimated_rows,
                "has_where_clause": "WHERE" in sql_query.upper(),
                "related_tables": related_tables,
                "cascade_effects": cascade_info,
                "warning_level": self._get_warning_level(estimated_rows)
            }

        except Exception as e:
            self.logger.error(ERROR_ANALYZING_DELETE_IMPACT.format(error=str(e)))
            return {
                "analyzed": False,
                "error": str(e)
            }

    def analyze_update_impact(
            self,
            sql_query: str,
            connection_request: DatabaseConnectionRequest,
            schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze the impact of an UPDATE query.
        
        Analyzes what would happen if an UPDATE query were executed, including
        estimated rows affected, columns being updated, and related tables.
        
        Args:
            sql_query (str): The UPDATE SQL query string to analyze.
            connection_request (DatabaseConnectionRequest): Database connection parameters for querying
                table statistics.
            schema (Dict[str, Any]): Database schema information for relationship analysis.
            
        Returns:
            Dictionary containing:
                - analyzed: Boolean indicating if analysis was successful
                - operation: Operation type ("UPDATE")
                - target_table: Name of table being updated
                - estimated_rows_affected: Estimated number of rows
                - has_where_clause: Whether query has WHERE clause
                - updated_columns: List of column names being updated
                - related_tables: Dictionary with related table information
                - warning_level: Warning level ("HIGH", "MEDIUM", or "LOW")
                - error: Error message if analysis failed
        """
        try:
            # Extract table name from UPDATE query
            table_name = self._extract_table_from_update(sql_query)

            if not table_name:
                return {
                    "analyzed": False,
                    "error": TABLE_NAME_EXTRACTION_ERROR
                }

            # Get current row count
            estimated_rows = self._get_estimated_affected_rows(
                sql_query, connection_request, table_name
            )

            # Find related tables
            related_tables = self._find_related_tables(table_name, schema)

            # Extract columns being updated
            updated_columns = self._extract_updated_columns(sql_query)

            return {
                "analyzed": True,
                "operation": "UPDATE",
                "target_table": table_name,
                "estimated_rows_affected": estimated_rows,
                "has_where_clause": "WHERE" in sql_query.upper(),
                "updated_columns": updated_columns,
                "related_tables": related_tables,
                "warning_level": self._get_warning_level(estimated_rows)
            }

        except Exception as e:
            self.logger.error(ERROR_ANALYZING_UPDATE_IMPACT.format(error=str(e)))
            return {
                "analyzed": False,
                "error": str(e)
            }

    def analyze_insert_impact(
            self,
            sql_query: str,
            schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze the impact of an INSERT query.
        
        Analyzes an INSERT query to identify columns being inserted, number
        of rows, foreign key constraints, and generates warnings and
        recommendations.
        
        Args:
            sql_query (str): The INSERT SQL query string to analyze.
            schema (Dict[str, Any]): Database schema information for constraint analysis.
            
        Returns:
            Dictionary containing:
                - analyzed: Boolean indicating if analysis was successful
                - operation_type: Operation type ("INSERT")
                - target_table: Name of table being inserted into
                - columns: List of column names being inserted
                - values_count: Number of value rows in INSERT
                - related_tables: Dictionary with related table information
                - warnings: List of warning messages
                - recommendations: List of recommendation messages
                - warning_level: Warning level ("LOW" or "MEDIUM")
                - error: Error message if analysis failed
        """
        try:
            # Extract table name from INSERT query
            table_name = self._extract_table_from_insert(sql_query)

            if not table_name:
                return {
                    "analyzed": False,
                    "operation_type": "INSERT",
                    "error": TABLE_NAME_EXTRACTION_ERROR
                }

            # Extract columns being inserted
            insert_columns = self._extract_insert_columns(sql_query)

            # Count number of value rows
            values_count = self._count_insert_values(sql_query)

            # Find related tables
            related_tables = self._find_related_tables(table_name, schema)

            # Build warnings and recommendations
            warnings = []
            recommendations = []

            # Check if table has constraints
            if related_tables.get("references"):
                warnings.append(WARNING_TABLE_HAS_FK_CONSTRAINTS.format(tables=', '.join(related_tables['references'])))
                recommendations.append(RECOMMENDATION_ENSURE_REFERENCED_RECORDS)

            # Warn about multiple inserts
            if values_count > 1:
                warnings.append(WARNING_INSERTING_MULTIPLE_ROWS.format(count=values_count))
                if values_count > 10:
                    recommendations.append(RECOMMENDATION_BATCH_INSERTION)

            # Note: INSERT is now supported for MySQL, PostgreSQL, and Elasticsearch
            # Database type check removed - INSERT warnings are based on missing required fields only

            return {
                "analyzed": True,
                "operation_type": "INSERT",
                "target_table": table_name,
                "columns": insert_columns,
                "values_count": values_count,
                "related_tables": related_tables,
                "warnings": warnings,
                "recommendations": recommendations,
                "warning_level": "LOW" if values_count <= 10 else "MEDIUM"
            }

        except Exception as e:
            self.logger.error(ERROR_ANALYZING_INSERT_IMPACT.format(error=str(e)))
            return {
                "analyzed": False,
                "operation_type": "INSERT",
                "error": str(e)
            }

    def _extract_table_from_insert(self, sql_query: str) -> Optional[str]:
        """Extract table name from INSERT query.
        
        Args:
            sql_query (str): INSERT SQL query string.
            
        Returns:
            Optional[str]: Table name if found, None otherwise.
        """
        try:
            # Match: INSERT INTO table_name
            match = re.search(r'INSERT\s+INTO\s+["`]?(\w+)["`]?', sql_query, re.IGNORECASE)
            if match:
                return match.group(1)
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_TABLE_FROM_INSERT.format(error=str(e)))
        return None

    def _extract_insert_columns(self, sql_query: str) -> List[str]:
        """Extract columns from INSERT query.
        
        Args:
            sql_query (str): INSERT SQL query string.
            
        Returns:
            List[str]: List of column names found in the INSERT statement, or empty
            list if extraction fails.
        """
        try:
            # Match: INSERT INTO table (col1, col2, col3)
            match = re.search(r'INSERT\s+INTO\s+\w+\s*\(([^)]+)\)', sql_query, re.IGNORECASE)
            if match:
                columns_str = match.group(1)
                columns = [col.strip().strip('`"') for col in columns_str.split(',')]
                return columns
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_INSERT_COLUMNS.format(error=str(e)))
        return []

    def _count_insert_values(self, sql_query: str) -> int:
        """Count the number of value rows in INSERT query.
        
        Args:
            sql_query (str): INSERT SQL query string.
            
        Returns:
            int: Number of value rows found in the VALUES clause, or 1 if
            extraction fails (defaults to single row).
        """
        try:
            # Match: VALUES (...), (...), ...
            values_matches = re.findall(r'\([^)]+\)', sql_query[sql_query.upper().find('VALUES'):])
            return len(values_matches)
        except Exception as e:
            self.logger.error(ERROR_COUNTING_INSERT_VALUES.format(error=str(e)))
        return 1  # Default to 1 row

    def _extract_table_from_delete(self, sql_query: str) -> Optional[str]:
        """Extract table name from DELETE query.
        
        Args:
            sql_query (str): DELETE SQL query string.
            
        Returns:
            Optional[str]: Table name if found, None otherwise.
        """
        try:
            # Match: DELETE FROM table_name (handle various quote styles)
            match = re.search(r'DELETE\s+FROM\s+[`"]?(\w+)[`"]?', sql_query, re.IGNORECASE)
            if match:
                return match.group(1)
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_TABLE_FROM_DELETE.format(error=str(e)))
        return None

    def _extract_table_from_update(self, sql_query: str) -> Optional[str]:
        """Extract table name from UPDATE query.
        
        Args:
            sql_query (str): UPDATE SQL query string.
            
        Returns:
            Optional[str]: Table name if found, None otherwise.
        """
        try:
            # Match: UPDATE table_name SET
            match = re.search(r'UPDATE\s+["`]?(\w+)["`]?\s+SET', sql_query, re.IGNORECASE)
            if match:
                return match.group(1)
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_TABLE_FROM_UPDATE.format(error=str(e)))
        return None

    def _extract_updated_columns(self, sql_query: str) -> List[str]:
        """Extract columns being updated from UPDATE query.
        
        Extracts column names from the SET clause of an UPDATE query.
        
        Args:
            sql_query (str): UPDATE SQL query string.
            
        Returns:
            List[str]: List of column names found in the SET clause, or empty list
            if extraction fails.
        """
        try:
            # Match: SET col1 = val1, col2 = val2 (stop at WHERE or end)
            set_clause = re.search(r'SET\s+(.+)(?:\s+WHERE|$)', sql_query, re.IGNORECASE | re.DOTALL)
            if set_clause:
                assignments = set_clause.group(1).strip()
                # Extract column names from SET clause only
                columns = re.findall(r'(\w+)\s*=', assignments)
                return columns
        except Exception as e:
            self.logger.error(ERROR_EXTRACTING_UPDATED_COLUMNS.format(error=str(e)))
        return []

    def _get_estimated_affected_rows(
            self,
            sql_query: str,
            connection_request: DatabaseConnectionRequest,
            table_name: str
    ) -> int:
        """Estimate how many rows would be affected.
        
        Estimates the number of rows that would be affected by a DELETE or
        UPDATE query. For queries without WHERE clause, returns total table
        count. For queries with WHERE clause, attempts to estimate based on
        WHERE conditions.
        
        Args:
            sql_query (str): SQL query string to analyze.
            connection_request (DatabaseConnectionRequest): Database connection for querying table
                statistics.
            table_name (str): Name of the target table.
            
        Returns:
            int: Estimated number of rows that would be affected. Returns 999 if
            no WHERE clause and table count unavailable, or 0 on error.
        """
        try:
            # If no WHERE clause, all rows affected
            if "WHERE" not in sql_query.upper():
                # Try to get actual count from tables list
                try:
                    tables = connection_manager.get_tables(connection_request)
                    for table in tables:
                        if isinstance(table, dict) and table.get('name') == table_name:
                            estimated_rows = table.get('estimated_rows', 0)
                            self.logger.info(f"Found {estimated_rows} rows for table {table_name}")
                            return estimated_rows
                except Exception as e:
                    self.logger.warning(f"Could not get table count: {str(e)}")

                # Fallback: return a safe estimate
                return 999  # Unknown, but likely many

            else:
                # Has WHERE clause - try to estimate based on WHERE conditions
                estimated_rows = self._estimate_rows_with_where_clause(sql_query)
                return estimated_rows

        except Exception as e:
            self.logger.error(ERROR_ESTIMATING_AFFECTED_ROWS.format(error=str(e)))
            return 0

    def _estimate_rows_with_where_clause(self, sql_query: str) -> int:
        """Estimate rows affected by analyzing WHERE clause patterns.
        
        Analyzes WHERE clause patterns to estimate the number of rows that
        would be affected. Uses heuristics based on condition types (primary
        key, IN clauses, ranges, LIKE, NULL checks).
        
        Args:
            sql_query (str): SQL query string with WHERE clause.
            
        Returns:
            Estimated number of rows based on WHERE clause analysis:
                - 1 for primary key conditions
                - Value count for IN clauses (if <= 10)
                - 10 for range conditions
                - 5 for LIKE conditions
                - 15 for NULL checks
                - 3 for other conditions (default)
        """
        try:
            # Extract WHERE clause
            where_match = re.search(r'WHERE\s+(.+)(?:\s+ORDER\s+BY|\s+GROUP\s+BY|\s+LIMIT|$)', sql_query,
                                    re.IGNORECASE | re.DOTALL)
            if not where_match:
                return 50  # Fallback

            where_clause = where_match.group(1).strip()

            # Analyze WHERE clause patterns for better estimation
            where_upper = where_clause.upper()

            # Check for primary key conditions (usually very specific)
            pk_patterns = [
                r'(\w+_id)\s*=\s*\d+',
                r'(\w+)\s*=\s*\d+',
                r'id\s*=\s*\d+'
            ]

            for pattern in pk_patterns:
                if re.search(pattern, where_upper):
                    return 1  # Primary key conditions typically affect 1 row

            # Check for IN clauses with specific values
            in_match = re.search(r'IN\s*\(([^)]+)\)', where_clause, re.IGNORECASE)
            if in_match:
                values = in_match.group(1)
                # Count comma-separated values (rough estimate)
                value_count = len([v.strip() for v in values.split(',') if v.strip()])
                if value_count <= 10:  # Reasonable number of specific values
                    return value_count

            # Check for range conditions
            range_patterns = [
                r'BETWEEN\s+\d+\s+AND\s+\d+',  # BETWEEN number AND number
                r'<[>=]?\s*\d+',  # <, <=, >, >= number
                r'>[>=]?\s*\d+'
            ]

            for pattern in range_patterns:
                if re.search(pattern, where_upper):
                    return 10  # Range conditions might affect multiple rows

            # Check for LIKE patterns
            if 'LIKE' in where_upper:
                return 5  # LIKE conditions might match several rows

            # Check for IS NULL / IS NOT NULL
            if 'IS NULL' in where_upper or 'IS NOT NULL' in where_upper:
                return 15  # NULL checks might affect some rows

            # Default estimate for other WHERE conditions
            return 3

        except Exception as e:
            self.logger.error(ERROR_ESTIMATING_ROWS_WITH_WHERE.format(error=str(e)))
            return 3  # Conservative fallback

    def _find_fk_references(self, target_schema: List, schema: Dict) -> List[str]:
        """Find tables that the target table references via FKs.
        
        Identifies tables that the target table references through foreign
        key relationships. Uses referenced_table from schema when available,
        otherwise falls back to naming heuristic.
        
        Args:
            target_schema (List[Dict[str, Any]]): Schema information for the target table.
            schema (Dict[str, Any]): Complete database schema dictionary.
            
        Returns:
            List[str]: List of table names that the target table references.
        """
        references = []
        seen_tables = set()  # Avoid duplicates
        
        for column in target_schema:
            if isinstance(column, dict) and column.get('column_key') == 'FK':
                # First, try to use referenced_table from schema (most reliable)
                referenced_table = column.get('referenced_table')
                if referenced_table:
                    # Verify the referenced table exists in schema
                    if referenced_table in schema.get("tables", {}):
                        if referenced_table not in seen_tables:
                            references.append(referenced_table)
                            seen_tables.add(referenced_table)
                    continue
                
                # Fallback to naming heuristic for backward compatibility
                col_name = column.get('column_name', '')
                if col_name.endswith('_id'):
                    potential_table = col_name.replace('_id', '') + 's'
                    if potential_table in schema.get("tables", {}):
                        if potential_table not in seen_tables:
                            references.append(potential_table)
                            seen_tables.add(potential_table)
        
        return references

    def _is_fk_to_table(self, column: Dict, table_name: str) -> bool:
        """Check if a column is an FK pointing to the given table.
        
        Uses referenced_table from schema when available, otherwise falls back
        to naming heuristic.
        
        Args:
            column (Dict[str, Any]): Column dictionary to check.
            table_name (str): Table name to check against.
            
        Returns:
            bool: True if the column is a foreign key pointing to the given table,
            False otherwise.
        """
        if not isinstance(column, dict) or column.get('column_key') != 'FK':
            return False
        
        # First, try to use referenced_table from schema (most reliable)
        referenced_table = column.get('referenced_table')
        if referenced_table:
            # Case-insensitive comparison
            return referenced_table.lower() == table_name.lower()
        
        # Fallback to naming heuristic for backward compatibility
        col_name = column.get('column_name', '')
        return table_name.rstrip('s').lower() in col_name.lower()

    def _find_child_tables(self, table_name: str, schema: Dict) -> List[str]:
        """Find tables that reference the target table (child tables).
        
        Identifies tables that have foreign keys referencing the target table.
        These are "child" tables that would be affected by operations on
        the target table.
        
        Args:
            table_name (str): Name of the target table.
            schema (Dict[str, Any]): Complete database schema dictionary.
            
        Returns:
            List[str]: List of table names that reference the target table.
        """
        referenced_by = []
        for other_table, other_schema in schema["tables"].items():
            if other_table == table_name:
                continue

            for column in other_schema:
                if self._is_fk_to_table(column, table_name):
                    referenced_by.append(other_table)
                    break
        return referenced_by

    def _find_related_tables(
            self,
            table_name: str,
            schema: Dict[str, Any]
    ) -> Dict[str, List[str]]:
        """Find tables related to the target table via foreign keys.
        
        Finds all tables related to the target table through foreign key
        relationships in both directions.
        
        Args:
            table_name (str): Name of the target table.
            schema (Dict[str, Any]): Complete database schema dictionary.
            
        Returns:
            Dict[str, List[str]]: Dictionary with:
                - references: List of tables that this table references (FK from)
                - referenced_by: List of tables that reference this table (FK to)
        """
        try:
            if "tables" not in schema:
                return {"references": [], "referenced_by": []}

            target_schema = schema["tables"].get(table_name, [])

            return {
                "references": self._find_fk_references(target_schema, schema),
                "referenced_by": self._find_child_tables(table_name, schema)
            }

        except Exception as e:
            self.logger.error(ERROR_FINDING_RELATED_TABLES.format(error=str(e)))
            return {"references": [], "referenced_by": []}

    def _analyze_cascade_effects(
            self,
            table_name: str,
            related_tables: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """Analyze potential CASCADE effects of deletion.
        
        Analyzes what child tables would be affected by a deletion operation
        on the target table, including cascade warnings.
        
        Args:
            table_name (str): Name of the target table being deleted from.
            related_tables (Dict[str, List[str]]): Dictionary with related table information
                containing 'referenced_by' list.
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - has_child_tables: Boolean indicating if child tables exist
                - child_tables: List of child table names
                - cascade_warning: Boolean indicating if cascade warning needed
                - cascade_message: Human-readable cascade warning message
        """
        child_tables = related_tables.get("referenced_by", [])

        return {
            "has_child_tables": len(child_tables) > 0,
            "child_tables": child_tables,
            "cascade_warning": len(child_tables) > 0,
            "cascade_message": (
                WARNING_DELETING_FROM_MAY_AFFECT_CHILD_TABLES.format(
                    table_name=table_name,
                    child_count=len(child_tables),
                    child_tables=', '.join(child_tables)
                )
                if child_tables
                else f"No child tables reference '{table_name}'"
            )
        }


# Global instance
query_impact_analyzer = QueryImpactAnalyzer()

__all__ = ['QueryImpactAnalyzer', 'query_impact_analyzer']
