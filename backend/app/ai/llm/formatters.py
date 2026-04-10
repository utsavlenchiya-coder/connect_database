"""
Schema Formatters for Database Types

This module provides utility classes for formatting database schemas
for different database types (SQL, Neo4j, Elasticsearch) to be used
in LLM prompts. Extracted from client classes to eliminate duplication.
"""

from typing import Dict, Any, List

from app.apis.query_generation.utils.query_formatters import format_elasticsearch_index_info
from app.core.constants import (
    SCHEMA_HEADER_DATABASE_SCHEMA,
    SCHEMA_HEADER_NODE_LABELS,
    SCHEMA_HEADER_RELATIONSHIP_TYPES,
    ERROR_NO_SCHEMA,
    ERROR_NO_COLUMNS_AVAILABLE,
    ERROR_NO_PROPERTIES_AVAILABLE,
)


class SchemaFormatter:
    """
    Utility class for formatting database schemas for LLM prompts.
    
    This class provides static methods to format schemas from various
    database types (SQL, Neo4j, Elasticsearch) into human-readable
    strings suitable for inclusion in LLM prompts.
    """

    @staticmethod
    def format_schema(database_type: str, schema: Dict[str, Any]) -> str:
        """
        Format database schema based on database type.
        
        Args:
            database_type (str): Type of database (postgresql, neo4j, elasticsearch, etc.)
            schema (Dict[str, Any]): Database schema information
            
        Returns:
            str: Formatted schema string for prompt inclusion
        """
        if database_type == "neo4j":
            return SchemaFormatter.format_neo4j_schema(schema)
        elif database_type == "elasticsearch":
            return SchemaFormatter.format_elasticsearch_schema(schema)
        else:
            # SQL databases (postgresql, mysql, sqlite, etc.)
            return SchemaFormatter.format_sql_schema(schema)

    @staticmethod
    def format_sql_schema(schema: Dict[str, Any]) -> str:
        """
        Format SQL database schema.
        
        Args:
            schema (Dict[str, Any]): Database schema dictionary containing 'tables' key
            
        Returns:
            str: Formatted schema string with table names and their columns
        """
        if 'tables' not in schema:
            return ERROR_NO_SCHEMA

        schema_section = f"{SCHEMA_HEADER_DATABASE_SCHEMA}\n\n"
        for table_name, table_info in schema['tables'].items():
            columns = SchemaFormatter._extract_table_columns(table_info)
            columns_str = ", ".join(columns) if columns else ERROR_NO_COLUMNS_AVAILABLE
            schema_section += f"Table: {table_name}\nColumns: {columns_str}\n\n"

        return schema_section

    @staticmethod
    def format_neo4j_schema(schema: Dict[str, Any]) -> str:
        """
        Format Neo4j graph database schema into a human-readable string representation.
        
        This method takes a Neo4j schema dictionary containing node labels and relationship types,
        formats them separately using helper methods, and combines them into a comprehensive
        schema description. The formatted output includes all node labels with their properties
        and all relationship types with their patterns and descriptions, separated by a blank line.
        
        The output is specifically designed for use in LLM prompts to help the model understand
        the graph database structure when generating Cypher queries.
        
        Args:
            schema (Dict[str, Any]): Neo4j schema dictionary containing 'nodes' and 'relationships' keys:
                - 'nodes' (Dict[str, Any]): Dictionary mapping node label names to their property information
                - 'relationships' (Dict[str, Any]): Dictionary mapping relationship type names to their metadata
            
        Returns:
            str: Formatted schema string with node labels and relationship types, ready for prompt inclusion.
                The format includes headers, structured node information, and relationship details.
        """
        nodes = schema.get("nodes", {})
        relationships = schema.get("relationships", {})

        node_str = SchemaFormatter._format_neo4j_nodes(nodes)
        rel_str = SchemaFormatter._format_neo4j_relationships(relationships)

        return f"{node_str}\n\n{rel_str}"

    @staticmethod
    def _format_neo4j_nodes(nodes: Dict[str, Any]) -> str:
        """
        Format Neo4j node labels and their properties into a structured string.
        
        This method iterates through all node labels in the schema and formats each one
        with its associated properties. Each node label is displayed with a header, and
        its properties are listed with their data types. If a node label has no properties
        or the property information is missing, an appropriate error message is included.
        
        The output format uses markdown-style headers (**label**) and bullet points for
        properties, making it easy for LLMs to parse and understand the graph structure.
        
        Args:
            nodes (Dict[str, Any]): Dictionary mapping node label names to their property information.
                Each value can be a dictionary with a 'columns' key containing property definitions,
                or may be empty/missing if no properties are defined.
            
        Returns:
            str: Formatted string representation starting with a header, followed by each node label
                with its properties listed in a structured format. Returns header with error message
                if nodes dictionary is empty.
        """
        node_str = f"{SCHEMA_HEADER_NODE_LABELS}\n"
        for label_name, label_info in nodes.items():
            node_str += f"\n**{label_name}** (Node Label)\n"

            if isinstance(label_info, dict) and "columns" in label_info:
                columns = label_info["columns"]
                if columns:
                    node_str += "Properties:\n"
                    for col in columns:
                        col_name = col.get("column_name", col.get("name", "unknown"))
                        col_type = col.get("data_type", col.get("type", "unknown"))
                        node_str += f"  - {col_name} ({col_type})\n"
                else:
                    node_str += f"  {ERROR_NO_PROPERTIES_AVAILABLE}\n"
            else:
                node_str += f"  {ERROR_NO_PROPERTIES_AVAILABLE}\n"

        return node_str

    @staticmethod
    def _format_neo4j_relationships(relationships: Dict[str, Any]) -> str:
        """
        Format Neo4j relationship types and their metadata into a structured string.
        
        This method processes relationship type information from the Neo4j schema and formats
        it with enhanced details including Cypher patterns, descriptions, and directional information.
        The method handles multiple formats of relationship metadata:
        - Enhanced format: Includes pattern, description, and directional information (source → target)
        - Basic format: Includes only description
        - Minimal format: Includes placeholder message when no metadata is available
        
        The formatted output helps LLMs understand how nodes connect in the graph database,
        which is crucial for generating accurate Cypher queries with proper relationship traversal.
        
        Args:
            relationships (Dict[str, Any]): Dictionary mapping relationship type names to their metadata.
                Each relationship can contain:
                - 'pattern': Cypher pattern representation of the relationship
                - 'description': Human-readable description of the relationship
                - 'source_label': Node label where the relationship originates
                - 'target_label': Node label where the relationship points
            
        Returns:
            str: Formatted string representation starting with a header, followed by each relationship
                type with its pattern, description, and directional information (when available).
                Returns header with error message if relationships dictionary is empty.
        """
        rel_str = f"{SCHEMA_HEADER_RELATIONSHIP_TYPES}\n"
        for rel_name, rel_info in relationships.items():
            rel_str += f"\n**{rel_name}** (Relationship Type)\n"

            if isinstance(rel_info, dict):
                # Enhanced format with pattern information
                if "pattern" in rel_info and "description" in rel_info:
                    rel_str += f"  Pattern: {rel_info['pattern']}\n"
                    rel_str += f"  Description: {rel_info['description']}\n"

                    # Add source and target for clarity
                    if "source_label" in rel_info and "target_label" in rel_info:
                        rel_str += f"  Direction: {rel_info['source_label']} → {rel_info['target_label']}\n"

                # Fallback to basic description
                elif "description" in rel_info:
                    rel_str += f"  Description: {rel_info['description']}\n"
                else:
                    rel_str += "  (No description available)\n"
            else:
                rel_str += "  (No description available)\n"

        return rel_str

    @staticmethod
    def format_elasticsearch_schema(schema: Dict[str, Any]) -> str:
        """
        Format Elasticsearch index schema into a structured string for prompt inclusion.
        
        This method processes Elasticsearch index information from the schema dictionary,
        extracts index names and their field mappings, and converts them into a format
        suitable for LLM prompts. The method handles the conversion from dictionary-based
        column information to the list format expected by the formatting utility function.
        
        The formatted output provides the LLM with comprehensive information about available
        Elasticsearch indices and their field types, enabling accurate query generation in
        Elasticsearch Query DSL format.
        
        Args:
            schema (Dict[str, Any]): Elasticsearch schema dictionary containing 'tables' key.
                The 'tables' key maps to a dictionary where:
                - Keys are index names
                - Values contain 'columns' dictionary with field name to field type mappings
            
        Returns:
            str: Formatted Elasticsearch index information string with index names and field details,
                or an error message if the schema structure is invalid or missing.
        """

        if 'tables' not in schema:
            return "No Elasticsearch schema information available"

        selected_tables = list(schema['tables'].keys())
        detailed_info = {}

        for table_name, table_info in schema['tables'].items():
            if 'columns' in table_info:
                # Convert columns dict to list format expected by format_elasticsearch_index_info
                columns_list = []
                for col_name, col_info in table_info['columns'].items():
                    columns_list.append({
                        'column': col_name,
                        'type': col_info.get('data_type', 'unknown')
                    })
                detailed_info[table_name] = columns_list

        return format_elasticsearch_index_info(selected_tables, detailed_info)

    @staticmethod
    def _extract_table_columns(table_info: Any) -> List[str]:
        """
        Extract columns from table info regardless of format.
        
        Args:
            table_info (Any): Table information in either list or dictionary format
            
        Returns:
            List[str]: List of formatted column strings, or empty list if format is unsupported
        """
        if isinstance(table_info, list):
            return SchemaFormatter._extract_columns_from_list(table_info)
        elif isinstance(table_info, dict):
            return SchemaFormatter._extract_columns_from_dict(table_info)
        return []

    @staticmethod
    def _extract_columns_from_list(table_info: List) -> List[str]:
        """
        Extract columns from list schema format.
        
        Args:
            table_info (List): List of column dictionaries with 'column_name' and 'data_type' keys
            
        Returns:
            List[str]: List of formatted column strings in the format "column_name (data_type)"
        """
        columns = []
        for col in table_info:
            col_name = col.get('column_name', 'unknown')
            col_type = col.get('data_type', 'unknown')
            columns.append(f"{col_name} ({col_type})")
        return columns

    @staticmethod
    def _extract_columns_from_dict(table_info: Dict) -> List[str]:
        """
        Extract columns from dictionary schema format.
        
        Args:
            table_info (Dict): Dictionary containing table information, optionally with a 'columns' key
            
        Returns:
            List[str]: List of formatted column strings or dictionary keys if 'columns' key is not present
        """
        if 'columns' not in table_info:
            # Fallback: treat dict keys as column names
            return list(table_info.keys())

        columns = []
        for col_name, col_info in table_info['columns'].items():
            if isinstance(col_info, dict):
                col_type = col_info.get('data_type', col_info.get('type', 'unknown'))
            else:
                col_type = 'unknown'
            columns.append(f"{col_name} ({col_type})")
        return columns
