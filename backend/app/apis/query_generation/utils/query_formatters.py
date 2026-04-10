"""
Query Formatting Utilities

This module contains utility functions for formatting database queries, schemas,
and data structures for different database types. Includes query cleaning functions
and formatters for SQL, Elasticsearch, and Neo4j.
"""

import json
import re
import logging
from typing import List, Dict, Any

from app.core.constants import (
    CYPHER_KEYWORDS,
    REGEX_MARKDOWN_BLOCKS,
    REGEX_SQL_PATTERN,
    REGEX_SQL_END_PATTERN,
    TRAILING_CONVERSATIONAL_PATTERNS
)

logger = logging.getLogger(__name__)


def format_es_fields(fields: List[Dict[str, Any]], prefix: str = "") -> List[str]:
    """
    Recursively formats Elasticsearch field information, including nested fields.
    
    Args:
        fields (List[Dict[str, Any]]): List of field dictionaries with 'column' and 'type' keys
        prefix (str): Prefix for nested field names
        
    Returns:
        List[str]: Formatted field strings
    """
    formatted_fields = []
    for field in fields:
        full_field_name = f"{prefix}{field['column']}"
        # Append the field with its type
        formatted_fields.append(f"{full_field_name} ({field['type']})")
        # If the field has nested properties, recurse
        if 'properties' in field and isinstance(field['properties'], list):
            formatted_fields.extend(
                format_es_fields(field['properties'], prefix=f"{full_field_name}.")
            )
    return formatted_fields


def extract_fields_from_question(question: str, fields: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Extracts fields from the question that are likely to be relevant.
    
    Args:
        question (str): Natural language question
        fields (List[Dict[str, Any]]): List of available fields
        
    Returns:
        List[Dict[str, Any]]: Relevant fields extracted from the question
    """
    question_words = set(re.findall(r'\w+', question.lower()))
    extracted_fields = []
    
    for field in fields:
        field_name_parts = set(re.findall(r'\w+', field['column'].lower()))
        if field_name_parts & question_words:
            extracted_fields.append(field)
    
    # If no fields are extracted, return all fields to be safe
    if not extracted_fields:
        return fields
    
    return extracted_fields


def format_neo4j_node_schema(selected_tables: List[str], detailed_info: Dict[str, Any]) -> str:
    """
    Format Neo4j node schema information.
    
    Args:
        selected_tables (List[str]): List of selected node labels
        detailed_info (Dict[str, Any]): Detailed schema information for nodes
        
    Returns:
        str: Formatted node schema string
    """
    node_schema_info = ""
    
    # Handle None or empty detailed_info
    if not detailed_info:
        detailed_info = {}
    
    for label_name in selected_tables:
        if label_name in detailed_info and detailed_info[label_name]:
            properties_info = ", ".join([
                f"{prop['column']} ({prop['type']})" 
                for prop in detailed_info[label_name]
            ])
            node_schema_info += f"- **Node Label:** `{label_name}`\n  **Properties:** {properties_info}\n"
        else:
            node_schema_info += f"- **Node Label:** `{label_name}` (no detailed property info available)\n"
    
    return node_schema_info


def format_neo4j_relationship_schema(relationship_schema: Any) -> str:
    """
    Format Neo4j relationship schema information.
    
    Args:
        relationship_schema (Any): Relationship schema information
        
    Returns:
        str: Formatted relationship schema string
    """
    rel_schema_info = ""
    
    # Handle None case
    if relationship_schema is None:
        return rel_schema_info
    
    # Handle tuple format if it exists, otherwise use the schema directly
    if isinstance(relationship_schema, tuple) and relationship_schema:
        schema = relationship_schema[0]
    else:
        schema = relationship_schema

    if schema and isinstance(schema, dict) and len(schema) > 0:
        rel_schema_info += '\n**Relationship Information:**\n'
        for rel_type, rel_details in schema.items():
            properties = rel_details.get("properties", [])
            start_node_label = rel_details.get("start_node_label", "Unknown")
            end_node_label = rel_details.get("end_node_label", "Unknown")

            properties_info = ", ".join([
                f"{prop['column']} ({prop['type']})" 
                for prop in properties
            ]) if properties else "no properties"
            
            rel_schema_info += (
                f"- **Relationship Type:** `{rel_type}` "
                f"(`:{start_node_label}`)-[`:{rel_type}`]->(`:{end_node_label}`)\n"
                f"  **Properties:** {properties_info}\n"
            )
    
    return rel_schema_info


def _remove_markdown_formatting(query: str) -> str:
    """Remove markdown code blocks from query string.
    
    Args:
        query (str): Query string that may contain markdown formatting
        
    Returns:
        str: Query string with markdown code blocks removed
    """
    cleaned = re.sub(REGEX_MARKDOWN_BLOCKS, '', query)
    return cleaned.strip('`').strip()


def _extract_sql_from_conversational_text(query: str) -> str:
    """
    Extract SQL query from conversational text.
    
    CRITICAL: This function is designed for SQL queries (SELECT, INSERT, etc.).
    For Neo4j Cypher queries, we should NOT apply SQL extraction rules because:
    - SQL regex includes 'WITH' which is valid at the START of SQL (CTEs)
    - But in Cypher, 'WITH' comes AFTER 'MATCH', not before
    - Extracting from 'WITH' in Cypher removes the 'MATCH' clause!
    
    Solution: Detect if this is a Cypher query and skip SQL extraction.
    
    Args:
        query (str): Text that may contain SQL query mixed with conversational text
        
    Returns:
        str: Extracted SQL query string, or original query if no SQL pattern found
    """
    # Check if this looks like a Cypher query (starts with Cypher keywords)
    query_upper = query.upper().strip()
    cypher_starting_keywords = ["MATCH", "OPTIONAL MATCH", "CREATE", "MERGE", "CALL", "RETURN"]
    
    for keyword in cypher_starting_keywords:
        if query_upper.startswith(keyword):
            logger.info(f"Detected Cypher query (starts with {keyword}), skipping SQL extraction")
            return query
    
    # Not a Cypher query, proceed with SQL extraction
    match = re.search(REGEX_SQL_PATTERN, query, re.IGNORECASE)
    
    if not match:
        return query
    
    # Extract from SQL keyword onwards
    start_pos = match.start(1)
    remaining_text = query[start_pos:]
    
    # Try to find semicolon end
    end_match = re.match(REGEX_SQL_END_PATTERN, remaining_text, re.DOTALL)
    
    if end_match:
        return end_match.group(1).strip()
    
    # Remove trailing conversational text
    return _remove_trailing_conversational_text(remaining_text)


def _remove_trailing_conversational_text(query: str) -> str:
    """Remove common conversational phrases from end of query.
    
    Args:
        query (str): Query string that may have trailing conversational text
        
    Returns:
        str: Query string with trailing conversational patterns removed
    """
    cleaned = query
    for pattern in TRAILING_CONVERSATIONAL_PATTERNS:
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE | re.DOTALL)
    
    return cleaned.strip()


def _extract_cypher_query(query: str) -> str:
    """
    Extract Cypher query by finding first valid STARTING Cypher keyword.
    
    CRITICAL: Only extract from keywords that can START a Cypher query.
    Do NOT extract from intermediate keywords like WITH, UNWIND, WHERE, etc.
    
    Valid starting keywords: MATCH, OPTIONAL MATCH, CREATE, MERGE, RETURN, CALL
    Invalid starting keywords: WITH, UNWIND, WHERE, SET, DELETE (these come after MATCH)
    
    Args:
        query (str): Text that may contain Cypher query mixed with other text
        
    Returns:
        str: Extracted Cypher query string, or original query if no valid starting keyword found
    """
    # Define ONLY keywords that can START a Cypher query
    # IMPORTANT: WITH, UNWIND, WHERE, ORDER BY, etc. are NOT starting keywords!
    # They are intermediate clauses that come AFTER MATCH
    valid_starting_keywords = [
        "MATCH",           # Most common - read operations (TRY FIRST!)
        "OPTIONAL MATCH",  # Optional matching
        "CREATE",          # Create nodes/relationships  
        "MERGE",           # Create or match
        "CALL",            # Procedure calls
        "RETURN",          # Rare but valid (e.g., RETURN 1, RETURN player)
    ]
    
    # Try each valid starting keyword in priority order
    for keyword in valid_starting_keywords:
        # Use word boundary to match whole keyword only
        # Match from start of line to end of query (or double newline)
        pattern = re.search(
            rf'^\s*({re.escape(keyword)}\b.*?)(?=\n\n|\Z)', 
            query, 
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )
        if pattern:
            extracted = pattern.group(1).strip()
            logger.info(f"Extracted Cypher query starting with {keyword} (length: {len(extracted)} chars)")
            return extracted
    
    # Fallback: try to find any Cypher keyword (for edge cases)
    logger.warning("No valid starting keyword found at line start, trying fallback extraction")
    for keyword in CYPHER_KEYWORDS:
        if keyword in query.upper():
            logger.warning(f"Using fallback extraction from keyword: {keyword}")
            extracted = query[query.upper().find(keyword):]
            return extracted
    
    logger.warning("No Cypher keyword found, returning query as-is")
    return query


def _remove_sql_syntax_from_cypher(query: str) -> str:
    """
    Remove SQL-specific syntax from Cypher queries.
    
    Removes invalid SQL keywords that cause Cypher syntax errors:
    - GROUP BY (Cypher auto-groups by non-aggregated columns)
    - HAVING (use WHERE or WITH instead)
    
    Args:
        query (str): Cypher query string that may contain SQL syntax
        
    Returns:
        str: Cypher query with SQL syntax (GROUP BY, HAVING) removed
    """
    # Check if this is a Cypher query
    query_upper = query.upper().strip()
    cypher_keywords = ["MATCH", "OPTIONAL MATCH", "CREATE", "MERGE", "CALL", "RETURN"]
    is_cypher = any(query_upper.startswith(kw) for kw in cypher_keywords)
    
    if not is_cypher:
        return query
    
    cleaned = query
    
    # Remove GROUP BY clause (case-insensitive, handles newlines and whitespace)
    # Pattern: GROUP BY ... followed by optional ORDER BY, LIMIT, or end of query
    group_by_pattern = r'\s+GROUP\s+BY\s+[^\n]*(?=\s*(?:ORDER\s+BY|LIMIT|\Z))'
    cleaned = re.sub(group_by_pattern, '', cleaned, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
    
    # Remove HAVING clause (case-insensitive)
    # Pattern: HAVING ... followed by optional ORDER BY, LIMIT, or end of query
    having_pattern = r'\s+HAVING\s+[^\n]*(?=\s*(?:ORDER\s+BY|LIMIT|\Z))'
    cleaned = re.sub(having_pattern, '', cleaned, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
    
    if cleaned != query:
        logger.warning(f"Removed SQL syntax from Cypher query. Original had GROUP BY or HAVING")
        logger.info(f"Before: {query}")
        logger.info(f"After: {cleaned}")
    
    return cleaned.strip()


def clean_generated_sql(sql_query: str) -> str:
    """
    Cleans up the generated SQL query by removing markdown formatting and conversational text.
    
    Args:
        sql_query (str): The raw SQL query string from the model
        
    Returns:
        str: The cleaned SQL query string
    """
    if not isinstance(sql_query, str):
        return ""
    
    logger.info(f"[clean_generated_sql] Input query (first 300 chars): {sql_query[:300]}")
    
    # Remove markdown formatting
    cleaned_query = _remove_markdown_formatting(sql_query)
    logger.info(f"[clean_generated_sql] After markdown removal (first 300 chars): {cleaned_query[:300]}")
    
    # Extract SQL from conversational text
    cleaned_query = _extract_sql_from_conversational_text(cleaned_query)
    logger.info(f"[clean_generated_sql] After conversational text extraction (first 300 chars): {cleaned_query[:300]}")
    
    # Extract Cypher query if present
    cleaned_query = _extract_cypher_query(cleaned_query)
    
    # Remove SQL syntax from Cypher queries (GROUP BY, HAVING)
    cleaned_query = _remove_sql_syntax_from_cypher(cleaned_query)
    
    logger.info(f"[clean_generated_sql] Final cleaned query: {cleaned_query}")
    
    return cleaned_query.strip()


def clean_generated_elasticsearch_query(query: str, user_question: str = "") -> str:
    """
    Cleans up the generated Elasticsearch JSON query by removing markdown formatting and conversational text.
    Also fixes DELETE queries if the user asked to delete.
    
    Args:
        query (str): The raw Elasticsearch query string from the model
        user_question (str): The original user question (optional, for intent detection)
        
    Returns:
        str: The cleaned Elasticsearch JSON query string
    """
    if not isinstance(query, str):
        logger.warning("clean_generated_elasticsearch_query received non-string input")
        return ""
    
    original_query = query
    logger.debug(f"[clean_elasticsearch] Input query length: {len(query)}")
    
    # Remove markdown formatting
    cleaned_query = _remove_markdown_formatting(query)
    if cleaned_query != query:
        logger.debug(f"[clean_elasticsearch] Removed markdown formatting")
    
    # Extract JSON from conversational text
    cleaned_query = _extract_json_from_conversational_text(cleaned_query)
    
    # If user asked to delete but query is not in DELETE format, fix it
    if user_question and _is_delete_request(user_question):
        cleaned_query = _ensure_delete_by_query_format(cleaned_query)
    
    final_query = cleaned_query.strip()
    
    # Validate the final query is valid JSON
    try:
        json.loads(final_query)
        logger.debug(f"[clean_elasticsearch] Successfully cleaned query (final length: {len(final_query)})")
    except json.JSONDecodeError as e:
        logger.warning(f"[clean_elasticsearch] Cleaned query is not valid JSON: {e}")
        logger.debug(f"[clean_elasticsearch] Invalid query preview: {final_query[:200]}")
    
    return final_query


def _is_delete_request(question: str) -> bool:
    """
    Check if the user's question is asking to delete something.
    
    Args:
        question (str): The user's question
        
    Returns:
        bool: True if the question asks to delete
    """
    question_lower = question.lower()
    delete_keywords = ["delete", "remove", "clear", "erase", "drop"]
    return any(keyword in question_lower for keyword in delete_keywords)


def _ensure_delete_by_query_format(query: str) -> str:
    """
    Ensure DELETE queries use the correct delete_by_query format.
    
    Args:
        query (str): The generated Elasticsearch query
        
    Returns:
        str: Query with proper delete_by_query wrapper if needed
    """
    try:
        query_dict = json.loads(query)
        
        # If already has delete_by_query, return as is
        if "delete_by_query" in query_dict:
            return json.dumps(query_dict)
        
        # If just has "query" key, wrap it in delete_by_query
        if "query" in query_dict:
            corrected = {
                "delete_by_query": {
                    "query": query_dict["query"]
                }
            }
            logger.info("Fixed DELETE query format - added delete_by_query wrapper")
            return json.dumps(corrected)
        
        # If it's any other structure, try to wrap it
        corrected = {
            "delete_by_query": {
                "query": query_dict
            }
        }
        logger.info("Fixed DELETE query format - wrapped entire query")
        return json.dumps(corrected)
        
    except json.JSONDecodeError:
        # If not valid JSON, return as is
        return query


def _sanitize_json_string(json_str: str) -> str:
    """
    Sanitize JSON string to handle edge cases like double-encoding, extra whitespace, etc.
    
    Args:
        json_str (str): Potentially malformed JSON string
        
    Returns:
        str: Sanitized JSON string
    """
    if not json_str or not isinstance(json_str, str):
        return json_str
    
    # Strip whitespace
    json_str = json_str.strip()
    
    # Handle double-encoded JSON (string that contains JSON as a string)
    # Check if the string starts and ends with quotes and is valid JSON when unquoted
    if json_str.startswith('"') and json_str.endswith('"'):
        try:
            # Try to decode once (remove outer quotes and unescape)
            decoded = json.loads(json_str)
            if isinstance(decoded, str):
                # It was double-encoded, try to parse the inner string
                try:
                    inner_json = json.loads(decoded)
                    if isinstance(inner_json, dict):
                        logger.info("Fixed double-encoded JSON")
                        return json.dumps(inner_json)
                except (json.JSONDecodeError, TypeError):
                    pass
        except json.JSONDecodeError:
            pass
    
    # Remove any trailing characters that might break JSON parsing
    # Find the last valid closing brace
    if json_str.startswith('{'):
        brace_count = 0
        last_valid_idx = -1
        in_string = False
        escape_next = False
        
        for i, char in enumerate(json_str):
            if escape_next:
                escape_next = False
                continue
            if char == '\\':
                escape_next = True
                continue
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            if not in_string:
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        last_valid_idx = i
                        break
        
        if last_valid_idx > 0 and last_valid_idx < len(json_str) - 1:
            # There's trailing text, trim it
            json_str = json_str[:last_valid_idx + 1]
            logger.info(f"Removed trailing text from JSON (kept first {len(json_str)} chars)")
    
    return json_str


def _extract_json_from_conversational_text(text: str) -> str:
    """
    Extract JSON query from conversational text for Elasticsearch.
    
    Improved version that handles:
    - Markdown code blocks
    - Trailing conversational text
    - Multiple JSON objects (takes the first valid one)
    - Double-encoded JSON
    - Incomplete JSON extraction
    
    Args:
        text (str): Text that may contain JSON query
        
    Returns:
        str: Extracted and sanitized JSON query
    """
    if not text or not isinstance(text, str):
        return text
    
    # Remove markdown code blocks first
    text = re.sub(r'```(?:json)?\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()
    
    # If it's already valid JSON, return it (after sanitization)
    try:
        json.loads(text)
        return _sanitize_json_string(text)
    except json.JSONDecodeError:
        pass
    
    # Find all potential JSON objects (starting with {)
    potential_jsons = []
    start_idx = 0
    
    while True:
        start_idx = text.find('{', start_idx)
        if start_idx == -1:
            break
        
        # Find the matching closing brace by counting braces
        brace_count = 0
        end_idx = start_idx
        in_string = False
        escape_next = False
        
        for i in range(start_idx, len(text)):
            char = text[i]
            if escape_next:
                escape_next = False
                continue
            if char == '\\':
                escape_next = True
                continue
            if char == '"' and not escape_next:
                in_string = not in_string
                continue
            if not in_string:
                if char == '{':
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        end_idx = i
                        break
        
        if end_idx > start_idx:
            json_candidate = text[start_idx:end_idx + 1]
            # Validate it's valid JSON
            try:
                parsed = json.loads(json_candidate)
                if isinstance(parsed, dict):
                    potential_jsons.append((start_idx, json_candidate))
            except json.JSONDecodeError:
                pass
        
        start_idx += 1
    
    # Return the first valid JSON object found
    if potential_jsons:
        extracted_json = potential_jsons[0][1]
        logger.info(f"Extracted JSON from conversational text (length: {len(extracted_json)})")
        return _sanitize_json_string(extracted_json)
    
    # Fallback: try to parse the entire text as-is (might work if it's clean)
    return _sanitize_json_string(text)


def format_table_columns_for_prompt(tables_info: Dict[str, List[str]], selected_tables: List[str]) -> str:
    """
    Format table columns for inclusion in prompts.
    
    Args:
        tables_info (Dict[str, List[str]]): Dictionary mapping table names to their column lists
        selected_tables (List[str]): List of selected table names
        
    Returns:
        str: Formatted table columns string
    """
    formatted_output = ""
    
    for table in selected_tables:
        if table in tables_info:
            columns_str = ", ".join(tables_info[table])
            formatted_output += f"Table {table} columns: {columns_str}\n"
    
    return formatted_output.strip()


def format_elasticsearch_index_info(
    selected_tables: List[str], 
    detailed_info: Dict[str, List[Dict[str, Any]]]
) -> str:
    """
    Format Elasticsearch index information for prompts.
    
    Args:
        selected_tables (List[str]): List of selected index names
        detailed_info (Dict[str, List[Dict[str, Any]]]): Detailed field information for each index
        
    Returns:
        str: Formatted index information string
    """
    index_info_str = ""
    
    for index_name in selected_tables:
        if index_name in detailed_info:
            formatted_fields = format_es_fields(detailed_info[index_name])
            fields_info = ", ".join(formatted_fields)
            index_info_str += f"- **Index:** `{index_name}`\n  **Fields:** {fields_info}\n"
        else:
            index_info_str += f"- **Index:** `{index_name}` (no detailed field info available)\n"
    
    return index_info_str


# Note: All prompt templates are now managed via YAML configuration in app/ai/prompts/prompt_templates.yaml
# No hardcoded prompts should be defined here - use PromptTemplateManager to access templates


