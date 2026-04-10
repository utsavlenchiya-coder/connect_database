"""
Relationship Analyzer Service

This module analyzes database table relationships and generates
human-readable explanations using LLM.

Supported for: PostgreSQL, MySQL, SQLite only
"""

import logging
import math
import re
from collections import deque
from difflib import get_close_matches
from typing import Dict, Any, List, Optional, Tuple, Set

from app.ai.llm.base import BaseNLPService
from app.ai.prompts.templates import PromptTemplateManager
from app.core.constants import (
    ERROR_NO_SCHEMA_AVAILABLE,
    ERROR_RELATIONSHIP_NOT_SUPPORTED,
    ERROR_FAILED_TO_ANALYZE_RELATIONSHIPS,
    ERROR_RELATIONSHIP_ANALYSIS_FAILED,
    ERROR_NO_RELATIONSHIP_PATH_FOUND,
    ERROR_NO_DIRECT_RELATIONSHIP_FOUND
)


class RelationshipAnalyzer:
    """Analyzes and explains table relationships in SQL databases.
    
    Extracts foreign key relationships from schema and generates
    human-friendly explanations using LLM. Supports direct and indirect
    relationships, many-to-many through junction tables, and chain paths.
    Only supports PostgreSQL, MySQL, and SQLite.
    
    Attributes:
        nlp_service: NLP service instance for generating explanations.
        template_manager: Template manager for prompt templates.
        logger: Logger instance for this class.
    """

    def __init__(
            self,
            nlp_service: BaseNLPService,
            template_manager: Optional[PromptTemplateManager] = None
    ):
        """Initialize relationship analyzer.
        
        Sets up the relationship analyzer with NLP service and template manager.
        Creates a template manager if none is provided.
        
        Args:
            nlp_service (BaseNLPService): NLP service instance for generating explanations.
            template_manager (Optional[PromptTemplateManager]): Optional template manager instance. If None,
                creates a new PromptTemplateManager.
        """
        self.nlp_service = nlp_service
        self.template_manager = (
                template_manager or PromptTemplateManager()
        )
        self.logger = logging.getLogger(self.__class__.__name__)

    async def explain_relationships(
            self,
            question: str,
            schema: Dict[str, Any],
            database_type: str = "postgresql"
    ) -> Dict[str, Any]:
        """Explain database relationships based on user question.
        
        Analyzes the user's question to determine which relationships to
        explain. Handles specific two-table relationships, single-table
        relationships, multiple tables, or all relationships.
        
        Args:
            question (str): User's natural language question about relationships.
            schema (Dict[str, Any]): Database schema information containing 'tables' key.
            database_type (str): Type of database (postgresql, mysql, sqlite).
                Defaults to "postgresql".
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - type: "relationship_explanation" or "error"
                - explanation: Human-readable explanation text
                - relationships: List of relationship dictionaries
                - tables_involved: List of table names involved
                - summary: Brief summary string
                - diagram_data: Dictionary with nodes and edges for visualization
                - error: Error message if analysis failed
        """
        # Validate database type
        if database_type.lower() not in [
            "postgresql", "mysql", "sqlite"
        ]:
            return {
                "type": "error",
                "error": f"{ERROR_RELATIONSHIP_NOT_SUPPORTED} Current database: {database_type}"
            }

        self.logger.info(
            f"Analyzing relationships for: {question[:100]}..."
        )

        try:
            # Extract relationships from schema
            relationships = self._extract_relationships(schema)

            # Check if user is asking about specific tables
            table_names = self._extract_table_names(question, schema)

            if len(table_names) == 2:
                # Specific two-table relationship
                return await self._explain_two_table_relationship(
                    table_names[0],
                    table_names[1],
                    relationships,
                    schema
                )
            elif len(table_names) == 1:
                # Relationships involving one specific table
                return await self._explain_table_relationships(
                    table_names[0],
                    schema,
                    relationships,
                    database_type,
                    question
                )
            elif len(table_names) >= 3:
                # Multiple tables mentioned - show filtered relationships
                self.logger.info(
                    f"Multiple tables mentioned ({len(table_names)}): {table_names}"
                )
                return await self._explain_all_relationships(
                    schema,
                    relationships,
                    database_type,
                    question
                )
            else:
                # No specific tables, show all relationships
                return await self._explain_all_relationships(
                    schema,
                    relationships,
                    database_type,
                    question
                )

        except Exception as e:
            self.logger.error(
                ERROR_RELATIONSHIP_ANALYSIS_FAILED.format(error=e), exc_info=True
            )
            return {
                "type": "error",
                "error": f"{ERROR_FAILED_TO_ANALYZE_RELATIONSHIPS}: {str(e)}"
            }

    def _process_fk_column(
            self,
            table_name: str,
            column: Dict,
            schema: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Process a single FK column and create relationship if valid.
        
        Processes a foreign key column to create a relationship dictionary.
        Uses actual FK metadata from schema if available, otherwise falls
        back to inference for backward compatibility.
        
        Args:
            table_name (str): Source table name containing the FK column.
            column (Dict[str, Any]): Column dictionary with FK metadata including column_key,
                column_name, referenced_table, and referenced_column.
            schema (Dict[str, Any]): Complete database schema dictionary.
            
        Returns:
            Optional[Dict[str, Any]]: Relationship dictionary containing:
                - from_table: Source table name
                - from_column: FK column name
                - to_table: Referenced table name
                - to_column: Referenced column name (defaults to PK)
                - relationship_type: "foreign_key"
                - cardinality: "many_to_one"
                - direction: "pk_to_fk"
            Or None if column is not a valid FK or referenced table cannot
            be determined.
        """
        column_key = column.get("column_key", "")
        column_name = column.get("column_name", "")

        if column_key != "FK" and "FK" not in column_key:
            return None

        # Use actual FK metadata if available (new schema format)
        referenced_table = column.get("referenced_table")
        referenced_column = column.get("referenced_column")

        # Fallback to inference for backward compatibility
        if not referenced_table:
            self.logger.debug(
                f"No FK metadata for {table_name}.{column_name}, "
                f"falling back to inference"
            )
            referenced_table = self._infer_referenced_table(column_name, schema)
            if not referenced_table:
                self.logger.warning(
                    f"Could not determine referenced table for "
                    f"{table_name}.{column_name}"
                )
                return None
        else:
            self.logger.debug(
                f"Using FK metadata: {table_name}.{column_name} -> "
                f"{referenced_table}.{referenced_column}"
            )

        # Default to referenced table's primary key when column not provided
        if not referenced_column:
            pk_columns = self._get_primary_key_columns(referenced_table, schema)
            referenced_column = pk_columns[0] if pk_columns else "id"

        return {
            "from_table": table_name,
            "from_column": column_name,
            "to_table": referenced_table,
            "to_column": referenced_column,
            "relationship_type": "foreign_key",
            "cardinality": "many_to_one",
            "direction": "pk_to_fk"
        }

    def _extract_relationships(
            self,
            schema: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Extract foreign key relationships from schema.
        
        Extracts all foreign key relationships from the database schema by
        iterating through all tables and their columns, identifying FK columns,
        and creating relationship dictionaries.
        
        Args:
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key with
                table information. Each table can have columns as a list or
                dict format.
            
        Returns:
            List[Dict[str, Any]]: List of relationship dictionaries, each containing:
                - from_table: Table with FK column
                - from_column: FK column name
                - to_table: Referenced table
                - to_column: Referenced column
                - relationship_type: "foreign_key"
                - cardinality: "many_to_one"
                - direction: "pk_to_fk"
        """
        relationships = []

        if "tables" not in schema:
            return relationships

        for table_name, table_info in schema["tables"].items():
            # Handle different schema formats
            columns = table_info if isinstance(table_info, list) else table_info.get("columns", [])

            if isinstance(columns, dict):
                columns = list(columns.values())

            for column in columns:
                if not isinstance(column, dict):
                    continue

                # Process FK column (extracted to reduce complexity)
                relationship = self._process_fk_column(table_name, column, schema)
                if relationship:
                    relationships.append(relationship)

        return relationships

    def _infer_referenced_table(
            self,
            column_name: str,
            schema: Dict[str, Any]
    ) -> Optional[str]:
        """Infer referenced table from FK column name.
        
        Infers the referenced table name from a foreign key column name using
        common naming patterns. Handles case-insensitive matching and supports
        self-referencing FKs (e.g., manager_id → Employees).
        
        Args:
            column_name (str): FK column name (e.g., "user_id", "department_id",
                "manager_id").
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            
        Returns:
            Optional[str]: Referenced table name if found (preserving original case), None
            if no matching table found.
        """
        # Get all table names from schema
        available_tables = list(schema.get("tables", {}).keys())

        # Create lowercase mapping for case-insensitive matching
        table_name_map = {table.lower(): table for table in available_tables}

        # Special handling for common self-referencing patterns
        # manager_id → Employees, parent_id → Categories, supervisor_id → Employees
        self_ref_patterns = {
            "manager": "employee",
            "supervisor": "employee",
            "parent": None,  # Will use context from same table
        }

        # Common patterns: user_id -> users, order_id -> orders
        patterns = [
            r"(\w+)_id$",  # table_id (e.g., department_id)
            r"(\w+)_fk$",  # table_fk
            r"(\w+)id$",  # tableid (no underscore)
        ]

        for pattern in patterns:
            match = re.search(pattern, column_name.lower())
            if match:
                potential_table = match.group(1)

                # Check if it's a self-referencing pattern
                if potential_table in self_ref_patterns:
                    mapped_table = self_ref_patterns[potential_table]
                    if mapped_table:
                        potential_table = mapped_table

                # Try singular -> plural conversion with various capitalizations
                table_variants = [
                    potential_table,  # employee
                    potential_table + "s",  # employees
                    potential_table + "es",  # addresses
                    potential_table.capitalize(),  # Employee
                    potential_table.capitalize() + "s",  # Employees
                ]

                # Check if any variant exists in schema (case-insensitive)
                for variant in table_variants:
                    variant_lower = variant.lower()
                    if variant_lower in table_name_map:
                        # Return the actual table name from schema (preserving case)
                        return table_name_map[variant_lower]

        return None

    def _get_primary_key_columns(
            self,
            table_name: str,
            schema: Dict[str, Any]
    ) -> List[str]:
        """Retrieve primary key columns for a table from the schema.

        Extracts all primary key column names from a table's schema information.

        Args:
            table_name (str): Name of the table to inspect.
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.

        Returns:
            List[str]: List of primary key column names. Returns empty list if table not
            found or no PK columns exist.
        """
        tables = schema.get("tables", {})
        table_info = tables.get(table_name)

        if not table_info:
            return []

        columns = table_info if isinstance(table_info, list) else table_info.get("columns", [])

        if isinstance(columns, dict):
            columns = list(columns.values())

        pk_columns = []
        for column in columns:
            if not isinstance(column, dict):
                continue

            column_key = column.get("column_key", "")
            if column_key == "PK" or "PK" in column_key:
                column_name = column.get("column_name")
                if column_name:
                    pk_columns.append(column_name)

        return pk_columns

    def _get_table_synonyms(self) -> Dict[str, str]:
        """Get mapping of common synonyms/concepts to table names.
        
        Provides a mapping of common synonyms or alternative terms to actual
        table names to improve table name extraction from user questions.
        
        Returns:
            Dictionary mapping synonym strings to table name strings.
            Example: {"revenue": "billing", "doctor": "doctors"}
        """
        return {
            "revenue": "billing",
            "bill": "billing",
            "bills": "billing",
            "payment": "billing",
            "payments": "billing",
            "invoice": "billing",
            "invoices": "billing",
            "doctor": "doctors",
            "physician": "doctors",
            "physicians": "doctors",
            "patient": "patients",
            "appointment": "appointments",
            "treatment": "treatments",
            "department": "departments",
            "dept": "departments"
        }

    def _extract_table_names(
            self,
            question: str,
            schema: Dict[str, Any]
    ) -> List[str]:
        """Extract table names mentioned in question, preserving order.
        
        Extracts table names from the user's question using word boundary
        matching to avoid partial matches. Handles synonyms and preserves
        the order tables appear in the question.
        
        Args:
            question (str): User's natural language question.
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            
        Returns:
            List[str]: List of table names found in the question, in the order they
            appear. Uses fuzzy matching if exact matches not found.
        """
        question_lower = question.lower()
        available_tables = list(schema.get("tables", {}).keys())
        synonyms = self._get_table_synonyms()

        # Replace synonyms in question for matching
        question_with_synonyms = question_lower
        for synonym, table_name in synonyms.items():
            if table_name in available_tables:
                # Replace synonym with table name for matching
                pattern = r'\b' + re.escape(synonym) + r'\b'
                question_with_synonyms = re.sub(
                    pattern,
                    table_name.lower(),
                    question_with_synonyms
                )

        # Find position of each table in the question using word boundaries
        table_positions: List[Tuple[int, str]] = []
        matched_tables: Set[str] = set()

        for table_name in available_tables:
            lower_name = table_name.lower()
            # Use regex with word boundaries to match whole words only
            # This prevents "employee" from matching "EmployeeProjects"
            pattern = r'\b' + re.escape(lower_name) + r'\b'
            match = re.search(pattern, question_with_synonyms)

            if match:
                position = match.start()
                table_positions.append((position, table_name))
                matched_tables.add(table_name)
                continue

            # Try singular/plural variations
            if not table_name.endswith('s'):
                continue

            table_singular = table_name.rstrip('s').lower()
            if not table_singular or table_singular == lower_name:
                continue

            pattern_singular = r'\b' + re.escape(table_singular) + r'\b'
            match_singular = re.search(pattern_singular, question_with_synonyms)

            if match_singular:
                position = match_singular.start()
                table_positions.append((position, table_name))
                matched_tables.add(table_name)

        connectors = [" and ", " between ", ",", " vs ", " versus "]
        has_multi_table_indicator = any(
            connector in question_lower for connector in connectors
        )

        if (len(table_positions) < 2 and has_multi_table_indicator) or not table_positions:
            tokens = re.findall(r'\b[a-z0-9_]+\b', question_lower)
            for table_name in available_tables:
                if table_name in matched_tables:
                    continue

                close_matches = get_close_matches(
                    table_name.lower(),
                    tokens,
                    n=1,
                    cutoff=0.85
                )

                if not close_matches:
                    continue

                token = close_matches[0]
                position = question_lower.find(token)
                if position == -1:
                    continue

                table_positions.append((position, table_name))
                matched_tables.add(table_name)

        # Sort by position in question to preserve order
        table_positions.sort(key=lambda x: x[0])
        table_names = [name for pos, name in table_positions]

        self.logger.info(
            f"Extracted tables in question order: {table_names}"
        )

        return table_names

    def _find_relationship_path(
            self,
            table1: str,
            table2: str,
            relationships: List[Dict[str, Any]],
            max_depth: int = 5
    ) -> Optional[List[Dict[str, Any]]]:
        """Find a path of relationships between two tables using BFS.
        
        Finds the shortest path of relationships between two tables using
        breadth-first search. This is a generic solution that works for any
        database schema by building a bidirectional graph of relationships.
        
        Args:
            table1 (str): Starting table name.
            table2 (str): Target table name.
            relationships (List[Dict[str, Any]]): List of all relationship dictionaries in the database.
            max_depth (int): Maximum path depth to search (default: 5). Prevents
                infinite loops in complex schemas.
            
        Returns:
            Optional[List[Dict[str, Any]]]: List of relationship dictionaries forming the path from table1 to
            table2, or None if no path found within max_depth.
        """
        if table1 == table2:
            return []

        # Build adjacency list (bidirectional graph)
        graph: Dict[str, List[Dict[str, Any]]] = {}
        for rel in relationships:
            from_table = rel["from_table"]
            to_table = rel["to_table"]

            # Add forward edge
            if from_table not in graph:
                graph[from_table] = []
            graph[from_table].append(rel)

            # Add reverse edge (for bidirectional traversal)
            if to_table not in graph:
                graph[to_table] = []
            # Create reverse relationship for path finding
            # When reversing: PK table → FK table becomes FK table → PK table
            reverse_rel = rel.copy()
            reverse_rel["from_table"] = to_table  # PK table becomes source
            reverse_rel["to_table"] = from_table  # FK table becomes target
            # Swap columns: PK column becomes FK column in reverse, and vice versa
            reverse_rel["from_column"] = rel.get("to_column", "id")  # PK column
            reverse_rel["to_column"] = rel["from_column"]  # FK column
            graph[to_table].append(reverse_rel)

        # BFS to find shortest path
        queue = deque([(table1, [])])
        visited = {table1}

        while queue:
            current_table, path = queue.popleft()

            # Check depth limit
            if len(path) >= max_depth:
                continue

            # Explore neighbors
            for rel in graph.get(current_table, []):
                next_table = rel["to_table"]

                if next_table == table2:
                    # Found path! Return the relationships
                    full_path = path + [rel]
                    # Filter out reverse relationships (keep only original direction)
                    original_path = []
                    for p_rel in full_path:
                        # Find original relationship (check both directions)
                        found = False
                        for orig_rel in relationships:
                            # Check forward direction (exact match)
                            if (orig_rel["from_table"] == p_rel["from_table"] and
                                    orig_rel["to_table"] == p_rel["to_table"] and
                                    orig_rel["from_column"] == p_rel.get("from_column")):
                                original_path.append(orig_rel)
                                found = True
                                break
                            # Check reverse direction (if path used reverse relationship)
                            # Original: FK_table → PK_table, Reverse: PK_table → FK_table
                            elif (orig_rel["from_table"] == p_rel["to_table"] and
                                  orig_rel["to_table"] == p_rel["from_table"]):
                                # This is a reverse relationship, use original
                                # Verify columns match (swapped)
                                if (orig_rel["from_column"] == p_rel.get("to_column") and
                                        orig_rel["to_column"] == p_rel.get("from_column")):
                                    original_path.append(orig_rel)
                                    found = True
                                    break
                        if not found:
                            # If no match found, use the path relationship as-is
                            original_path.append(p_rel)
                    return original_path if original_path else full_path

                if next_table not in visited:
                    visited.add(next_table)
                    queue.append((next_table, path + [rel]))

        return None

    def _reorder_path_relationships(
            self,
            table1: str,
            table2: str,
            path: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Reorder relationships to match sequential path from table1 to table2.
        
        Reorders a list of relationships to form a sequential path from
        table1 to table2 by following the chain of relationships.
        
        Args:
            table1 (str): Starting table name.
            table2 (str): Ending table name.
            path (List[Dict[str, Any]]): List of relationship dictionaries that may be in any order.
            
        Returns:
            List[Dict[str, Any]]: List of relationships in sequential order from table1 to table2.
            Returns original path if reordering fails.
        """
        if not path:
            return path

        # Build ordered path by following the chain
        ordered_path = []
        current_table = table1
        remaining_rels = path.copy()

        while remaining_rels and current_table != table2:
            found = False
            for i, rel in enumerate(remaining_rels):
                # Check forward direction
                if rel["from_table"] == current_table:
                    ordered_path.append(rel)
                    current_table = rel["to_table"]
                    remaining_rels.pop(i)
                    found = True
                    break
                # Check reverse direction
                elif rel["to_table"] == current_table:
                    ordered_path.append(rel)
                    current_table = rel["from_table"]
                    remaining_rels.pop(i)
                    found = True
                    break

            if not found:
                # If we can't find next step, break
                break

        # If we couldn't order all relationships, return original
        if len(ordered_path) != len(path):
            self.logger.warning(
                f"Could not fully reorder path relationships. "
                f"Ordered {len(ordered_path)}/{len(path)}"
            )
            return path

        return ordered_path

    def _find_indirect_relationships(
            self,
            table1: str,
            table2: str,
            relationships: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], str]:
        """Find indirect relationships between two tables.
        
        Detects indirect relationships between two tables that don't have
        a direct foreign key connection. Supports multiple patterns including
        junction tables, common references, and chain paths.
        
        Args:
            table1 (str): First table name.
            table2 (str): Second table name.
            relationships (List[Dict[str, Any]]): List of all relationship dictionaries in the database.
            
        Returns:
            Tuple[List[Dict[str, Any]], str]: Tuple containing:
                - List of relationship dictionaries forming the indirect
                    connection
                - Pattern type string: "junction" (many-to-many), "common_reference"
                    (shared parent), "chain_path" (through intermediates), or "none"
        """
        indirect_rels = []

        # PATTERN 1: Junction table pattern (many-to-many)
        # Find tables that reference BOTH table1 AND table2
        tables_referencing_table1 = set()
        for rel in relationships:
            if rel["to_table"] == table1:
                tables_referencing_table1.add(rel["from_table"])

        tables_referencing_table2 = set()
        for rel in relationships:
            if rel["to_table"] == table2:
                tables_referencing_table2.add(rel["from_table"])

        junction_tables = tables_referencing_table1.intersection(
            tables_referencing_table2
        )

        if junction_tables:
            self.logger.info(
                f"Found junction tables between {table1} and {table2}: "
                f"{junction_tables}"
            )
            for junction_table in junction_tables:
                for rel in relationships:
                    if (rel["from_table"] == junction_table and
                            rel["to_table"] in [table1, table2]):
                        indirect_rels.append(rel)
            return (indirect_rels, "junction")

        # PATTERN 2: Common reference pattern
        # Find tables that BOTH table1 AND table2 reference
        tables_referenced_by_table1 = set()
        for rel in relationships:
            if rel["from_table"] == table1:
                tables_referenced_by_table1.add(rel["to_table"])

        tables_referenced_by_table2 = set()
        for rel in relationships:
            if rel["from_table"] == table2:
                tables_referenced_by_table2.add(rel["to_table"])

        common_referenced_tables = tables_referenced_by_table1.intersection(
            tables_referenced_by_table2
        )

        if common_referenced_tables:
            self.logger.info(
                f"Found common referenced tables between {table1} and {table2}: "
                f"{common_referenced_tables}"
            )
            for common_table in common_referenced_tables:
                for rel in relationships:
                    if (rel["from_table"] in [table1, table2] and
                            rel["to_table"] == common_table):
                        indirect_rels.append(rel)
            return (indirect_rels, "common_reference")

        # PATTERN 3: Chain path pattern (generic solution)
        # Find path through intermediate tables using BFS
        path = self._find_relationship_path(table1, table2, relationships)
        if path:
            # Reorder relationships to match traversal path from table1 to table2
            ordered_path = self._reorder_path_relationships(table1, table2, path)
            path_str = " → ".join([r['from_table'] for r in ordered_path] + [table2])
            self.logger.info(
                f"Found chain path between {table1} and {table2}: {path_str}"
            )
            return (ordered_path, "chain_path")

        if indirect_rels:
            self.logger.info(
                f"Found {len(indirect_rels)} indirect relationship(s) "
                f"between {table1} and {table2}"
            )

        return (indirect_rels, "none")

    async def _explain_two_table_relationship(
            self,
            table1: str,
            table2: str,
            relationships: List[Dict[str, Any]],
            schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Explain relationship between two specific tables.
        
        Detects both direct and indirect relationships (many-to-many through
        junction tables, common references, or chain paths). Adjusts relationship
        perspective based on user's question order and generates explanations
        accordingly.
        
        Args:
            table1 (str): First table name (user asked about this first).
            table2 (str): Second table name.
            relationships (List[Dict[str, Any]]): List of all relationship dictionaries in the database.
            schema (Dict[str, Any]): Database schema dictionary for diagram generation.
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - type: "relationship_explanation"
                - explanation: Human-readable explanation text
                - relationships: List of relevant relationship dictionaries
                - tables_involved: List of table names involved
                - summary: Brief summary string
                - diagram_data: Dictionary with nodes and edges for visualization
        """
        # Find direct relationship between these two tables
        relevant_rels = [
            rel for rel in relationships
            if (rel["from_table"] == table1 and rel["to_table"] == table2)
               or (rel["from_table"] == table2 and rel["to_table"] == table1)
        ]

        # If no direct relationship, check for indirect relationships
        if not relevant_rels:
            self.logger.info(
                f"No direct relationship found between {table1} and {table2}, "
                f"checking for indirect relationships..."
            )
            relevant_rels, pattern_type = self._find_indirect_relationships(
                table1, table2, relationships
            )

            # If we found indirect relationships, generate explanation based on pattern
            if relevant_rels:
                if pattern_type == "chain_path":
                    # Chain path pattern (generic solution for any database)
                    explanation = self._generate_chain_relationship_explanation(
                        table1, table2, relevant_rels
                    )
                    path_tables = [table1] + [rel["to_table"] for rel in relevant_rels]
                    intermediate_tables = path_tables[1:-1] if len(path_tables) > 2 else []
                    if intermediate_tables:
                        summary = (
                            f"Relationship between {table1} and {table2} "
                            f"(indirect through: {' → '.join(intermediate_tables)})"
                        )
                    else:
                        summary = f"Relationship between {table1} and {table2}"
                elif pattern_type == "junction":
                    # True many-to-many through junction table
                    explanation = self._generate_many_to_many_explanation(
                        table1, table2, relevant_rels
                    )
                    summary = (
                        f"Relationship between {table1} and {table2} "
                        f"(many-to-many through junction table)"
                    )
                elif pattern_type == "common_reference":
                    # Common reference pattern (indirect through shared parent)
                    common_table = None
                    for rel in relevant_rels:
                        if rel["from_table"] in [table1, table2]:
                            common_table = rel["to_table"]
                            break
                    if common_table:
                        explanation = self._generate_common_reference_explanation(
                            table1, table2, common_table, relevant_rels
                        )
                        summary = (
                            f"Relationship between {table1} and {table2} "
                            f"(indirect through {common_table})"
                        )
                    else:
                        explanation = self._generate_chain_relationship_explanation(
                            table1, table2, relevant_rels
                        )
                        summary = f"Relationship between {table1} and {table2}"
                else:
                    # Default to chain explanation for any indirect relationship
                    explanation = self._generate_chain_relationship_explanation(
                        table1, table2, relevant_rels
                    )
                    summary = f"Relationship between {table1} and {table2}"

                # Get all tables involved
                tables_involved = {table1, table2}
                for rel in relevant_rels:
                    tables_involved.add(rel["from_table"])
                    tables_involved.add(rel["to_table"])

                # Generate diagram data
                diagram_data = self._generate_diagram_data(
                    relevant_rels,
                    schema,
                    list(tables_involved)
                )

                return {
                    "type": "relationship_explanation",
                    "explanation": explanation,
                    "relationships": relevant_rels,
                    "tables_involved": list(tables_involved),
                    "summary": summary,
                    "diagram_data": diagram_data
                }
            else:
                # No indirect relationship found
                explanation = self._generate_fallback_explanation(
                    [], table1, table2
                )
                summary = f"Relationship between {table1} and {table2}"

                # Generate diagram data with just the two tables
                diagram_data = self._generate_diagram_data(
                    [],
                    schema,
                    [table1, table2]
                )

                return {
                    "type": "relationship_explanation",
                    "explanation": explanation,
                    "relationships": [],
                    "tables_involved": [table1, table2],
                    "summary": summary,
                    "diagram_data": diagram_data
                }

        # Adjust relationship direction based on user's question order
        # If FK goes table2 → table1, but user asked "table1 and table2",
        # we need to flip the perspective
        adjusted_rels = []
        for rel in relevant_rels:
            if rel["from_table"] == table1 and rel["to_table"] == table2:
                # FK direction matches question order: table1 → table2
                adjusted_rel = rel.copy()
                adjusted_rel["cardinality"] = "many_to_one"
                adjusted_rel["perspective"] = f"Many {table1} belong to one {table2}"
                adjusted_rels.append(adjusted_rel)
            elif rel["from_table"] == table2 and rel["to_table"] == table1:
                # FK direction is opposite: table2 → table1
                # So from table1's perspective, it's one-to-many
                adjusted_rel = rel.copy()
                adjusted_rel["cardinality"] = "one_to_many"
                adjusted_rel["perspective"] = f"One {table1} has many {table2}"
                # Flip the direction for display
                adjusted_rel["display_from"] = table1
                adjusted_rel["display_to"] = table2
                adjusted_rels.append(adjusted_rel)

        relevant_rels = adjusted_rels if adjusted_rels else relevant_rels

        # Use deterministic template-based explanation for correct perspective
        if relevant_rels:
            explanation = self._generate_perspective_correct_explanation(
                table1, table2, relevant_rels[0]
            )
        else:
            explanation = self._generate_fallback_explanation(
                relevant_rels, table1, table2
            )

        # Generate diagram data
        diagram_data = self._generate_diagram_data(
            relevant_rels,
            schema,
            [table1, table2]
        )

        return {
            "type": "relationship_explanation",
            "explanation": explanation,
            "relationships": relevant_rels,
            "tables_involved": [table1, table2],
            "summary": (
                f"Relationship between {table1} and {table2}"
            ),
            "diagram_data": diagram_data
        }

    async def _explain_table_relationships(
            self,
            table_name: str,
            schema: Dict[str, Any],
            relationships: List[Dict[str, Any]],
            database_type: str,
            question: str
    ) -> Dict[str, Any]:
        """Explain relationships involving one specific table.
        
        Finds all relationships where the specified table is either the source
        or target, then generates an LLM-based explanation of those relationships.
        
        Args:
            table_name (str): Name of the table to analyze relationships for.
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            relationships (List[Dict[str, Any]]): List of all relationship dictionaries in the database.
            database_type (str): Type of database (postgresql, mysql, sqlite).
            question (str): Original user question for context.
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - type: "relationship_explanation"
                - explanation: Human-readable explanation text from LLM
                - relationships: List of relationships involving the table
                - tables_involved: List of all tables involved (including the
                    specified table and its related tables)
                - summary: Brief summary string
                - diagram_data: Dictionary with nodes and edges for visualization
        """
        # Find relationships involving this table
        relevant_rels = [
            rel for rel in relationships
            if rel["from_table"] == table_name or rel["to_table"] == table_name
        ]
        tables_involved = {table_name}
        for rel in relevant_rels:
            tables_involved.add(rel["from_table"])
            tables_involved.add(rel["to_table"])

        # Get LLM explanation
        system_prompt = self.template_manager.get_template(
            "relationship_explanation_sql", "system_prompt"
        )
        user_prompt_template = self.template_manager.get_template(
            "relationship_explanation_sql", "user_prompt"
        )

        if system_prompt and user_prompt_template:
            formatted_schema = self._format_schema_for_prompt(schema)

            system_prompt = system_prompt.format(
                database_type=database_type,
                schema=formatted_schema
            )

            user_prompt = user_prompt_template.format(question=question)

            # Use explain_query method which exists in the base class
            # The method returns a dict, we need just the explanation text
            combined_prompt = f"{system_prompt}\n\nUser Question: {user_prompt}"
            result = await self.nlp_service.explain_query(
                sql_query=combined_prompt,
                schema=schema,
                database_type=database_type
            )
            # Extract explanation text from result
            explanation = result if isinstance(result, str) else result.get("explanation", str(result))
        else:
            explanation = self._generate_fallback_explanation(
                relevant_rels, None, None
            )

        return {
            "type": "relationship_explanation",
            "explanation": explanation,
            "relationships": relevant_rels,
            "tables_involved": list(tables_involved),
            "summary": f"Relationships involving {table_name}",
            "diagram_data": self._generate_diagram_data(
                relevant_rels,
                schema,
                list(tables_involved)
            )
        }

    async def _explain_all_relationships(
            self,
            schema: Dict[str, Any],
            relationships: List[Dict[str, Any]],
            database_type: str,
            question: str
    ) -> Dict[str, Any]:
        """Explain all relationships in database or specific table relationships.
        
        Handles both direct and indirect relationships for multi-table queries.
        If specific tables are mentioned in the question, filters relationships
        to show only those involving the mentioned tables. Otherwise, returns
        all relationships in the database.
        
        Args:
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            relationships (List[Dict[str, Any]]): List of all relationship dictionaries in the database.
            database_type (str): Type of database (postgresql, mysql, sqlite).
            question (str): Original user question for context and table extraction.
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - type: "relationship_explanation"
                - explanation: Human-readable explanation text from LLM
                - relationships: List of relationship dictionaries (filtered if
                    specific tables mentioned)
                - tables_involved: List of all table names involved
                - summary: Brief summary string with relationship count
                - diagram_data: Dictionary with nodes and edges for visualization
        """
        # Check if specific tables were mentioned
        mentioned_tables = self._extract_table_names(question, schema)

        self.logger.info(
            f"_explain_all_relationships called with {len(mentioned_tables)} "
            f"mentioned tables: {mentioned_tables}, total relationships: {len(relationships)}"
        )

        # If specific tables mentioned (2+), filter relationships intelligently
        if len(mentioned_tables) >= 2:
            self.logger.info(
                f"Filtering relationships for specific tables: {mentioned_tables}"
            )

            # Step 1: Find direct relationships (both tables in mentioned list)
            direct_relationships = [
                rel for rel in relationships
                if rel["from_table"] in mentioned_tables and rel["to_table"] in mentioned_tables
            ]

            self.logger.info(
                f"Direct relationships (both tables in list): {len(direct_relationships)}"
            )

            # Step 2: Find indirect relationships (touching mentioned tables)
            # This includes relationships that connect mentioned tables through intermediaries
            touching_relationships = [
                rel for rel in relationships
                if rel["from_table"] in mentioned_tables or rel["to_table"] in mentioned_tables
            ]

            self.logger.info(
                f"Touching relationships (at least one table in list): {len(touching_relationships)}"
            )

            # Step 3: Determine which relationships to show
            if direct_relationships:
                # If we have direct relationships, show both direct AND touching
                # This allows explaining chains like: A→B (direct) + B→C (direct) = A→C (indirect)
                relationships = touching_relationships
                self.logger.info(
                    f"Using ALL touching relationships to show direct + indirect connections"
                )
            elif touching_relationships:
                # No direct relationships, but we have connections through intermediaries
                relationships = touching_relationships
                self.logger.info(
                    f"No direct relationships found, showing connections through intermediate tables"
                )
            else:
                # No relationships at all involving mentioned tables
                relationships = []
                self.logger.info(
                    f"No relationships found involving mentioned tables"
                )

            self.logger.info(
                f"Final filtered count: {len(relationships)} relationships will be returned"
            )
        else:
            self.logger.info(
                f"No filtering applied (mentioned_tables < 2), returning all {len(relationships)} relationships"
            )

        # Get LLM explanation
        system_prompt = self.template_manager.get_template(
            "all_relationships_overview", "system_prompt"
        )
        user_prompt_template = self.template_manager.get_template(
            "all_relationships_overview", "user_prompt"
        )

        if system_prompt and user_prompt_template:
            formatted_schema = self._format_schema_for_prompt(schema)
            formatted_rels = self._format_relationships_for_prompt(relationships)
            relationships_list = self._format_relationships_list(relationships)
            full_relationships = self._format_relationships_full(relationships)

            system_prompt = system_prompt.format(
                database_type=database_type,
                schema=formatted_schema,
                relationships=formatted_rels,
                relationships_list=relationships_list,
                full_relationships=full_relationships
            )

            user_prompt = user_prompt_template

            # Use explain_query method which exists in the base class
            # The method returns a dict, we need just the explanation text
            combined_prompt = f"{system_prompt}\n\nUser Request: {user_prompt}"
            result = await self.nlp_service.explain_query(
                sql_query=combined_prompt,
                schema=schema,
                database_type=database_type
            )
            # Extract explanation text from result
            explanation = result if isinstance(result, str) else result.get("explanation", str(result))
        else:
            explanation = self._generate_fallback_explanation(
                relationships, None, None
            )

        # Determine tables involved
        tables_in_relationships = set()
        for rel in relationships:
            tables_in_relationships.add(rel["from_table"])
            tables_in_relationships.add(rel["to_table"])

        # Create summary based on filtering
        if len(mentioned_tables) >= 2:
            summary = (
                f"Relationships involving {', '.join(mentioned_tables)}: "
                f"{len(relationships)} found"
            )
        else:
            summary = f"Overview of all {len(relationships)} relationships"

        # Generate diagram data
        diagram_data = self._generate_diagram_data(
            relationships,
            schema,
            list(tables_in_relationships)
        )

        return {
            "type": "relationship_explanation",
            "explanation": explanation,
            "relationships": relationships,
            "tables_involved": list(tables_in_relationships),
            "summary": summary,
            "diagram_data": diagram_data
        }

    def _format_schema_for_prompt(
            self,
            schema: Dict[str, Any]
    ) -> str:
        """Format schema for LLM prompt.
        
        Converts the database schema dictionary into a formatted string
        suitable for inclusion in LLM prompts. Handles both list and dict
        column formats.
        
        Args:
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            
        Returns:
            str: Formatted string representation of the schema, with each table
            and its columns listed. Returns error message if schema is invalid.
        """
        if not schema or "tables" not in schema:
            return ERROR_NO_SCHEMA_AVAILABLE

        formatted = []
        for table_name, table_info in schema["tables"].items():
            formatted.append(f"\nTable: {table_name}")

            columns = table_info if isinstance(table_info, list) else table_info.get("columns", [])
            if isinstance(columns, dict):
                for col_name, col_info in columns.items():
                    col_type = col_info.get("data_type", "unknown")
                    col_key = col_info.get("column_key", "")
                    formatted.append(
                        f"  - {col_name}: {col_type} {col_key}"
                    )
            elif isinstance(columns, list):
                for col in columns:
                    col_name = col.get("column_name", "unknown")
                    col_type = col.get("data_type", "unknown")
                    col_key = col.get("column_key", "")
                    formatted.append(
                        f"  - {col_name}: {col_type} {col_key}"
                    )

        return "\n".join(formatted)

    def _singularize(self, table_name: str) -> str:
        """Convert table name to singular form (simple heuristic).
        
        Removes trailing 's' from table names to get singular form for use
        in explanations. This is a simple heuristic and may not work for
        all table names.
        
        Args:
            table_name (str): Table name to singularize (e.g., "users", "employees").
            
        Returns:
            str: Singular form of the table name. If table doesn't end with 's',
            returns the original name.
        """
        return table_name[:-1] if table_name.endswith('s') else table_name

    def _build_many_to_one_explanation(
            self, table1: str, table2: str
    ) -> tuple:
        """Build Many-to-One relationship explanation parts.
        
        Creates the components for explaining a many-to-one relationship
        where multiple records in table1 reference one record in table2.
        
        Args:
            table1 (str): Table with the foreign key (many side).
            table2 (str): Table with the primary key (one side).
            
        Returns:
            tuple: Tuple containing:
                - Relationship type string: "Many-to-One"
                - Meaning string: Explanation of the relationship
                - Example string: Example use case
                - Enables list: List of things this relationship enables
        """
        sing1 = self._singularize(table1)
        sing2 = self._singularize(table2)

        meaning = f"Each {sing1} belongs to one {sing2}."
        example = f"Multiple {table1} can reference the same {sing2}."
        enables = [
            f"Find which {sing2} each {sing1} belongs to",
            f"Group {table1} by their {sing2}"
        ]
        return "Many-to-One", meaning, example, enables

    def _build_one_to_many_explanation(
            self, table1: str, table2: str
    ) -> tuple:
        """Build One-to-Many relationship explanation parts.
        
        Creates the components for explaining a one-to-many relationship
        where one record in table1 can have multiple related records in table2.
        
        Args:
            table1 (str): Table with the primary key (one side).
            table2 (str): Table with the foreign key (many side).
            
        Returns:
            tuple: Tuple containing:
                - Relationship type string: "One-to-Many"
                - Meaning string: Explanation of the relationship
                - Example string: Example use case
                - Enables list: List of things this relationship enables
        """
        sing1 = self._singularize(table1)

        meaning = f"Each {sing1} can have multiple {table2}."
        example = f"One {sing1} can be associated with many {table2}."
        enables = [
            f"Get all {table2} for a specific {sing1}",
            f"Count how many {table2} each {sing1} has"
        ]
        return "One-to-Many", meaning, example, enables

    def _generate_many_to_many_explanation(
            self,
            table1: str,
            table2: str,
            relationships: List[Dict[str, Any]]
    ) -> str:
        """Generate explanation for many-to-many relationship through junction table.
        
        Creates a formatted explanation for a many-to-many relationship that
        is implemented through a junction table. Identifies the junction table
        and explains how the relationship works.
        
        Args:
            table1 (str): First table name in the many-to-many relationship.
            table2 (str): Second table name in the many-to-many relationship.
            relationships (List[Dict[str, Any]]): List of relationship dictionaries forming the
                many-to-many connection (both relationships through junction).
            
        Returns:
            str: Formatted explanation string with connection path, meaning, examples,
            and query strategies.
        """
        # Find the junction table (the table that references both)
        junction_tables = set()
        for rel in relationships:
            if rel["to_table"] in [table1, table2]:
                junction_tables.add(rel["from_table"])

        junction_table = list(junction_tables)[0] if junction_tables else "junction"

        sing1 = self._singularize(table1)
        sing2 = self._singularize(table2)

        # Build the explanation
        explanation = f"""🔗 {table1} ↔ {table2}: Many-to-Many (through {junction_table})

Connection Path:
• {table1} ← {junction_table}.{table1[:-1]}_id (or similar FK)
• {table2} ← {junction_table}.{table2[:-1]}_id (or similar FK)

📌 Meaning: {table1} and {table2} have a many-to-many relationship.
• Each {sing1} can be associated with multiple {table2}
• Each {sing2} can be associated with multiple {table1}
• The {junction_table} table acts as a bridge/junction table

💡 Example: 
• A {sing1} can be linked to many {table2}
• A {sing2} can be linked to many {table1}
• The {junction_table} table records each connection

⚡ Enables:
• Find all {table2} associated with a specific {sing1}
• Find all {table1} associated with a specific {sing2}
• Track the history of associations through {junction_table}
• Count how many {table2} each {sing1} has
• Analyze patterns of associations"""

        self.logger.info(
            f"Generated many-to-many explanation for {table1} and {table2} "
            f"through {junction_table}"
        )

        return explanation

    def _generate_chain_relationship_explanation(
            self,
            table1: str,
            table2: str,
            path: List[Dict[str, Any]]
    ) -> str:
        """Generate explanation for chain relationship through intermediate tables.
        
        Creates a formatted explanation for an indirect relationship that
        connects two tables through a chain of intermediate tables.
        Pattern: table1 → intermediate1 → intermediate2 → ... → table2
        
        Args:
            table1 (str): First table name (starting point).
            table2 (str): Second table name (ending point).
            path (List[Dict[str, Any]]): List of relationship dictionaries forming the chain path
                from table1 to table2.
            
        Returns:
            str: Formatted explanation string with connection path, detailed steps,
            meaning, examples, enables, and query strategy with JOIN clauses.
            Returns error message if path is empty.
        """
        if not path:
            return ERROR_NO_RELATIONSHIP_PATH_FOUND.format(table1=table1, table2=table2)

        # Build the path description by following the chain from table1 to table2
        path_tables = [table1]
        path_connections = []
        current_table = table1
        remaining_rels = path.copy()

        # Build path by following relationships sequentially
        while remaining_rels and current_table != table2:
            found_next = False
            for i, rel in enumerate(remaining_rels):
                # Check if this relationship connects from current_table
                if rel["from_table"] == current_table:
                    # Forward relationship: current_table (FK) → next_table (PK)
                    next_table = rel["to_table"]
                    path_tables.append(next_table)
                    # Show path direction (from current to next)
                    path_connections.append(
                        f"{current_table}.{rel['from_column']} → "
                        f"{next_table}.{rel.get('to_column', 'id')}"
                    )
                    current_table = next_table
                    remaining_rels.pop(i)
                    found_next = True
                    break
                elif rel["to_table"] == current_table:
                    # Reverse relationship: current_table (PK) ← prev_table (FK)
                    # We need to go from current_table to prev_table
                    next_table = rel["from_table"]
                    path_tables.append(next_table)
                    # Show path direction (from current to next, which is reverse of stored rel)
                    path_connections.append(
                        f"{current_table}.{rel.get('to_column', 'id')} → "
                        f"{next_table}.{rel['from_column']}"
                    )
                    current_table = next_table
                    remaining_rels.pop(i)
                    found_next = True
                    break

            if not found_next:
                # If we can't find the next step, break to avoid infinite loop
                break

        # Ensure table2 is at the end
        if path_tables[-1] != table2:
            path_tables.append(table2)

        path_str = " → ".join(path_tables)

        sing1 = self._singularize(table1)

        # Determine relationship type based on path length
        if len(path) == 1:
            rel_type = "Indirect Relationship"
        else:
            rel_type = f"Indirect Relationship (through {len(path) - 1} intermediate table(s))"

        # Build the explanation
        explanation = f"""🔗 {table1} ↔ {table2}: {rel_type}

Connection Path:
{path_str}

Detailed Path:
"""
        for i, conn in enumerate(path_connections, 1):
            explanation += f"• Step {i}: {conn}\n"

        final_alias = f"t{len(path_tables)}"
        intermediate_tables = path_tables[1:-1] if len(path_tables) > 2 else []
        intermediate_str = ', '.join(intermediate_tables) if intermediate_tables else 'none'
        path_example = f"{table1} → {' → '.join(intermediate_tables)} → {table2}" if intermediate_tables else f"{table1} → {table2}"

        explanation += f"""
📌 Meaning: {table1} and {table2} are connected through a chain of relationships.
• The relationship flows through intermediate tables: {intermediate_str}
• Each step in the path represents a foreign key relationship
• This is an indirect relationship that requires joining multiple tables

💡 Example: 
• To find {table2} related to a specific {sing1}, you need to traverse:
  {path_example}
• Each intermediate table acts as a bridge in the relationship chain

⚡ Enables:
• Find all {table2} associated with a specific {sing1}
• Trace the complete relationship path between {table1} and {table2}
• Understand how data flows through the database schema
• Build complex queries that join multiple tables

🔍 Query Strategy:
SELECT {final_alias}.* 
FROM {table1} t1
"""

        # Build JOIN clauses for the path (ordered correctly)
        # Use the path_tables we built above to ensure correct order
        current_alias = "t1"
        current_table = table1
        remaining_rels = path.copy()

        # Follow the path_tables sequence to build JOINs
        for i, next_table in enumerate(path_tables[1:], 1):
            next_alias = f"t{i + 1}"

            # Find the relationship that connects current_table to next_table
            rel_found = None
            for j, rel in enumerate(remaining_rels):
                if (rel["from_table"] == current_table and rel["to_table"] == next_table):
                    # Forward: current_table (FK) → next_table (PK)
                    rel_found = rel
                    remaining_rels.pop(j)
                    break
                elif (rel["from_table"] == next_table and rel["to_table"] == current_table):
                    # Reverse: current_table (PK) ← next_table (FK)
                    rel_found = rel
                    remaining_rels.pop(j)
                    break

            if rel_found:
                if rel_found["from_table"] == current_table:
                    # Forward relationship: FK → PK
                    explanation += (
                        f"JOIN {next_table} {next_alias} ON "
                        f"{current_alias}.{rel_found['from_column']} = "
                        f"{next_alias}.{rel_found.get('to_column', 'id')}\n"
                    )
                else:
                    # Reverse relationship: PK ← FK
                    explanation += (
                        f"JOIN {next_table} {next_alias} ON "
                        f"{current_alias}.{rel_found.get('to_column', 'id')} = "
                        f"{next_alias}.{rel_found['from_column']}\n"
                    )
            else:
                # Fallback if relationship not found
                explanation += (
                    f"JOIN {next_table} {next_alias} ON "
                    f"{current_alias}.{current_table[:-1] if current_table.endswith('s') else current_table}_id = "
                    f"{next_alias}.{current_table[:-1] if current_table.endswith('s') else current_table}_id\n"
                )

            current_alias = next_alias
            current_table = next_table

        # Get primary key column name for table1
        pk_col = f"{table1[:-1]}_id" if table1.endswith('s') else f"{table1}_id"
        explanation += f"WHERE t1.{pk_col} = <specific_{sing1}_id>"

        self.logger.info(
            f"Generated chain relationship explanation for {table1} and {table2} "
            f"through path: {path_str}"
        )

        return explanation

    def _generate_common_reference_explanation(
            self,
            table1: str,
            table2: str,
            common_table: str,
            relationships: List[Dict[str, Any]]
    ) -> str:
        """Generate explanation for indirect relationship through common reference.
        
        Creates a formatted explanation for an indirect relationship where
        two tables are connected through a shared parent table.
        Pattern: common_table → table1 and common_table → table2
        Example: departments → students and departments → courses
        
        Args:
            table1 (str): First table name that references the common table.
            table2 (str): Second table name that references the common table.
            common_table (str): Common referenced table that both table1 and table2
                reference via foreign keys.
            relationships (List[Dict[str, Any]]): List of relationship dictionaries forming the connection.
            
        Returns:
            str: Formatted explanation string with connection path, meaning, examples,
            enables, and query strategy using JOINs through the common table.
        """
        sing1 = self._singularize(table1)
        sing2 = self._singularize(table2)
        sing_common = self._singularize(common_table)

        # Get the actual FK columns
        rel1 = next((r for r in relationships if r["from_table"] == table1), None)
        rel2 = next((r for r in relationships if r["from_table"] == table2), None)

        fk1 = rel1["from_column"] if rel1 else f"{common_table[:-1]}_id"
        fk2 = rel2["from_column"] if rel2 else f"{common_table[:-1]}_id"
        pk_common = rel1["to_column"] if rel1 else "id"

        # Build the explanation
        explanation = f"""🔗 {table1} ↔ {table2}: Indirect Relationship (through {common_table})

Connection Path:
• {common_table}.{pk_common} → {table1}.{fk1}
• {common_table}.{pk_common} → {table2}.{fk2}

📌 Meaning: {table1} and {table2} are connected through a shared {sing_common}.
• Multiple {table1} can belong to the same {sing_common}
• Multiple {table2} can belong to the same {sing_common}
• They share a common {sing_common} but are not directly linked

💡 Example: 
• Students in the same department and courses in that department share a common department
• A {sing1} and {sing2} in the same {sing_common} are related indirectly
• To find connections, query through the {common_table} table

⚡ Enables:
• Find all {table2} in the same {sing_common} as a specific {sing1}
• Find all {table1} in the same {sing_common} as a specific {sing2}
• Group {table1} and {table2} by their shared {sing_common}
• Analyze relationships within each {sing_common}

🔍 Query Strategy:
SELECT * FROM {table1} t1
JOIN {common_table} c ON t1.{fk1} = c.{pk_common}
JOIN {table2} t2 ON t2.{fk2} = c.{pk_common}
WHERE t1.{table1[:-1]}_id = <specific_{sing1}_id>"""

        self.logger.info(
            f"Generated common reference explanation for {table1} and {table2} "
            f"through {common_table}"
        )

        return explanation

    def _generate_perspective_correct_explanation(
            self,
            table1: str,
            table2: str,
            relationship: Dict[str, Any]
    ) -> str:
        """Generate explanation with correct perspective based on table order.
        
        Creates an explanation from table1's perspective, adjusting the
        relationship type (many-to-one or one-to-many) based on which table
        contains the foreign key. This ensures the explanation matches the
        user's question order.
        
        Args:
            table1 (str): First table name (user asked about this first).
            table2 (str): Second table name.
            relationship (Dict[str, Any]): Relationship dictionary containing from_table, to_table,
                from_column, and to_column.
            
        Returns:
            str: Formatted explanation string from table1's perspective, including
            relationship type, connection details, meaning, example, and enables.
        """
        fk_from = relationship["from_table"]
        fk_to = relationship["to_table"]
        fk_column = relationship["from_column"]
        ref_column = relationship["to_column"]

        # Determine perspective and build explanation parts
        if fk_from == table1:
            rel_type, meaning, example, enables = self._build_many_to_one_explanation(table1, table2)
        else:
            rel_type, meaning, example, enables = self._build_one_to_many_explanation(table1, table2)

        # Build explanation (always show table1 first as user asked)
        explanation = f"""🔗 {table1} ↔ {table2}: {rel_type}

Connection: {fk_to}.{ref_column} → {fk_from}.{fk_column} (PK → FK)

📌 Meaning: {meaning}

💡 Example: {example}

⚡ Enables:
- {enables[0]}
- {enables[1]}"""

        self.logger.info(
            f"Generated perspective-correct explanation: {table1} ({rel_type}) {table2}"
        )

        return explanation

    def _format_relationships_for_prompt(
            self,
            relationships: List[Dict[str, Any]]
    ) -> str:
        """Format key relationships for the LLM summary.
        
        Formats relationships into a numbered list format suitable for
        inclusion in LLM prompts, showing table connections and cardinality.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to format.
            
        Returns:
            str: Formatted string with numbered list of relationships, each showing
            table names, cardinality, and column connections. Returns "No
            relationships found." if list is empty.
        """
        if not relationships:
            return "No relationships found."

        formatted = []
        for i, rel in enumerate(relationships, 1):
            formatted.append(
                f"{i}. {rel['from_table']} → {rel['to_table']} "
                f"({rel.get('cardinality', 'relationship')})\n"
                f"   {rel['from_table']}.{rel['from_column']} → "
                f"{rel['to_table']}.{rel.get('to_column', 'id')}"
            )

        return "\n".join(formatted)

    def _format_relationships_list(
            self,
            relationships: List[Dict[str, Any]]
    ) -> str:
        """Format relationship list for quick display.
        
        Formats relationships into a simple list format for quick display,
        showing table connections and column mappings.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to format.
            
        Returns:
            str: Formatted string with list of relationships, each showing table
            names, cardinality, and column connections. Returns "No relationships
            found." if list is empty.
        """
        if not relationships:
            return "No relationships found."

        lines = []
        for rel in relationships:
            lines.append(
                f"{rel['from_table']} → {rel['to_table']} "
                f"({rel.get('cardinality', 'relationship')})\n"
                f"   {rel['from_table']}.{rel['from_column']} → "
                f"{rel['to_table']}.{rel.get('to_column', 'id')}"
            )
        return "\n".join(lines)

    def _format_relationships_full(
            self,
            relationships: List[Dict[str, Any]]
    ) -> str:
        """Format the full list of relationships without truncation.
        
        Formats all relationships into a bulleted list format, showing
        complete relationship information without any truncation.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to format.
            
        Returns:
            str: Formatted string with bulleted list of all relationships, each
            showing column connections and cardinality. Returns "No
            relationships found." if list is empty.
        """
        if not relationships:
            return "No relationships found."

        lines = []
        for rel in relationships:
            lines.append(
                f"- {rel['from_table']}.{rel['from_column']} → "
                f"{rel['to_table']}.{rel.get('to_column', 'id')} "
                f"({rel.get('cardinality', 'relationship')})"
            )
        return "\n".join(lines)

    def _generate_diagram_data(
            self,
            relationships: List[Dict[str, Any]],
            schema: Dict[str, Any],
            tables_involved: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Generate data for visual diagram rendering.
        
        Creates structured data for rendering a visual relationship diagram,
        including nodes (tables) with their columns and edges (relationships).
        Prioritizes displaying columns that are involved in relationships.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to visualize.
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key.
            tables_involved (Optional[List[str]]): Optional list of specific table names to include.
                If None, includes all tables from relationships.
            
        Returns:
            Dict[str, Any]: Dictionary containing:
                - nodes: List of node dictionaries with id, type, position,
                    and data (label, columns, isPrimaryTable, etc.)
                - edges: List of edge dictionaries with id, source, target,
                    sourceHandle, targetHandle, and label
        """
        # Determine which tables to include
        if tables_involved:
            table_names = tables_involved
        else:
            # Get all tables from relationships
            table_names = set()
            for rel in relationships:
                table_names.add(rel["from_table"])
                table_names.add(rel["to_table"])
            table_names = list(table_names)

        # Track connected columns for each table
        pk_connections: Dict[str, Set[str]] = {}
        fk_connections: Dict[str, Set[str]] = {}

        for rel in relationships:
            pk_col = rel.get("to_column", "id")
            fk_col = rel["from_column"]

            pk_table = rel["to_table"]
            fk_table = rel["from_table"]

            pk_connections.setdefault(pk_table, set()).add(pk_col)
            fk_connections.setdefault(fk_table, set()).add(fk_col)

        # Generate nodes (tables)
        nodes = []
        positions = self._calculate_node_positions(relationships, table_names)

        for i, table_name in enumerate(table_names):
            # Get columns for this table
            columns = []
            if table_name in schema.get("tables", {}):
                table_schema = schema["tables"][table_name]
                col_list = table_schema if isinstance(table_schema, list) else table_schema.get("columns", [])

                if isinstance(col_list, list):
                    # Ensure connected PK/FK columns are always displayed
                    connected_columns = pk_connections.get(table_name, set()).union(
                        fk_connections.get(table_name, set())
                    )
                    connected_entries: List[str] = []
                    other_entries: List[str] = []

                    for col in col_list:
                        if not isinstance(col, dict):
                            continue

                        col_name = col.get("column_name", "")
                        col_key = col.get("column_key", "")
                        display_value = self._format_column_display(col_name, col_key)

                        if col_name in connected_columns:
                            connected_entries.append(display_value)
                        else:
                            other_entries.append(display_value)

                    # Prioritize connected columns, then append remaining ones (limit total to 10)
                    max_columns = 10
                    columns = connected_entries[:max_columns]
                    remaining_slots = max_columns - len(columns)
                    if remaining_slots > 0:
                        columns.extend(other_entries[:remaining_slots])

                    # If no columns collected (e.g., empty schema entries), provide fallback
                    if not columns:
                        columns = [f"   (schema not available)"]

            position = positions.get(table_name, {"x": i * 300, "y": 0})

            nodes.append({
                "id": table_name,
                "type": "tableNode",
                "position": position,
                "data": {
                    "label": table_name,
                    "columns": columns if columns else [f"   (schema not available)"],
                    "isPrimaryTable": table_name in (tables_involved or []),
                    "pkConnectedColumns": sorted(pk_connections.get(table_name, set())),
                    "fkConnectedColumns": sorted(fk_connections.get(table_name, set()))
                }
            })

        # Generate edges (relationships)
        edges = []
        for i, rel in enumerate(relationships):
            edge_type = rel.get("cardinality", "many_to_one")

            # Determine edge style based on relationship type
            if edge_type == "many_to_many":
                edge_style = {"strokeDasharray": "5,5"}
            elif edge_type == "one_to_many":
                edge_style = {}
            else:
                edge_style = {}

            # Determine source and target handles for column-level connections
            # Relationship direction: to_table (PK) → from_table (FK) - PK -> FK
            from_col = rel["from_column"]  # FK column
            to_col = rel.get("to_column", "id")  # PK column

            # Edge flows FROM PK table TO FK table (PK -> FK direction)
            # Source: table with PK (where relationship starts)
            # Target: table with FK (where relationship points to)
            edges.append({
                "id": f"edge-{i}",
                "source": rel["to_table"],  # PK table (source - starts connection)
                "target": rel["from_table"],  # FK table (target - receives connection)
                "sourceHandle": f"pk-{to_col}",  # Connect from PK column handle
                "targetHandle": f"fk-{from_col}",  # Connect to FK column handle
                "label": f"{rel['to_table']}.{to_col} → {rel['from_table']}.{from_col}",
                "type": "smoothstep",
                "animated": edge_type == "many_to_many",
                "style": edge_style,
                "data": {
                    "relationshipType": edge_type,
                    "pkTable": rel["to_table"],
                    "fkTable": rel["from_table"],
                    "pkColumn": to_col,
                    "fkColumn": from_col,
                    "direction": "pk_to_fk",
                    "fullPath": f"{rel['to_table']}.{to_col} → {rel['from_table']}.{from_col}",
                    # Legacy keys for backward compatibility
                    "fromTable": rel["from_table"],
                    "toTable": rel["to_table"],
                    "fromColumn": from_col,
                    "toColumn": to_col
                }
            })

        return {
            "nodes": nodes,
            "edges": edges
        }

    @staticmethod
    def _format_column_display(column_name: str, column_key: str) -> str:
        """Format a column for diagram display, including PK/FK markers.

        Formats a column name with appropriate visual markers (🔑 for primary
        keys, 🔗 for foreign keys) for display in diagram nodes.

        Args:
            column_name (str): Name of the column to format.
            column_key (str): Column key metadata indicating type (PK, FK, or empty).

        Returns:
            str: Formatted column label string with appropriate emoji markers.
            Primary keys get 🔑, foreign keys get 🔗, others get spaces.
        """
        if column_key == "PK":
            return f"🔑 {column_name}"
        if column_key == "FK" or "FK" in column_key:
            return f"🔗 {column_name}"
        return f"   {column_name}"

    def _calculate_node_positions(
            self,
            relationships: List[Dict[str, Any]],
            tables: List[str]
    ) -> Dict[str, Dict[str, int]]:
        """Calculate optimal positions for tables in diagram.
        
        Calculates optimal x,y positions for table nodes in a visual diagram
        using a hierarchical layout. PK tables (referenced tables) are placed
        at the top, FK tables (referencing tables) below, creating a top-down
        flow. For small diagrams (≤6 tables), optimizes positions for better
        visual flow.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to analyze.
            tables (List[str]): List of table names to position.
            
        Returns:
            Dict[str, Dict[str, int]]: Dictionary mapping table names to position dictionaries with
            'x' and 'y' keys. Returns empty dict if tables list is empty.
        """
        if not tables:
            return {}

        # Identify PK tables (tables that are referenced by others - to_table)
        # and FK tables (tables that reference others - from_table)
        pk_tables = set()  # Tables that are referenced (have PKs referenced)
        fk_tables = set()  # Tables that reference others (have FKs)

        for rel in relationships:
            pk_tables.add(rel["to_table"])  # Table with PK being referenced
            fk_tables.add(rel["from_table"])  # Table with FK referencing

        # Tables that are both PK and FK (intermediate in chain)
        both_pk_fk = pk_tables.intersection(fk_tables)
        # Pure PK tables (only referenced, never reference others)
        pure_pk = pk_tables - fk_tables
        # Pure FK tables (only reference others, never referenced)
        pure_fk = fk_tables - pk_tables
        # Isolated tables (no relationships)
        isolated = set(tables) - pk_tables - fk_tables

        # Enhanced layout parameters
        spacing_x = 450
        spacing_y = 350
        cols = 3

        positions = {}
        current_y = 0

        # 1. Position pure PK tables at the top (y=0)
        if pure_pk:
            for i, table in enumerate(sorted(pure_pk)):
                col = i % cols
                row = i // cols
                positions[table] = {
                    "x": col * spacing_x,
                    "y": current_y + row * spacing_y
                }
            if pure_pk:
                current_y += ((len(pure_pk) - 1) // cols + 1) * spacing_y

        # 2. Position both PK and FK tables (intermediate in chain) in middle
        if both_pk_fk:
            for i, table in enumerate(sorted(both_pk_fk)):
                col = i % cols
                row = i // cols
                positions[table] = {
                    "x": col * spacing_x,
                    "y": current_y + row * spacing_y
                }
            if both_pk_fk:
                current_y += ((len(both_pk_fk) - 1) // cols + 1) * spacing_y

        # 3. Position pure FK tables below
        if pure_fk:
            for i, table in enumerate(sorted(pure_fk)):
                col = i % cols
                row = i // cols
                positions[table] = {
                    "x": col * spacing_x,
                    "y": current_y + row * spacing_y
                }

        # 4. Position isolated tables at the bottom
        if isolated:
            for i, table in enumerate(sorted(isolated)):
                col = i % cols
                row = i // cols
                positions[table] = {
                    "x": col * spacing_x,
                    "y": current_y + row * spacing_y
                }

        # 5. For small diagrams (≤6 tables), optimize for better visual flow
        if len(tables) <= 6 and relationships:
            self._optimize_positions_for_relationships(
                positions, relationships, tables
            )

        return positions

    def _optimize_positions_for_relationships(
            self,
            positions: Dict[str, Dict[str, int]],
            relationships: List[Dict[str, Any]],
            tables: List[str]
    ) -> None:
        """
        Optimize table positions to place related tables closer together.
        
        Modifies positions dict in-place.
        
        Args:
            positions (Dict[str, Dict[str, int]]): Current positions dictionary
            relationships (List[Dict[str, Any]]): List of relationships
            tables (List[str]): List of table names
            
        Returns:
            None: Modifies positions dictionary in-place
        """
        # Find the most connected table (likely junction table)
        connection_count = {}
        for table in tables:
            count = sum(
                1 for rel in relationships
                if rel["from_table"] == table or rel["to_table"] == table
            )
            connection_count[table] = count

        if not connection_count:
            return

        center_table = max(connection_count.items(), key=lambda x: x[1])[0]

        # Position center table in the middle
        positions[center_table] = {"x": 450, "y": 175}

        # Position connected tables around it in a circle
        connected_tables = []
        for rel in relationships:
            if rel["from_table"] == center_table:
                if rel["to_table"] not in connected_tables:
                    connected_tables.append(rel["to_table"])
            elif rel["to_table"] == center_table:
                if rel["from_table"] not in connected_tables:
                    connected_tables.append(rel["from_table"])

        # Circular positioning around center
        radius = 400
        angle_step = 2 * math.pi / max(len(connected_tables), 1)

        for i, table in enumerate(connected_tables):
            angle = i * angle_step
            positions[table] = {
                "x": int(450 + radius * math.cos(angle)),
                "y": int(175 + radius * math.sin(angle))
            }

    def _generate_fallback_explanation(
            self,
            relationships: List[Dict[str, Any]],
            table1: Optional[str],
            table2: Optional[str]
    ) -> str:
        """Generate fallback explanation if LLM fails.
        
        Creates a simple text-based explanation of relationships when LLM
        explanation is not available. Handles both specific table pairs and
        general relationship lists.
        
        Args:
            relationships (List[Dict[str, Any]]): List of relationship dictionaries to explain.
            table1 (Optional[str]): Optional first table name (for specific pair explanations).
            table2 (Optional[str]): Optional second table name (for specific pair explanations).
            
        Returns:
            str: Formatted explanation string. If no relationships and both tables
            provided, returns message about no relationship found. If no
            relationships at all, returns general message. Otherwise, returns
            numbered list of relationships with their details.
        """
        if not relationships:
            if table1 and table2:
                return ERROR_NO_DIRECT_RELATIONSHIP_FOUND.format(table1=table1, table2=table2)
            else:
                return "No relationships found in the database schema."

        explanation = "📊 Database Relationships:\n\n"
        for i, rel in enumerate(relationships, 1):
            explanation += (
                f"{i}. {rel['to_table']}.{rel['to_column']} → "
                f"{rel['from_table']}.{rel['from_column']}\n"
                f"   Type: {rel['cardinality'].replace('_', '-').title()}\n"
                f"   Meaning: One {rel['to_table']} value links to "
                f"many {rel['from_table']}\n\n"
            )

        return explanation
