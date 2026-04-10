"""
Query Generator Service

Handles SQL query generation, execution, and safety analysis.
Centralizes business logic for query generation endpoints.
"""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple

from app.apis.connection.drivers.elasticsearch import ElasticsearchService
from app.apis.connection.drivers.neo4j import Neo4jService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor import utils as qe_utils
from app.apis.query_executor.services.query_service import query_executor
from app.apis.query_generation import schemas
from app.apis.query_generation.schemas.internal import NLPQueryLogData
from app.apis.query_generation.services.analysis.relationships import RelationshipAnalyzer
from app.apis.query_generation.services.execution.response import response_builder
from app.apis.query_generation.services.generation.preprocessor import question_preprocessor
from app.apis.query_generation.services.safety.impact import QueryImpactAnalyzer, query_impact_analyzer
from app.apis.query_generation.services.safety.insert_validator import generate_insert_warning
from app.apis.query_generation.services.generation.providers import get_nlp_client
from app.apis.query_generation.services.analytics.tracking import log_nlp_query
from app.apis.query_generation.utils.messages import (
    get_user_friendly_error_message,
    get_execution_error_message,
)
from app.core.constants import (
    ELASTICSEARCH_TARGET,
    CREATE_INDEX_REGEX,
    ERROR_FAILED_TO_FETCH_DATABASE_SCHEMA,
    ERROR_LLM_API_KEY_NOT_CONFIGURED,
    ERROR_MODEL_CONFIG_MISSING_FIELDS,
    ERROR_API_KEY_CONFIGURATION_ERROR,
    ERROR_INVALID_CONNECTION_DATA,
    ERROR_INVALID_CONNECTION_PARAMETERS,
    ERROR_FAILED_TO_GENERATE_SQL_REPHRASE,
    WARNING_CREATE_INDEX_CANNOT_EXECUTE,
    WARNING_CREATE_INDEX_GENERATED,
    WARNING_NEO4J_OPERATION_CONFIRMATION,
    WARNING_ACTION_CANNOT_BE_UNDONE,
    WARNING_NO_WHERE_CLAUSE_NEO4J,
    WARNING_NO_WHERE_CLAUSE_UPDATE,
    WARNING_NEO4J_OPERATION_REQUIRES_CONFIRMATION,
    WARNING_UPDATE_REQUIRES_CONFIRMATION,
    WARNING_QUERY_FIELDS_NOT_IN_SCHEMA,
    WARNING_FIELD_VALIDATION_NOT_IN_SCHEMA,
    WARNING_SCHEMA_CHANGE_DETECTED_HEADER,
    WARNING_QUERY_DETAILS_HEADER,
    WARNING_RISK_LEVEL_TEMPLATE,
    SUGGESTION_ADD_WHERE_CLAUSE,
    SUGGESTION_DELETE_RELATIONSHIPS,
    WARNING_DELETE_PREVIEW_ONLY,
    WARNING_UPDATE_PREVIEW_ONLY,
    WARNING_INSERT_PREVIEW_ONLY,
    WARNING_UPDATE_PREVIEW_WITH_COUNT,
    WARNING_UPDATE_NO_MATCHING_DOCUMENTS,
    WARNING_INSERT_ELASTICSEARCH_PREVIEW,
    LOG_USING_MODEL_CONFIG_TEMPLATE,
    ERROR_MODEL_CONFIG_MISSING_FIELDS_TEMPLATE,
    WARNING_NO_MODEL_CONFIG_ENV_TEMPLATE,
    WARNING_ENV_API_KEYS_NOT_CONFIGURED,
    ERROR_NLP_CLIENT_INIT_FAILED_TEMPLATE,
    INFO_CREATE_INDEX_GENERATED_TEMPLATE,
    ERROR_FAILED_TO_GENERATE_EXPLANATION,
    ERROR_SQL_GENERATION_ERROR,
    ERROR_CONNECTION_SETUP_FAILED,
    WARNING_NO_NODES_FOUND,
    WARNING_NO_TABLES_FOUND,
    ERROR_SCHEMA_FETCHING_FAILED,
    WARNING_EMPTY_SQL_QUERY_GENERATED,
    ERROR_SQL_GENERATION_FAILED,
    WARNING_COULD_NOT_FIX_ELASTICSEARCH_QUERY,
    ERROR_QUERY_EXECUTION_FAILED,
    WARNING_PLEASE_VERIFY,
    WARNING_NO_WHERE_CLAUSE_AFFECT_ALL_NODES,
    WARNING_RELATIONSHIPS_WILL_BE_DELETED,
    WARNING_ALL_NODES_WILL_BE_AFFECTED,
    WARNING_UPDATE_OPERATION_DETECTED_HEADER_ALT,
    ERROR_FAILED_TO_GENERATE_INSERT_WARNING,
    SUCCESS_INSERT_QUERY_EXECUTED,
    SUCCESS_QUERY_GENERATED_AND_EXECUTED,
    SUCCESS_QUERY_SHOWING_LIMITED_ROWS,
    WARNING_IMPACT_ANALYSIS_PREFIX,
)
from app.core.schemas import DetailedResponse
from app.core.settings import settings
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


# Module-level helper for relationship explanation
async def handle_relationship_explanation(
        question: str,
        schema: Dict[str, Any],
        database_type: str,
        provider: str,
        start_time: datetime,
        db=None,
        model_config: Optional[Dict[str, Any]] = None
) -> DetailedResponse:
    """
    Handle relationship explanation requests.
    
    This is a reusable helper that can be called from any endpoint
    when relationship intent is detected.
    
    Args:
        question: User's question about relationships
        schema: Database schema information
        database_type: Type of database (postgresql, mysql, sqlite)
        provider: NLP provider to use
        start_time: Request start time for metrics
        db: Database session for logging (optional)
        model_config: Optional model configuration dict with provider, model_name, api_key
        
    Returns:
        DetailedResponse with relationship explanation
    """
    logger.info(f"🔗 Processing relationship explanation request for {database_type}")

    # Get NLP client with model_config if provided
    model_config_dict = model_config.dict() if hasattr(model_config, 'dict') and model_config else model_config
    nlp_client = get_nlp_client(provider if not model_config_dict else None, model_config=model_config_dict)

    # Create relationship analyzer
    relationship_analyzer = RelationshipAnalyzer(nlp_client)

    # Generate relationship explanation
    relationship_result = await relationship_analyzer.explain_relationships(
        question,
        schema,
        database_type
    )

    # Calculate processing time
    processing_time_ms = int(
        (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
    )

    # Log this as a special query type (if db session provided)
    if db:
        log_data = NLPQueryLogData(
            session_id=None,
            query_type=schemas.QueryType.SCHEMA_ANALYSIS,
            provider=provider,
            input_text=question[:2000],
            database_type=database_type,
            schema_snapshot=schema,
            output_text=str(relationship_result.get("explanation", ""))[:2000],
            success=True,
            processing_time_ms=processing_time_ms
        )
        log_nlp_query(db=db, log_data=log_data)

    return DetailedResponse(
        success=True,
        message="Relationship explanation generated successfully",
        data={
            "intent": "relationship_explanation",
            "relationship_info": relationship_result,
            "schema": schema,
            "database_type": database_type,
            "processing_time_ms": processing_time_ms
        }
    )


# Module-level helpers to keep method complexity low
def _preprocess_and_validate_question(question: str, logger: logging.Logger, database_type: Optional[str] = None):
    """
    Preprocess and validate user question.
    
    Args:
        question (str): User's natural language question.
        logger (logging.Logger): Logger instance.
        database_type (Optional[str]): Type of database (e.g., 'elasticsearch', 'postgresql').
            For Elasticsearch, ambiguity checks are relaxed since index is already selected.
    
    Returns:
        Tuple: (processed_question, should_reject, rejection_reason, preprocess_result).
    """
    preprocess_result = question_preprocessor.preprocess(question, database_type=database_type)
    if preprocess_result["should_reject"]:
        logger.warning(
            f"Question rejected during preprocessing: {question}. Reason: {preprocess_result['rejection_reason']}"
        )
        return None, True, preprocess_result["rejection_reason"], preprocess_result
    return preprocess_result["processed_question"], False, None, preprocess_result


def _maybe_log_double_negative(logger: logging.Logger, original: str, processed: str, has_double_negative: bool):
    """
    Log double negative simplification if it occurred.
    
    Args:
        logger (logging.Logger): Logger instance.
        original (str): Original question text.
        processed (str): Processed question text.
        has_double_negative (bool): Whether double negative was detected.
    
    Returns:
        None: Logs information if double negative was found.
    """
    if has_double_negative:
        logger.info(f"Simplified double negative: '{original}' -> '{processed}'")


def _get_nlp_client(provider, model_config: Optional[Dict[str, Any]] = None):
    """
    Get NLP client with optional model_config override.
    
    Args:
        provider (str): Provider name (legacy, ignored if model_config provided).
        model_config (Optional[Dict[str, Any]]): Optional model config dict (takes precedence over provider).
    
    Returns:
        Union[GroqClient, GeminiClient, OpenAIClient]: NLP client instance.
    """
    return get_nlp_client(provider if not model_config else None, model_config=model_config)


async def _generate_sql_core(nlp_client, processed_question: str, schema: Dict, db_type: str) -> str:
    return await nlp_client.generate_sql(
        question=processed_question,
        schema=schema,
        database_type=db_type
    )


def _validate_query_fields(generated_query: str, schema: Dict, db_type: str) -> tuple:
    """
    Validate that field names in query match schema fields.
    
    Args:
        generated_query (str): Generated SQL query.
        schema (Dict): Database schema information.
        db_type (str): Database type.
    
    Returns:
        tuple: (is_valid: bool, invalid_fields: list, valid_fields: list).
    
    Cognitive Complexity: Refactored to <15 by extracting helper methods
    """
    try:
        # Extract schema and query fields
        schema_fields = _extract_schema_fields(schema)
        query_fields = _extract_query_fields(generated_query, db_type)

        # Compare and validate
        return _compare_fields(query_fields, schema_fields)

    except Exception:
        # If validation fails, assume valid to avoid blocking
        return True, [], []


def _extract_schema_fields(schema: Dict) -> set:
    """
    Extract all field names from schema.
    
    Args:
        schema (Dict): Database schema information.
    
    Returns:
        set: Set of all field names found in schema.
    """
    schema_fields = set()

    if 'tables' not in schema:
        return schema_fields

    for table_name, table_info in schema['tables'].items():
        fields = _extract_fields_from_table(table_info)
        schema_fields.update(fields)

    return schema_fields


def _extract_fields_from_table(table_info) -> set:
    """
    Extract field names from a single table.
    
    Args:
        table_info (Union[List, Dict[str, Any]]): Table information (list or dict format).
    
    Returns:
        set: Set of field names from the table.
    """
    fields = set()

    if isinstance(table_info, list):
        # List format (PostgreSQL/SQL style with column_name, or Elasticsearch with field_name)
        for field in table_info:
            if isinstance(field, dict):
                # PostgreSQL/SQL format uses 'column_name'
                if 'column_name' in field:
                    fields.add(field['column_name'])
                # Elasticsearch format uses 'field_name'
                elif 'field_name' in field:
                    fields.add(field['field_name'])
    elif isinstance(table_info, dict) and 'columns' in table_info:
        # Dict format
        fields.update(table_info['columns'].keys())

    return fields


def _extract_query_fields(generated_query: str, db_type: str) -> set:
    """
    Extract field names from generated query.
    
    Args:
        generated_query (str): Generated query string.
        db_type (str): Database type.
    
    Returns:
        set: Set of field names found in the query.
    """
    if db_type == "elasticsearch":
        return _extract_elasticsearch_fields(generated_query)
    else:
        return _extract_sql_fields(generated_query)


def _extract_elasticsearch_fields(generated_query: str) -> set:
    """
    Extract field names from Elasticsearch query JSON.
    
    Args:
        generated_query (str): Elasticsearch query JSON string.
    
    Returns:
        set: Set of field names found in the query.
    """
    try:
        query_dict = json.loads(generated_query)
        return _parse_es_query_for_fields(query_dict)
    except json.JSONDecodeError:
        return set()


def _parse_es_query_for_fields(query_dict: dict) -> set:
    """
    Parse Elasticsearch query dictionary for field names.
    
    Args:
        query_dict (dict): Elasticsearch query dictionary.
    
    Returns:
        set: Set of field names found in the query.
    """
    query_fields = set()
    es_keywords = _get_es_keywords()
    _extract_fields_recursive(query_dict, query_fields, es_keywords, depth=0)
    return query_fields


def _get_es_keywords() -> set:
    """
    Get set of Elasticsearch reserved keywords to skip.
    
    Returns:
        set: Set of Elasticsearch reserved keywords.
    """
    return {
        'query', 'bool', 'must', 'should', 'filter', 'match', 'term', 'range',
        'match_all', 'aggs', 'aggregations', '_source', 'size', 'from', 'sort',
        'gt', 'gte', 'lt', 'lte', 'delete_by_query', 'update_by_query', 'script',
        # Aggregation keywords
        'terms', 'date_histogram', 'avg', 'sum', 'min', 'max', 'cardinality',
        'stats', 'extended_stats', 'percentiles', 'histogram', 'range', 'filters',
        'field', 'buckets', 'key', 'doc_count', 'value'
    }


def _extract_fields_recursive(obj, query_fields: set, es_keywords: set, depth: int):
    """
    Recursively extract field names from ES query structure.
    
    Args:
        obj (Any): Object to extract fields from (dict, list, or other).
        query_fields (set): Set to add found field names to.
        es_keywords (set): Set of Elasticsearch keywords to skip.
        depth (int): Current recursion depth.
    
    Returns:
        None: Modifies query_fields set in place.
    """
    if depth > 10:  # Prevent infinite recursion
        return

    if isinstance(obj, dict):
        _extract_fields_from_dict(obj, query_fields, es_keywords, depth)
    elif isinstance(obj, list):
        _extract_fields_from_list(obj, query_fields, es_keywords, depth)


def _extract_fields_from_dict(obj: dict, query_fields: set, es_keywords: set, depth: int):
    """
    Extract fields from dictionary object.
    
    Handles Elasticsearch query structures including aggregations.
    For aggregations, extracts the actual field name from 'field' key.
    
    Args:
        obj (dict): Dictionary to extract fields from.
        query_fields (set): Set to add found field names to.
        es_keywords (set): Set of Elasticsearch keywords to skip.
        depth (int): Current recursion depth.
    
    Returns:
        None: Modifies query_fields set in place.
    """
    for key, value in obj.items():
        # Special handling for aggregation structures
        if key == 'field' and isinstance(value, str):
            # This is an aggregation field reference
            # Extract field name, removing .keyword suffix if present
            field_name = value
            # Remove .keyword suffix for schema comparison
            if field_name.endswith('.keyword'):
                field_name = field_name[:-8]  # Remove '.keyword'
            query_fields.add(field_name)
        elif key not in es_keywords:
            # Only add non-keyword keys that are simple values (not complex structures)
            # Skip aggregation names (by_category, etc.) and other structural keys
            if isinstance(value, (str, int, float, bool)) and not isinstance(value, (dict, list)):
                # This might be a field name - but we're more careful now
                # Only add if it looks like a field reference in a query context
                pass  # Don't auto-add keys as fields anymore
        _extract_fields_recursive(value, query_fields, es_keywords, depth + 1)


def _extract_fields_from_list(obj: list, query_fields: set, es_keywords: set, depth: int):
    """
    Extract fields from list object.
    
    Args:
        obj (list): List to extract fields from.
        query_fields (set): Set to add found field names to.
        es_keywords (set): Set of Elasticsearch keywords to skip.
        depth (int): Current recursion depth.
    
    Returns:
        None: Modifies query_fields set in place.
    """
    for item in obj:
        _extract_fields_recursive(item, query_fields, es_keywords, depth + 1)


def _extract_sql_fields(generated_query: str) -> set:
    """Extract field names from SQL query using regex.
    
    Args:
        generated_query (str): SQL query string to extract fields from
        
    Returns:
        set: Set of extracted field names found in the query
    """
    fields = set()
    query_upper = generated_query.upper()

    # SQL keywords to exclude from field extraction
    sql_keywords = {
        'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'FROM', 'WHERE',
        'SELECT', 'JOIN', 'ON', 'AND', 'OR', 'NOT', 'IN', 'IS', 'LIKE',
        'COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'DISTINCT', 'AS', 'CASE', 'WHEN',
        'THEN', 'ELSE', 'END', 'GROUP', 'BY', 'ORDER', 'HAVING', 'LIMIT',
        'OFFSET', 'UNION', 'ALL', 'CREATE', 'ALTER', 'DROP', 'TABLE', 'INDEX',
        'NULL', 'TRUE', 'FALSE', 'BETWEEN', 'EXISTS'
    }

    # Extract fields from INSERT statements: INSERT INTO table (field1, field2) VALUES ...
    if query_upper.startswith('INSERT'):
        # Match: INSERT INTO table (field1, field2, ...) VALUES
        insert_pattern = r'INSERT\s+INTO\s+\w+\s*\(([^)]+)\)'
        insert_match = re.search(insert_pattern, generated_query, re.IGNORECASE)
        if insert_match:
            # Extract comma-separated field names
            field_list = insert_match.group(1)
            insert_fields = [f.strip().strip('"\'`') for f in field_list.split(',')]
            # Filter out SQL keywords and empty strings
            insert_fields = [f for f in insert_fields if f and f.upper() not in sql_keywords]
            fields.update(insert_fields)

    # Extract fields from UPDATE statements: UPDATE table SET field1 = value, field2 = value
    if query_upper.startswith('UPDATE'):
        # Match: SET field1 = value, field2 = value
        set_pattern = r'SET\s+([^WHERE]+?)(?:\s+WHERE|\s*$)'
        set_match = re.search(set_pattern, generated_query, re.IGNORECASE | re.DOTALL)
        if set_match:
            set_clause = set_match.group(1)
            # Extract field names before = signs (handle table.field format)
            set_fields = re.findall(r'(?:[\w.]+\.)?([a-z_][a-z0-9_]*)\s*=', set_clause, re.IGNORECASE)
            # Filter out SQL keywords
            set_fields = [f for f in set_fields if f.upper() not in sql_keywords]
            fields.update(set_fields)

    # Extract fields from WHERE clauses, JOIN conditions, etc.
    # Match potential field names after WHERE, ON, etc. but exclude SQL keywords
    where_pattern = r'\b([a-z_][a-z0-9_]*)\s*(?:=|>|<|!=|LIKE|IN\s|IS\s)'
    where_matches = re.findall(where_pattern, generated_query, re.IGNORECASE)
    # Filter out SQL keywords (especially "IN" which matches "INSERT INTO")
    where_matches = [f for f in where_matches if f.upper() not in sql_keywords]
    fields.update(where_matches)

    # Extract fields from SELECT statements: SELECT field1, field2 FROM ...
    if query_upper.startswith('SELECT'):
        # Match: SELECT field1, field2, ... FROM
        select_pattern = r'SELECT\s+([^FROM]+?)\s+FROM'
        select_match = re.search(select_pattern, generated_query, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_clause = select_match.group(1)
            # Skip if it's SELECT * (wildcard)
            if '*' not in select_clause:
                # Extract field names (handle table.field format and simple field names)
                select_fields = re.findall(r'(?:[\w.]+\.)?([a-z_][a-z0-9_]*)', select_clause, re.IGNORECASE)
                # Filter out SQL keywords and common function names
                select_fields = [f for f in select_fields if f.upper() not in sql_keywords]
                fields.update(select_fields)

    return fields


def _compare_fields(query_fields: set, schema_fields: set) -> tuple:
    """
    Compare query fields against schema fields.
    
    Args:
        query_fields (set): Set of fields found in the query.
        schema_fields (set): Set of fields in the schema.
    
    Returns:
        tuple: (is_valid: bool, invalid_fields: list, valid_fields: list).
    """
    invalid_fields = [f for f in query_fields if f and f not in schema_fields]
    valid_fields = [f for f in query_fields if f and f in schema_fields]
    is_valid = len(invalid_fields) == 0
    return is_valid, invalid_fields, valid_fields


async def _maybe_explain_query(nlp_client, generated_query: str, schema: Dict, db_type: str, original_question: str,
                               logger: logging.Logger) -> str:
    """
    Generate explanation only when explicitly requested or for complex queries.
    Optimized to skip LLM call for simple queries (saves 2-4 seconds).
    Includes field validation to detect mismatches.
    
    Cognitive Complexity: Refactored to <15 by extracting helper methods
    """
    try:
        # Validate query fields against schema
        is_valid, invalid_fields, _ = _validate_query_fields(generated_query, schema, db_type)

        # Check if detailed explanation is needed
        explicit_request = _is_explanation_explicitly_requested(original_question)
        is_complex = _is_query_complex(generated_query)

        # Generate appropriate explanation
        if not explicit_request and not is_complex:
            return _generate_simple_explanation(
                generated_query, original_question, is_valid, invalid_fields
            )

        # For complex queries, use LLM
        return await _generate_detailed_explanation(
            nlp_client, generated_query, schema, db_type,
            is_valid, invalid_fields, logger
        )

    except Exception as explain_error:
        logger.warning(ERROR_FAILED_TO_GENERATE_EXPLANATION.format(error=str(explain_error)))
        return f"Generated SQL query for: {original_question}"


def _is_explanation_explicitly_requested(question: str) -> bool:
    """
    Check if user explicitly requested an explanation.
    
    Args:
        question (str): User's question.
    
    Returns:
        bool: True if explanation was explicitly requested, False otherwise.
    """
    question_lower = question.lower().strip()
    explanation_keywords = [
        'explain', 'what does', 'how does', 'help me understand',
        'describe', 'what is this', 'tell me about'
    ]
    return any(keyword in question_lower for keyword in explanation_keywords)


def _is_query_complex(query: str) -> bool:
    """
    Check if query is complex enough to warrant detailed explanation.
    
    Args:
        query (str): SQL query string.
    
    Returns:
        bool: True if query is complex, False otherwise.
    """
    query_complexity = len(query.split())
    complex_operations = ['JOIN', 'UNION', 'GROUP BY', 'HAVING', 'SUBQUERY']
    return (query_complexity > 15 or
            any(op in query.upper() for op in complex_operations))


def _generate_simple_explanation(
        query: str,
        question: str,
        is_valid: bool,
        invalid_fields: list
) -> str:
    """
    Generate simple template-based explanation (no LLM call).
    
    Args:
        query (str): Generated SQL query.
        question (str): Original user question.
        is_valid (bool): Whether query fields are valid.
        invalid_fields (list): List of invalid field names.
    
    Returns:
        str: Simple explanation string.
    """
    # Add field validation warning if needed
    if not is_valid and invalid_fields:
        return (
                WARNING_QUERY_FIELDS_NOT_IN_SCHEMA.format(fields=', '.join(invalid_fields)) +
                " Check field names!"
        )

    # Generate simple explanation based on query type
    query_upper = query.upper().strip()
    if query_upper.startswith('SELECT'):
        if 'WHERE' in query_upper:
            return f"Retrieves filtered data from the database based on your question: '{question}'"
        return f"Retrieves all data from the database for: '{question}'"
    elif query_upper.startswith('INSERT'):
        return f"Inserts new data into the database based on: '{question}'"
    elif query_upper.startswith('UPDATE'):
        return f"Updates existing data in the database based on: '{question}'"
    elif query_upper.startswith('DELETE'):
        return f"Deletes data from the database based on: '{question}'"
    else:
        return f"Executes database query for: '{question}'"


async def _generate_detailed_explanation(
        nlp_client,
        query: str,
        schema: Dict,
        db_type: str,
        is_valid: bool,
        invalid_fields: list,
        logger: logging.Logger
) -> str:
    """Generate detailed explanation using LLM."""
    logger.info("Generating detailed explanation with LLM (query is complex or explanation requested)")

    explanation = await nlp_client.explain_query(
        sql_query=query,
        schema=schema,
        database_type=db_type
    )

    # Add validation warning if needed
    if not is_valid and invalid_fields:
        warning = (
                WARNING_FIELD_VALIDATION_NOT_IN_SCHEMA.format(fields=', '.join(invalid_fields)) +
                ".\n\n"
        )
        explanation = warning + explanation

    return explanation


async def _maybe_generate_insert_warning_safe(
        generated_query: str,
        schema: Dict,
        user_question: str,
        logger: logging.Logger,
        conn_request=None
):
    """
    Safely generate INSERT warning with sample data.
    
    Args:
        generated_query (str): The generated SQL query
        schema (Dict[str, Any]): Database schema
        user_question (str): Original user question
        logger (logging.Logger): Logger instance
        conn_request (Optional[DatabaseConnectionRequest]): Database connection request (optional, for sample data)
        
    Returns:
        Optional[Dict[str, Any]]: Warning dictionary or None if generation fails
    """
    try:
        return await generate_insert_warning(
            generated_query=generated_query,
            schema=schema,
            user_question=user_question,
            conn_request=conn_request
        )
    except Exception as e:
        logger.warning(ERROR_FAILED_TO_GENERATE_INSERT_WARNING.format(error=e))
        return None


def _es_json_has_create(payload: dict, logger: logging.Logger) -> bool:
    """Check if Elasticsearch payload has create operation.
    
    Args:
        payload (dict): Elasticsearch query payload
        logger (logging.Logger): Logger instance
        
    Returns:
        bool: True if create operation detected, False otherwise
    """
    if "create" not in payload:
        return False
    create_value = payload.get("create")
    if isinstance(create_value, dict) and ("index" in create_value or len(create_value) > 0):
        logger.info("Elasticsearch CREATE INDEX query detected (create.index format)")
        return True
    if isinstance(create_value, str):
        logger.info("Elasticsearch CREATE INDEX query detected (create string format)")
        return True
    return False


def _es_json_has_index(payload: dict, logger: logging.Logger) -> bool:
    """Check if Elasticsearch payload has CREATE INDEX operation.
    
    Args:
        payload (dict): Elasticsearch query payload
        logger (logging.Logger): Logger instance
        
    Returns:
        bool: True if CREATE INDEX operation detected, False otherwise
    """
    if "index" not in payload:
        return False

    # If payload has "body", "doc", or "document" keys, check if it's INSERT or CREATE INDEX
    if "body" in payload or "doc" in payload or "document" in payload:
        # Check if body contains mappings/settings (CREATE INDEX) or data (INSERT)
        if "body" in payload:
            body = payload.get("body", {})
            if isinstance(body, dict):
                # If body has mappings or settings, it's CREATE INDEX
                if "mappings" in body or "settings" in body:
                    logger.info("Elasticsearch CREATE INDEX query detected (index + body with mappings/settings)")
                    return True
                # If body has data fields (not mappings/settings), it's INSERT, not CREATE INDEX
                logger.debug("Elasticsearch INSERT query detected (index + body with data fields) - not CREATE INDEX")
                return False
        # If it has doc/document, it's definitely INSERT, not CREATE INDEX
        logger.debug("Elasticsearch INSERT query detected (has doc/document) - not CREATE INDEX")
        return False

    # If payload has top-level mappings or settings, it's CREATE INDEX
    if "mappings" in payload or "settings" in payload:
        logger.info("Elasticsearch CREATE INDEX query detected (index + mappings/settings)")
        return True

    index_value = payload.get("index")
    # If index is a string (index name), it's likely Bulk API or INSERT format, not CREATE INDEX
    # CREATE INDEX operations don't typically have "index" as a string with index name
    if isinstance(index_value, str):
        # String index value usually means index name for Bulk API or INSERT operations
        # Only consider it CREATE INDEX if there are explicit CREATE INDEX indicators (mappings/settings)
        # We already checked for top-level mappings/settings above, so return False here
        logger.debug("Elasticsearch query has string index value - likely Bulk API or INSERT, not CREATE INDEX")
        return False

    if isinstance(index_value, dict) and ("index" in index_value or "name" in index_value or len(index_value) > 0):
        # Only consider it CREATE INDEX if there are other CREATE INDEX indicators
        # Just having "index" key alone is not enough - it's used in INSERT/BULK too
        # We need to be more strict here to avoid false positives
        if "mappings" in payload or "settings" in payload:
            logger.info("Elasticsearch CREATE INDEX query detected (index dict format with mappings/settings)")
            return True
        # If no mappings/settings, treat it as valid (likely Bulk API format or Insert)
        logger.debug(
            "Elasticsearch query has index dict but no mappings/settings - likely Bulk API or INSERT, not CREATE INDEX")
        return False
    return False


def _es_json_has_create_index(payload: dict, logger: logging.Logger) -> bool:
    """Check if Elasticsearch payload has create_index operation.
    
    Args:
        payload (dict): Elasticsearch query payload
        logger (logging.Logger): Logger instance
        
    Returns:
        bool: True if create_index operation detected, False otherwise
    """
    if "create_index" in payload:
        logger.info("Elasticsearch CREATE INDEX query detected (create_index key format)")
        return True
    return False


def _es_json_has_action_create(payload: dict, query_lower: str, logger: logging.Logger) -> bool:
    """
    Check if Elasticsearch payload has action:create signal.
    
    Args:
        payload (dict): Elasticsearch query payload.
        query_lower (str): Lowercase query string.
        logger (logging.Logger): Logger instance.
    
    Returns:
        bool: True if action:create signal detected, False otherwise.
    """
    if payload.get("action") in ["create", "CREATE"] and ("index" in query_lower or "mapping" in query_lower):
        logger.info("Elasticsearch CREATE INDEX query detected (action:create format)")
        return True
    return False


def _es_json_has_schema_indicators(payload: dict, logger: logging.Logger) -> bool:
    """Check if Elasticsearch payload has schema indicators (mappings/settings).
    
    Args:
        payload (dict): Elasticsearch query payload
        logger (logging.Logger): Logger instance
        
    Returns:
        bool: True if schema indicators detected, False otherwise
    """
    if ("mappings" in payload) or ("settings" in payload):
        logger.info("Elasticsearch CREATE INDEX query detected (mappings/settings)")
        return True
    return False


def _es_json_has_index_name_combo(payload: dict, query_lower: str, logger: logging.Logger) -> bool:
    """Check if Elasticsearch payload has index name combination indicators.
    
    Args:
        payload (dict): Elasticsearch query payload
        query_lower (str): Lowercase query string
        logger (logging.Logger): Logger instance
        
    Returns:
        bool: True if index name combination detected, False otherwise
    """
    has_mappings = "mappings" in payload
    has_settings = "settings" in payload
    has_index_name = "index_name" in payload
    if has_index_name and (has_mappings or has_settings or "create" in query_lower):
        logger.info("Elasticsearch CREATE INDEX query detected (index_name + indicators)")
        return True
    return False


def _es_create_index_json_signals(payload: dict, query_lower: str, logger: logging.Logger) -> bool:
    """
    Check if Elasticsearch JSON has any CREATE INDEX signals.
    
    Args:
        payload (dict): Elasticsearch query payload.
        query_lower (str): Lowercase query string.
        logger (logging.Logger): Logger instance.
    
    Returns:
        bool: True if any CREATE INDEX signal detected, False otherwise.
    """
    # First, check if this is an INSERT operation (has body/doc/document with data, not mappings/settings)
    if "body" in payload:
        body = payload.get("body", {})
        if isinstance(body, dict):
            # If body has mappings or settings, it's CREATE INDEX
            if "mappings" in body or "settings" in body:
                pass  # Continue checking for CREATE INDEX
            else:
                # Body has data fields, this is INSERT, not CREATE INDEX
                return False
    elif "doc" in payload or "document" in payload:
        # Has doc/document, this is INSERT, not CREATE INDEX
        return False

    # If top-level has mappings/settings, it's definitely CREATE INDEX
    if _es_json_has_schema_indicators(payload, logger):
        return True

    # Check other CREATE INDEX indicators
    return (
            _es_json_has_create(payload, logger)
            or _es_json_has_index(payload, logger)
            or _es_json_has_create_index(payload, logger)
            or _es_json_has_action_create(payload, query_lower, logger)
            or _es_json_has_index_name_combo(payload, query_lower, logger)
    )


def _es_create_index_text_signals(query_lower: str, query_upper: str, logger: logging.Logger) -> bool:
    """
    Check if Elasticsearch text query has CREATE INDEX signals.
    
    Args:
        query_lower (str): Lowercase query string.
        query_upper (str): Uppercase query string.
        logger (logging.Logger): Logger instance.
    
    Returns:
        bool: True if CREATE INDEX signal detected, False otherwise.
    """
    if "PUT" in query_upper and ("MAPPING" in query_upper or "INDEX" in query_upper):
        logger.info("Elasticsearch CREATE INDEX query detected (PUT format)")
        return True
    if re.search(CREATE_INDEX_REGEX, query_lower) or re.search(r'put\s+.*index', query_lower):
        logger.info("Elasticsearch CREATE INDEX query detected (plain text format)")
        return True
    return False


class QueryGeneratorService:
    """Service for handling SQL query generation and execution."""

    def __init__(self):
        """Initialize query generator service."""
        self.logger = logger

    def create_connection_request(self, connection_data: Dict) -> DatabaseConnectionRequest:
        """
        Create DatabaseConnectionRequest from connection data dictionary.
        
        Note: Uses settings defaults from .env file if values not provided.
        
        Args:
            connection_data (Dict[str, Any]): Dictionary containing connection parameters:
                - database_type (str): Type of database
                - host (str): Database host
                - port (int): Database port
                - username (str): Database username
                - password (str): Database password
                - database (str): Database name
                - ssl (bool, optional): Optional SSL flag
                - timeout (int, optional): Optional timeout value
        
        Returns:
            DatabaseConnectionRequest: Database connection request object
        
        Raises:
            ValueError: If connection_data is invalid or missing required fields
        """
        # Validate connection_data has at least one valid field
        valid_fields = {
            'database_type', 'host', 'port', 'username', 'password',
            'database', 'ssl', 'timeout', 'certificate_path'
        }
        if not any(key in valid_fields for key in connection_data.keys()):
            raise ValueError(
                f"{ERROR_INVALID_CONNECTION_DATA} ({', '.join(sorted(valid_fields))})"
            )

        # Get database type to determine which defaults to use
        db_type = connection_data.get("database_type", "postgresql")

        # Use settings-based defaults instead of hardcoded values
        if db_type == "postgresql":
            default_host = settings.POSTGRES_HOST
            default_port = int(settings.POSTGRES_PORT) if settings.POSTGRES_PORT else 5432
            default_user = settings.POSTGRES_USER
            default_password = settings.POSTGRES_PASSWORD
            default_database = settings.POSTGRES_DBNAME
        elif db_type == "mysql":
            default_host = settings.MYSQL_DB_HOST
            default_port = int(settings.MYSQL_DB_PORT) if settings.MYSQL_DB_PORT else 3306
            default_user = settings.MYSQL_DB_USER
            default_password = settings.MYSQL_DB_PASSWORD
            default_database = settings.MYSQL_DATABASE
        elif db_type == "elasticsearch":
            default_host = settings.ELASTICSEARCH_HOST
            # Default to 9200 for local Elasticsearch, not 443 (which is for serverless/cloud)
            # SSL auto-detection will handle whether to use SSL based on host and port
            default_port = int(settings.ELASTICSEARCH_PORT) if settings.ELASTICSEARCH_PORT else 9200
            default_user = settings.ELASTICSEARCH_USERNAME
            default_password = settings.ELASTICSEARCH_PASSWORD
            default_database = ""
        elif db_type == "neo4j":
            default_host = settings.NEO4J_HOST
            default_port = 7687
            default_user = settings.NEO4J_USER
            default_password = settings.NEO4J_PASSWORD
            default_database = settings.NEO4J_DB_NAME
        else:
            # Generic defaults
            default_host = ""
            default_port = 5432
            default_user = ""
            default_password = ""
            default_database = ""

        # Determine SSL default: PostgreSQL defaults to True, Elasticsearch uses None for auto-detection
        # Elasticsearch auto-detection will enable SSL for serverless/cloud instances and disable for local
        ssl_default = True if db_type == "postgresql" else None
        
        return DatabaseConnectionRequest(
            database_type=db_type,
            host=connection_data.get("host", default_host),
            port=int(connection_data.get("port", default_port)),
            username=connection_data.get("username", default_user),
            password=connection_data.get("password", default_password),
            database=connection_data.get("database", default_database),
            ssl=connection_data.get("ssl", ssl_default),
            timeout=connection_data.get("timeout", settings.DEFAULT_CONNECTION_TIMEOUT),
            certificate_path=connection_data.get("certificate_path")  # Include certificate_path for Elasticsearch SSL
        )

    def handle_sql_generation_error(self, gen_error: Exception, schema: Dict, question: str) -> DetailedResponse:
        """
        Handle SQL generation errors and return appropriate response.
        
        Args:
            gen_error (Exception): Exception raised during SQL generation.
            schema (Dict): Database schema information.
            question (str): Original user question.
        
        Returns:
            DetailedResponse: Error response with user-friendly message.
        """
        self.logger.error(ERROR_SQL_GENERATION_ERROR.format(error=str(gen_error)))
        error_message = str(gen_error)
        error_lower = error_message.lower()

        # Check for API key configuration issues - be more specific
        # Only trigger API_KEY_ERROR for actual API key issues, not generic errors
        is_api_key_error = (
                ("api key" in error_lower and (
                            "not found" in error_lower or "invalid" in error_lower or "missing" in error_lower or "not configured" in error_lower)) or
                "model name format" in error_lower or
                "GenerateContentRequest.model" in error_message or
                ("authentication" in error_lower and "api" in error_lower) or
                ("unauthorized" in error_lower and "api" in error_lower)
        )

        if is_api_key_error:
            user_message = ERROR_LLM_API_KEY_NOT_CONFIGURED
            error_code = "API_KEY_ERROR"
        else:
            user_message = get_user_friendly_error_message(error_message, schema)
            error_code = "SQL_GENERATION_ERROR"

        return DetailedResponse(
            success=False,
            message=user_message,
            data=None,
            error_code=error_code,
            details={"original_error": error_message, "question": question}
        )

    async def generate_sql_with_nlp(
            self,
            request: schemas.GenerateAndExecuteRequest,
            schema: Dict,
            conn_request: DatabaseConnectionRequest
    ) -> Tuple[str, str, Optional[Dict]]:
        """
        Generate SQL query using NLP client with optimized explanation generation.
        
        Performance optimization: Explanation is generated in parallel with insert warning
        (if needed) or uses fast template-based explanation for simple queries.
        """
        # Extract ai_model_config if provided (aliased as 'model_config' in JSON)
        model_config_dict = None
        self.logger.debug(
            f"Checking for ai_model_config: hasattr={hasattr(request, 'ai_model_config')}, value={getattr(request, 'ai_model_config', None)}")
        if hasattr(request, 'ai_model_config') and request.ai_model_config is not None:
            model_config = request.ai_model_config
            self.logger.debug(
                f"Found ai_model_config: type={type(model_config)}, is_dict={isinstance(model_config, dict)}")
            # Handle both Pydantic model and dict (from JSON)
            if isinstance(model_config, dict):
                # Already a dict (from JSON parsing)
                # Support both snake_case and camelCase for compatibility
                model_config_dict = {
                    "provider": model_config.get("provider", ""),
                    "model_name": model_config.get("model_name", "") or model_config.get("modelName", ""),
                    "api_key": model_config.get("api_key", "") or model_config.get("apiKey", "")
                }
            else:
                # Pydantic model object
                model_config_dict = {
                    "provider": model_config.provider,
                    "model_name": model_config.model_name,
                    "api_key": model_config.api_key
                }
            api_key_value = model_config_dict.get('api_key', '')
            api_key_display = '***' if api_key_value else 'MISSING'
            api_key_length = len(api_key_value) if api_key_value else 0

            self.logger.info(
                LOG_USING_MODEL_CONFIG_TEMPLATE.format(
                    provider=model_config_dict['provider'],
                    model=model_config_dict['model_name'],
                    api_key=api_key_display
                )
            )
            self.logger.debug(f"API key extracted - length: {api_key_length}, is_truthy: {bool(api_key_value)}")

            # Validate model_config has all required fields
            if not model_config_dict.get('provider') or not model_config_dict.get('model_name') or not api_key_value:
                missing = [k for k, v in model_config_dict.items() if not v]
                self.logger.error(
                    ERROR_MODEL_CONFIG_MISSING_FIELDS_TEMPLATE.format(fields=missing)
                )
                self.logger.error(
                    f"Model config validation failed - provider: {model_config_dict.get('provider')}, model_name: {model_config_dict.get('model_name')}, api_key length: {api_key_length}")
                raise ValueError(ERROR_MODEL_CONFIG_MISSING_FIELDS.format(missing=missing))
        else:
            self.logger.warning(
                WARNING_NO_MODEL_CONFIG_ENV_TEMPLATE.format(provider=request.provider)
            )
            self.logger.warning(WARNING_ENV_API_KEYS_NOT_CONFIGURED)

        self.logger.info(
            f"Generating SQL with {model_config_dict['provider'] if model_config_dict else request.provider} (LLM-powered)...")
        processed_question, rejected, reason, preprocess = _preprocess_and_validate_question(
            request.question,
            self.logger,
            database_type=conn_request.database_type
        )
        if rejected:
            raise ValueError(reason)
        _maybe_log_double_negative(self.logger, request.question, processed_question,
                                   preprocess.get("has_double_negative", False))

        try:
            # Log model_config_dict before passing to get_nlp_client for debugging
            if model_config_dict:
                self.logger.debug(
                    f"Passing model_config to get_nlp_client: provider={model_config_dict.get('provider')}, model_name={model_config_dict.get('model_name')}, api_key_length={len(model_config_dict.get('api_key', ''))}")
            nlp_client = _get_nlp_client(request.provider, model_config=model_config_dict)
            self.logger.info(f"✅ NLP client initialized successfully: {type(nlp_client).__name__}")
        except Exception as client_error:
            error_str = str(client_error)
            self.logger.error(
                ERROR_NLP_CLIENT_INIT_FAILED_TEMPLATE.format(error=error_str)
            )
            self.logger.error(f"Full client_error details: {type(client_error).__name__}: {error_str}")
            if model_config_dict:
                self.logger.error(
                    f"model_config_dict that failed: provider={model_config_dict.get('provider')}, model_name={model_config_dict.get('model_name')}, api_key_present={bool(model_config_dict.get('api_key'))}, api_key_length={len(model_config_dict.get('api_key', ''))}")
            if "api key" in error_str.lower() or "api_key" in error_str.lower():
                raise ValueError(ERROR_API_KEY_CONFIGURATION_ERROR.format(error=error_str))
            raise

        # Generate SQL (this is the main LLM call - cannot be optimized)
        generated_query = await _generate_sql_core(nlp_client, processed_question, schema, conn_request.database_type)

        # Generate explanation and insert warning in parallel (optimization!)
        # This saves time when both are needed
        explanation_task = _maybe_explain_query(nlp_client, generated_query, schema, conn_request.database_type,
                                                request.question, self.logger)

        # Insert warning is now async. Pass conn_request to enable sample data fetching.
        insert_warning = await _maybe_generate_insert_warning_safe(
            generated_query,
            schema,
            request.question,
            self.logger,
            conn_request
        )

        # Wait for explanation (may already be done if template-based)
        explanation = await explanation_task

        return generated_query, explanation, insert_warning

    async def handle_safety_block(
            self,
            generated_query: str,
            conn_request: DatabaseConnectionRequest,
            schema: Dict,
            explanation: str,
            request,
            start_time,
            insert_warning=None
    ) -> DetailedResponse:
        """
        Handle safety-blocked queries (DELETE/UPDATE/INSERT/DDL).
        
        Args:
            generated_query (str): Generated SQL query.
            conn_request (DatabaseConnectionRequest): Database connection request.
            schema (Dict[str, Any]): Database schema information.
            explanation (str): Query explanation.
            request (Any): Request object.
            start_time (float): Start time for processing time calculation.
            insert_warning (Optional[Dict[str, Any]]): INSERT warning information if applicable.
        
        Returns:
            DetailedResponse: Response with safety warning and impact analysis.
        """
        query_upper = generated_query.strip().upper()
        self.logger.warning(f"Query blocked for safety: {query_upper[:50]}...")
        
        # For INSERT queries, ensure insert_warning is generated if not provided
        if query_upper.startswith('INSERT') and insert_warning is None:
            self.logger.info("INSERT query detected but insert_warning is None - generating now")
            user_question = request.question if hasattr(request, 'question') else ''
            insert_warning = await _maybe_generate_insert_warning_safe(
                generated_query,
                schema,
                user_question,
                self.logger,
                conn_request
            )
            if insert_warning:
                self.logger.info(f"Generated insert_warning: has_warning={insert_warning.get('has_warning')}, "
                               f"missing_columns={len(insert_warning.get('missing_columns', []))}")

        # Check for Elasticsearch operations
        is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert = self._check_elasticsearch_operations(
            conn_request, generated_query
        )

        # Check for Elasticsearch CREATE INDEX operation
        is_elasticsearch_create_index = self._check_elasticsearch_create_index(conn_request, generated_query)

        # Get impact analysis
        impact_analysis = self._get_impact_analysis(
            is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert,
            query_upper, generated_query, conn_request, schema
        )

        # For CREATE INDEX, ensure warnings are only shown if they exist
        if is_elasticsearch_create_index:
            # Don't force warnings for CREATE INDEX, only show if they exist
            if not impact_analysis.get('warnings'):
                impact_analysis['warnings'] = []

        # Calculate processing time
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        # Build response
        warning_msg, _ = self._build_warning_message(
            is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert,
            query_upper, impact_analysis, is_elasticsearch_create_index
        )

        # For CREATE INDEX, ensure we always have a warning message
        if is_elasticsearch_create_index and not warning_msg:
            warning_msg = WARNING_CREATE_INDEX_CANNOT_EXECUTE

        # Enhance warning message with INSERT validator details if available
        # Log for debugging
        if query_upper.startswith('INSERT'):
            self.logger.info(f"INSERT query detected. insert_warning present: {insert_warning is not None}")
            if insert_warning:
                self.logger.info(f"insert_warning.has_warning: {insert_warning.get('has_warning')}, "
                               f"missing_columns: {len(insert_warning.get('missing_columns', []))}")
        
        if insert_warning and insert_warning.get('has_warning') and insert_warning.get('warning_message'):
            # For INSERT queries, incorporate the detailed INSERT warning
            if query_upper.startswith('INSERT'):
                # Combine the safety message with INSERT warning details
                insert_warning_msg = insert_warning.get('warning_message', '')
                if insert_warning_msg:
                    # Prepend INSERT warning details to the safety message
                    warning_msg = f"{warning_msg}\n\n{insert_warning_msg}" if warning_msg else insert_warning_msg
                    self.logger.info("INSERT warning details added to warning_message")

        response_data = await self._build_safety_response_data(
            generated_query, explanation, warning_msg, impact_analysis,
            request, conn_request, schema, processing_time_ms, insert_warning, is_elasticsearch_create_index
        )

        # For CREATE INDEX, block execution through query executor (needs special handling)
        # But show the query so user can use it with Elasticsearch API directly
        if is_elasticsearch_create_index:
            response_data["execution_blocked"] = True  # Block execution through query executor
            response_data["safety_warning"] = True  # Always show warning for CREATE INDEX
            response_data["warning_message"] = warning_msg  # Ensure warning is always set

        # Build final message
        if is_elasticsearch_create_index:
            if warning_msg:
                message = INFO_CREATE_INDEX_GENERATED_TEMPLATE.format(warning=warning_msg)
            else:
                message = WARNING_CREATE_INDEX_GENERATED
        else:
            message = self._build_safety_message(
                is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert, impact_analysis
            )

        return DetailedResponse(
            success=True,
            message=message,
            data=response_data
        )

    def _analyze_neo4j_query_details(self, generated_query: str) -> Dict[str, Any]:
        """
        Analyze Neo4j query to extract details for impact analysis.
        
        Args:
            generated_query (str): The Cypher query.
            
        Returns:
            Dict with query details: node_labels, properties, where_conditions, has_where
        """
        details = {
            'node_labels': [],
            'properties': [],
            'where_conditions': [],
            'has_where': False,
            'has_match_conditions': False,
            'variable_name': None,
            'match_pattern': None
        }

        # Extract node labels from MATCH, CREATE, MERGE clauses
        # Pattern: (var:Label) or (var:Label {prop: val})
        label_pattern = r'(?:MATCH|CREATE|MERGE)\s+\([^:]*:([A-Za-z_]\w*)'
        labels = re.findall(label_pattern, generated_query, re.IGNORECASE)
        details['node_labels'] = list(set(labels)) if labels else []

        # Extract variable name from first MATCH/CREATE/MERGE
        var_match = re.search(r'(?:MATCH|CREATE|MERGE)\s+\(([A-Za-z_]\w*)', generated_query, re.IGNORECASE)
        if var_match:
            details['variable_name'] = var_match.group(1)

        # Check for conditions in MATCH clause: MATCH (var:Label {prop: value})
        # This is equivalent to a WHERE clause
        match_with_conditions = re.search(r'MATCH\s+\([^)]*\{([^}]+)\}', generated_query, re.IGNORECASE)
        if match_with_conditions:
            details['has_match_conditions'] = True
            details['has_where'] = True
            conditions_str = match_with_conditions.group(1)
            # Extract property: value pairs
            # Pattern: prop: 'value' or prop: value
            conditions = re.findall(r'(\w+)\s*:\s*([^\s,}]+)', conditions_str, re.IGNORECASE)
            for prop, val in conditions[:3]:  # Limit to first 3
                # Clean up value (remove quotes)
                clean_val = val.strip("'\"")
                details['where_conditions'].append(f"{prop} = {clean_val}")
            details['match_pattern'] = match_with_conditions.group(0)

        # Extract explicit WHERE conditions (if not already found in MATCH)
        if not details['has_match_conditions']:
            where_match = re.search(r'\bWHERE\s+(.+?)(?=\s+(?:SET|DELETE|REMOVE|RETURN|$))', generated_query,
                                    re.IGNORECASE | re.DOTALL)
            if where_match:
                details['has_where'] = True
                where_clause = where_match.group(1).strip()
                # Extract simple conditions (var.prop = value or var.prop: value)
                conditions = re.findall(r'(\w+\.\w+\s*[=:]\s*[^\s,]+)', where_clause, re.IGNORECASE)
                details['where_conditions'].extend(conditions[:3])  # Limit to first 3 for display

        # Extract properties from CREATE/MERGE with initial values
        create_props_match = re.search(r'(?:CREATE|MERGE)\s+\([^)]*\{([^}]+)\}', generated_query, re.IGNORECASE)
        if create_props_match:
            props_str = create_props_match.group(1)
            props = re.findall(r'(\w+)\s*:', props_str, re.IGNORECASE)
            details['properties'].extend(props)

        # Extract properties from SET clause
        set_match = re.search(r'\bSET\s+(.+?)(?=\s+RETURN\b|\s*$)', generated_query, re.IGNORECASE | re.DOTALL)
        if set_match and details['variable_name']:
            set_clause = set_match.group(1)
            prop_pattern = rf'{re.escape(details["variable_name"])}\.([A-Za-z_][A-Za-z0-9_]*)'
            set_props = re.findall(prop_pattern, set_clause, re.IGNORECASE)
            details['properties'].extend(set_props)

        details['properties'] = list(set(details['properties']))
        return details

    def _get_neo4j_affected_count(self, generated_query: str, conn_request: DatabaseConnectionRequest) -> Optional[int]:
        """
        Get actual count of nodes that would be affected by the query.
        
        Args:
            generated_query (str): The Cypher query.
            conn_request (DatabaseConnectionRequest): Database connection request.
        
        Returns:
            Optional[int]: Count of affected nodes, or None if count cannot be determined.
        """
        try:
            query_upper = generated_query.upper()

            # Only count for queries with MATCH clauses (not CREATE without MATCH)
            if 'MATCH' not in query_upper and 'MERGE' not in query_upper:
                # For CREATE without MATCH, it's typically 1 node
                if query_upper.startswith('CREATE'):
                    return 1
                return None

            # Build count query from the MATCH part
            # Extract the MATCH clause and conditions
            match_pattern = None
            var_name = 'n'  # Default variable name

            if 'MATCH' in query_upper:
                # Extract MATCH clause: MATCH (var:Label {conditions})
                # The pattern [^)]+ matches everything until the closing parenthesis
                # This works for both: (var:Label) and (var:Label {prop: value})
                match_match = re.search(r'MATCH\s+(\([^)]+\))', generated_query, re.IGNORECASE)
                if match_match:
                    match_pattern = match_match.group(1)
                    # Extract variable name
                    var_match = re.search(r'\((\w+)', match_pattern, re.IGNORECASE)
                    if var_match:
                        var_name = var_match.group(1)
            elif 'MERGE' in query_upper:
                # Extract MERGE clause
                merge_match = re.search(r'MERGE\s+(\([^)]+\))', generated_query, re.IGNORECASE)
                if merge_match:
                    match_pattern = merge_match.group(1)
                    var_match = re.search(r'\((\w+)', match_pattern, re.IGNORECASE)
                    if var_match:
                        var_name = var_match.group(1)

            if not match_pattern:
                return None

            # Build count query - use the same MATCH pattern
            count_query = f"MATCH {match_pattern} RETURN count({var_name}) as count"

            # Execute count query
            neo4j_service = Neo4jService()
            driver = neo4j_service._create_driver(conn_request)

            try:
                database_name = conn_request.database if conn_request.database else 'neo4j'
                database_name = database_name.replace(' ', '_')

                with driver.session(database=database_name) as session:
                    result = session.run(count_query)
                    record = result.single()
                    if record:
                        count = record.get('count', 0)
                        self.logger.info(f"Neo4j count query result: {count} nodes would be affected")
                        return count
            finally:
                driver.close()

        except Exception as e:
            self.logger.warning(f"Could not get Neo4j affected count: {str(e)}")
            return None

        return None

    def _determine_risk_level(self, operation_type: str, query_details: Dict[str, Any]) -> str:
        """
        Determine risk level based on operation type and query details.
        
        Args:
            operation_type (str): Type of operation (CREATE, SET, DELETE, etc.).
            query_details (Dict[str, Any]): Query analysis details.
        
        Returns:
            str: Risk level: LOW, MEDIUM, or HIGH.
        """
        # Check both WHERE clause and MATCH conditions
        has_condition = query_details.get('has_where') or query_details.get('has_match_conditions')

        if operation_type == "DETACH DELETE":
            return "HIGH"
        elif operation_type == "DELETE":
            if not has_condition:
                return "HIGH"
            return "MEDIUM"
        elif operation_type == "REMOVE":
            if not has_condition:
                return "MEDIUM"
            return "LOW"
        elif operation_type == "SET":
            if not has_condition:
                return "MEDIUM"
            return "LOW"
        elif operation_type == "MERGE":
            return "LOW"
        elif operation_type == "CREATE":
            return "LOW"
        return "MEDIUM"

    def _analyze_neo4j_set_properties(self, generated_query: str, schema: Dict) -> Dict[str, Any]:
        """
        Analyze Neo4j SET query to check if properties being set exist in schema.
        
        Args:
            generated_query (str): The Cypher query.
            schema (Dict): Database schema with node labels and properties.
        
        Returns:
            Optional[Dict[str, Any]]: Dict with warning information if new properties detected, None otherwise.
        """
        # Extract SET clause: SET p.property = value or SET p.property1 = value1, p.property2 = value2
        # Pattern: Match SET followed by assignments until RETURN or end of query
        set_match = re.search(r'\bSET\s+(.+?)(?=\s+RETURN\b|\s*$)', generated_query, re.IGNORECASE | re.DOTALL)
        if not set_match:
            return None

        set_clause = set_match.group(1).strip()

        # Extract node label from MATCH clause: MATCH (p:LABEL) or MATCH (var:LABEL {prop: val})
        match_label = re.search(r'MATCH\s+\([^:]*:([A-Za-z_]\w*)', generated_query, re.IGNORECASE)
        if not match_label:
            return None

        node_label = match_label.group(1)

        # Extract variable name (e.g., 'p' from MATCH (p:PLAYER))
        var_match = re.search(r'MATCH\s+\(([A-Za-z_]\w*):', generated_query, re.IGNORECASE)
        variable_name = var_match.group(1) if var_match else 'n'

        # Extract properties being set: p.property = value
        # Pattern: variable.property = value or variable.property=value
        property_pattern = rf'{re.escape(variable_name)}\.([A-Za-z_][A-Za-z0-9_]*)\s*='
        properties_being_set = set(re.findall(property_pattern, set_clause, re.IGNORECASE))

        if not properties_being_set:
            return None

        # Get schema properties for this node label
        schema_nodes = schema.get('nodes', {}) if isinstance(schema, dict) else {}
        node_schema = schema_nodes.get(node_label, {})
        schema_properties = set()

        if isinstance(node_schema, dict) and 'columns' in node_schema:
            # Extract property names from schema
            for col in node_schema['columns']:
                if isinstance(col, dict):
                    prop_name = col.get('column_name') or col.get('name')
                    if prop_name:
                        schema_properties.add(prop_name.lower())
                elif isinstance(col, str):
                    schema_properties.add(col.lower())

        # Find properties not in schema
        new_properties = [
            prop for prop in properties_being_set
            if prop.lower() not in schema_properties
        ]

        if not new_properties:
            return None

        # Get existing schema properties for display
        existing_props = list(properties_being_set - set(new_properties))

        # Generate enhanced warning
        warning_message = (
                WARNING_SCHEMA_CHANGE_DETECTED_HEADER +
                f"This SET operation will add NEW properties to {node_label} nodes that are not in the current schema:\n\n"
        )

        for prop in new_properties:
            warning_message += f"  • {prop} (new property)\n"

        if existing_props:
            warning_message += f"\n📋 Properties already in schema for {node_label}:\n"
            for prop in existing_props[:5]:  # Limit to first 5
                warning_message += f"  • {prop}\n"
            if len(existing_props) > 5:
                warning_message += f"  ... and {len(existing_props) - 5} more\n"

        warning_message += (
                f"\n🔍 Impact:\n"
                f"  • The property '{new_properties[0] if new_properties else 'unknown'}' will be added to matching nodes\n"
                f"  • Neo4j allows dynamic schema, but this may indicate:\n"
                f"    - A typo in the property name\n"
                f"    - A new property that should be added to the schema\n"
                f"    - An unintended property addition\n" +
                WARNING_PLEASE_VERIFY + "\n" +
                f"  ✓ Is '{new_properties[0] if new_properties else 'property'}' the correct property name?\n"
                f"  ✓ Should this property be added to the schema?\n"
                f"  ✓ Are you intentionally adding a new property?\n"
                f"\nNeo4j allows adding new properties dynamically, but please verify this is intentional.\n"
        )

        return {
            'has_warning': True,
            'warning_type': 'new_properties',
            'warning_message': warning_message,
            'node_label': node_label,
            'new_properties': new_properties,
            'existing_properties': list(properties_being_set - set(new_properties)),
            'schema_properties': list(schema_properties)
        }

    def handle_neo4j_write_warning(
            self,
            generated_query: str,
            explanation: str,
            start_time,
            insert_warning=None,
            schema: Dict = None,
            conn_request: DatabaseConnectionRequest = None
    ) -> DetailedResponse:
        """
        Handle Neo4j write operations with warning and confirmation requirement.
        
        Args:
            generated_query (str): Generated Cypher query.
            explanation (str): Query explanation.
            start_time (float): Start time for processing time calculation.
            insert_warning (Optional[Dict[str, Any]]): INSERT warning information if applicable.
            schema (Optional[Dict[str, Any]]): Database schema information.
            conn_request (Optional[DatabaseConnectionRequest]): Database connection request.
        
        Returns:
            DetailedResponse: Response with warning and requires_confirmation flag.
        
        Note:
            Unlike handle_safety_block, this allows execution after user confirmation.
            Returns a warning response with requires_confirmation flag set to true.
        """
        query_upper = generated_query.strip().upper()
        self.logger.info(f"Neo4j write operation detected: {query_upper[:50]}...")

        # Determine operation type with proper priority:
        # DETACH DELETE → DELETE → MERGE → CREATE → SET → REMOVE
        operation_type = "CREATE"  # Default fallback

        # Check in order of specificity (most specific first)
        if re.search(r'\bDETACH\s+DELETE\b', query_upper) or query_upper.startswith("DETACH"):
            operation_type = "DETACH DELETE"
        elif query_upper.startswith("DELETE") or re.search(r'\bDELETE\b', query_upper):
            operation_type = "DELETE"
        elif query_upper.startswith("MERGE") or re.search(r'\bMERGE\b', query_upper):
            operation_type = "MERGE"
        elif query_upper.startswith("CREATE") or re.search(r'\bCREATE\b', query_upper):
            operation_type = "CREATE"
        elif query_upper.startswith("SET") or re.search(r'\bSET\b', query_upper):
            operation_type = "SET"
        elif query_upper.startswith("REMOVE") or re.search(r'\bREMOVE\b', query_upper):
            operation_type = "REMOVE"

        # Analyze query details for impact assessment
        query_details = self._analyze_neo4j_query_details(generated_query)
        risk_level = self._determine_risk_level(operation_type, query_details)

        # Get actual count of affected nodes if connection is available
        # Check both WHERE clause and MATCH conditions
        actual_count = None
        if conn_request and (query_details.get('has_where') or query_details.get('has_match_conditions')):
            try:
                actual_count = self._get_neo4j_affected_count(generated_query, conn_request)
            except Exception as e:
                self.logger.warning(f"Could not get actual count: {str(e)}")

        # Check for new properties in SET operations
        set_warning = None
        if operation_type == "SET" and schema:
            set_warning = self._analyze_neo4j_set_properties(generated_query, schema)

        # Build enhanced warning message
        warning_message = WARNING_NEO4J_OPERATION_CONFIRMATION.format(operation_type=operation_type)
        warning_message += f"Operation Type: {operation_type}\n"

        # Add impact description
        if operation_type == "SET":
            warning_message += "Impact: Will modify existing nodes in your Neo4j database\n\n"
        elif operation_type == "REMOVE":
            warning_message += "Impact: Will remove properties from nodes in your Neo4j database\n\n"
        elif operation_type == "DETACH DELETE":
            warning_message += "Impact: Will permanently delete nodes AND their relationships\n\n"
        elif operation_type == "DELETE":
            warning_message += "Impact: Will permanently delete nodes from your Neo4j database\n\n"
        elif operation_type == "MERGE":
            warning_message += "Impact: Will create new nodes or update existing ones\n\n"
        else:  # CREATE
            warning_message += "Impact: Will create new nodes in your Neo4j database\n\n"

        # Add estimated impact section
        warning_message += "📊 Estimated Impact:\n"

        # Use actual count if available, otherwise estimate
        if actual_count is not None:
            estimated_count = f"{actual_count} node(s)"
        elif operation_type == "CREATE":
            estimated_count = "~1 node(s)"
        elif query_details.get('has_where') or query_details.get('has_match_conditions'):
            estimated_count = "~1 node(s) (estimated)"
        else:
            estimated_count = "Multiple (all matching nodes)"

        warning_message += f"  • Nodes to be affected: {estimated_count}\n"

        # Add node labels
        if query_details.get('node_labels'):
            labels_str = ", ".join(query_details['node_labels'])
            warning_message += f"  • Node label(s): {labels_str}\n"

        # Add properties information
        if query_details.get('properties'):
            props_str = ", ".join(query_details['properties'][:5])
            if len(query_details['properties']) > 5:
                props_str += f" (+{len(query_details['properties']) - 5} more)"
            if operation_type == "SET":
                warning_message += f"  • Properties being modified: {props_str}\n"
            elif operation_type == "REMOVE":
                warning_message += f"  • Properties to be removed: {props_str}\n"
            elif operation_type in ["CREATE", "MERGE"]:
                warning_message += f"  • Properties being set: {props_str}\n"

        # Add WHERE condition info (check both MATCH conditions and WHERE clause)
        if query_details.get('where_conditions'):
            conditions_str = ", ".join(query_details['where_conditions'][:2])
            if query_details.get('has_match_conditions'):
                warning_message += f"  • Matching condition (in MATCH): {conditions_str}\n"
            else:
                warning_message += f"  • Matching condition: {conditions_str}\n"
        elif not query_details.get('has_where') and not query_details.get(
                'has_match_conditions') and operation_type in ["SET", "REMOVE", "DELETE"]:
            warning_message += WARNING_NO_WHERE_CLAUSE_AFFECT_ALL_NODES

        # Add relationship impact for DELETE
        if operation_type == "DELETE":
            warning_message += WARNING_RELATIONSHIPS_WILL_BE_DELETED
        elif operation_type == "DETACH DELETE":
            warning_message += f"  • Relationships to be deleted: All connected relationships\n"

        warning_message += "\n"

        # Add query details
        warning_message += WARNING_QUERY_DETAILS_HEADER
        # Format query with line breaks for readability
        formatted_query = generated_query.replace(" MATCH ", "\n  MATCH ").replace(" SET ", "\n  SET ").replace(
            " DELETE ", "\n  DELETE ").replace(" RETURN ", "\n  RETURN ").replace(" MERGE ", "\n  MERGE ").replace(
            " CREATE ", "\n  CREATE ").replace(" WHERE ", "\n  WHERE ")
        warning_message += f"  {formatted_query}\n\n"

        # Add what will happen section
        warning_message += "🔍 What will happen:\n"
        if operation_type == "CREATE":
            if query_details.get('node_labels'):
                warning_message += f"  • A new {query_details['node_labels'][0]} node will be created\n"
            if query_details.get('properties'):
                props_list = ", ".join([f"{p}=..." for p in query_details['properties'][:3]])
                warning_message += f"  • Properties: {props_list}\n"
            warning_message += "  • The node will be returned after creation\n"
        elif operation_type == "SET":
            if query_details.get('properties'):
                prop = query_details['properties'][0]
                warning_message += f"  • Property '{prop}' will be modified\n"
            if query_details.get('where_conditions') or query_details.get('has_match_conditions'):
                if actual_count is not None:
                    warning_message += f"  • {actual_count} node(s) matching the condition will be affected\n"
                else:
                    warning_message += f"  • Only nodes matching the condition will be affected\n"
            elif not query_details.get('has_where') and not query_details.get('has_match_conditions'):
                warning_message += WARNING_ALL_NODES_WILL_BE_AFFECTED
        elif operation_type == "DELETE":
            warning_message += f"  • The node(s) matching the condition will be permanently deleted\n"
            warning_message += f"  • Any relationships connected to these nodes will become orphaned\n"
            warning_message += f"  • {WARNING_ACTION_CANNOT_BE_UNDONE}\n"
        elif operation_type == "DETACH DELETE":
            warning_message += f"  • The node(s) matching the condition will be permanently deleted\n"
            warning_message += f"  • ALL relationships connected to these nodes will be deleted\n"
            warning_message += f"  • {WARNING_ACTION_CANNOT_BE_UNDONE}\n"
        elif operation_type == "MERGE":
            warning_message += f"  • If a matching node exists: it will be updated\n"
            warning_message += f"  • If no matching node exists: a new node will be created\n"
            warning_message += f"  • This is an atomic operation (create or update, not both)\n"
        elif operation_type == "REMOVE":
            if query_details.get('properties'):
                prop = query_details['properties'][0]
                warning_message += f"  • The '{prop}' property will be removed from matching nodes\n"
            warning_message += f"  • Nodes themselves will not be deleted, only the property\n"
            if not query_details.get('has_where'):
                warning_message += f"  • {WARNING_NO_WHERE_CLAUSE_NEO4J}"

        warning_message += "\n"

        # Add risk level
        risk_emoji = "🟢" if risk_level == "LOW" else "🟡" if risk_level == "MEDIUM" else "🔴"
        warning_message += WARNING_RISK_LEVEL_TEMPLATE.format(risk_emoji=risk_emoji, risk_level=risk_level)

        if operation_type == "DELETE" and not query_details.get('has_where'):
            warning_message += " (Bulk deletion without WHERE clause)"
        elif operation_type in ["SET", "REMOVE"] and not query_details.get('has_where'):
            warning_message += " (Bulk operation without WHERE clause)"
        elif operation_type == "DETACH DELETE":
            warning_message += " (Deletes node and all relationships - irreversible)"
        warning_message += "\n\n"

        # Add suggestions for dangerous operations
        if operation_type == "DELETE" and not query_details.get('has_where'):
            warning_message += SUGGESTION_ADD_WHERE_CLAUSE
            warning_message += "  MATCH (n:Label) WHERE <condition> DELETE n\n\n"
        elif operation_type == "DELETE":
            warning_message += SUGGESTION_DELETE_RELATIONSHIPS
            warning_message += "  MATCH (n:Label) WHERE <condition> DETACH DELETE n\n\n"
        elif operation_type in ["SET", "REMOVE"] and not query_details.get('has_where'):
            warning_message += SUGGESTION_ADD_WHERE_CLAUSE
            warning_message += "  MATCH (n:Label) WHERE <condition> SET/REMOVE ...\n\n"

        # Add new properties warning if detected
        if set_warning and set_warning.get('has_warning'):
            warning_message += f"{set_warning['warning_message']}\n\n"

        warning_message += "Click 'Execute Query' to proceed with this operation."

        # Calculate processing time
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        # Build response data similar to safety block but with requires_confirmation
        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": False,  # Not blocked, but requires confirmation
            "requires_confirmation": True,  # Key flag for frontend
            "warning_message": warning_message,
            "operation_type": operation_type,
            "database_type": "neo4j",
            "processing_time_ms": processing_time_ms
        }

        # Add insert warning if present
        if insert_warning:
            response_data["insert_warning"] = insert_warning

        # Add SET warning if new properties detected
        if set_warning and set_warning.get('has_warning'):
            response_data["set_warning"] = set_warning

        message = WARNING_NEO4J_OPERATION_REQUIRES_CONFIRMATION.format(operation_type=operation_type)

        return DetailedResponse(
            success=True,
            message=message,
            data=response_data
        )

    def handle_update_warning(
            self,
            generated_query: str,
            conn_request: DatabaseConnectionRequest,
            schema: Dict,
            explanation: str,
            request,
            start_time,
            insert_warning=None
    ) -> DetailedResponse:
        """
        Handle UPDATE queries with warning and confirmation requirement.
        
        Args:
            generated_query (str): Generated SQL UPDATE query.
            conn_request (DatabaseConnectionRequest): Database connection request.
            schema (Dict[str, Any]): Database schema information.
            explanation (str): Query explanation.
            request (Any): Request object.
            start_time (float): Start time for processing time calculation.
            insert_warning (Optional[Dict[str, Any]]): INSERT warning information if applicable.
        
        Returns:
            DetailedResponse: Response with warning and requires_confirmation flag.
        
        Note:
            Similar to handle_neo4j_write_warning, this allows execution after user confirmation.
            Returns a warning response with requires_confirmation flag set to true.
        """
        query_upper = generated_query.strip().upper()
        self.logger.info(f"UPDATE operation detected: {query_upper[:50]}...")

        # Get impact analysis for UPDATE
        query_impact_analyzer = QueryImpactAnalyzer()
        impact_analysis = query_impact_analyzer.analyze_update_impact(
            sql_query=generated_query,
            connection_request=conn_request,
            schema=schema
        )

        # Build warning message
        warning_message = (
                WARNING_UPDATE_OPERATION_DETECTED_HEADER_ALT + \
                f"This query will modify existing data in your database.\n"
                f"Please review the query carefully before executing.\n\n"
                f"Query: {generated_query}\n\n"
        )

        if impact_analysis.get("affected_rows_estimate"):
            warning_message += f"Estimated affected rows: {impact_analysis.get('affected_rows_estimate')}\n\n"

        if not impact_analysis.get("has_where_clause"):
            warning_message += WARNING_NO_WHERE_CLAUSE_UPDATE

        warning_message += "Click 'Execute Query' to proceed with this operation."

        # Calculate processing time
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        # Build response data with requires_confirmation
        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": False,  # Not blocked, but requires confirmation
            "requires_confirmation": True,  # Key flag for frontend
            "warning_message": warning_message,
            "operation_type": "UPDATE",
            "database_type": conn_request.database_type,
            "processing_time_ms": processing_time_ms,
            "impact_analysis": impact_analysis,
            "update_analysis": impact_analysis  # For compatibility
        }

        # Add insert warning if present
        if insert_warning:
            response_data["insert_warning"] = insert_warning

        message = WARNING_UPDATE_REQUIRES_CONFIRMATION

        return DetailedResponse(
            success=True,
            message=message,
            data=response_data
        )

    def _check_elasticsearch_operations(self, conn_request: DatabaseConnectionRequest,
                                        generated_query: str) -> Tuple[bool, bool, bool]:
        """
        Check if query is Elasticsearch DELETE, UPDATE, or INSERT operation.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request.
            generated_query (str): Generated Elasticsearch query JSON string.
        
        Returns:
            Tuple[bool, bool, bool]: (is_delete, is_update, is_insert).
        """
        is_elasticsearch_delete = False
        is_elasticsearch_update = False
        is_elasticsearch_insert = False

        if conn_request.database_type == "elasticsearch":
            try:
                query_dict = json.loads(generated_query)
                if "delete_by_query" in query_dict:
                    is_elasticsearch_delete = True
                    self.logger.info("Elasticsearch DELETE query detected - providing preview only")
                elif "update_by_query" in query_dict or "script" in query_dict:
                    is_elasticsearch_update = True
                    self.logger.info("Elasticsearch UPDATE query detected - providing preview only")
                elif "insert_by_query" in query_dict:
                    # New format: insert_by_query wrapper (similar to delete_by_query)
                    is_elasticsearch_insert = True
                    self.logger.info("Elasticsearch INSERT query detected (insert_by_query format) - providing preview with execute option")
                elif "doc" in query_dict or "document" in query_dict or "body" in query_dict:
                    # Legacy format: Check if "body" contains data (INSERT) or mappings/settings (CREATE INDEX)
                    if "body" in query_dict:
                        body = query_dict.get("body", {})
                        if isinstance(body, dict):
                            # If body has mappings or settings, it's CREATE INDEX, not INSERT
                            if "mappings" in body or "settings" in body:
                                pass  # Not INSERT, continue checking
                            else:
                                # Body has data fields, this is INSERT
                                is_elasticsearch_insert = True
                                self.logger.info(
                                    "Elasticsearch INSERT query detected (body format) - providing preview with execute option")
                    else:
                        # Has doc/document, this is INSERT (legacy format)
                        is_elasticsearch_insert = True
                        self.logger.info("Elasticsearch INSERT query detected (legacy format) - providing preview with execute option")
            except json.JSONDecodeError:
                pass

        return is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert

    def _check_elasticsearch_create_index(self, conn_request: DatabaseConnectionRequest,
                                          generated_query: str) -> bool:
        """
        Check if query is Elasticsearch CREATE INDEX operation.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request.
            generated_query (str): Generated Elasticsearch query JSON string.
        
        Returns:
            bool: True if CREATE INDEX operation detected, False otherwise.
        """
        if conn_request.database_type != "elasticsearch":
            return False

        query_lower = str(generated_query).lower()
        query_upper = str(generated_query).upper()

        try:
            payload = json.loads(generated_query)
            if isinstance(payload, dict):
                # First check if this is an INSERT operation - if so, it's not CREATE INDEX
                is_insert = self._check_elasticsearch_operations(conn_request, generated_query)[2]
                if is_insert:
                    return False

                # Now check for CREATE INDEX signals
                if _es_create_index_json_signals(payload, query_lower, self.logger):
                    return True
        except (json.JSONDecodeError, TypeError):
            pass

        return _es_create_index_text_signals(query_lower, query_upper, self.logger)

    def _get_impact_analysis(self, is_elasticsearch_delete: bool, is_elasticsearch_update: bool,
                             is_elasticsearch_insert: bool,
                             query_upper: str, generated_query: str,
                             conn_request: DatabaseConnectionRequest, schema: Dict) -> Dict[str, Any]:
        """
        Get impact analysis based on query type.
        
        Args:
            is_elasticsearch_delete (bool): Whether query is Elasticsearch DELETE.
            is_elasticsearch_update (bool): Whether query is Elasticsearch UPDATE.
            is_elasticsearch_insert (bool): Whether query is Elasticsearch INSERT.
            query_upper (str): Uppercase query string.
            generated_query (str): Generated query string.
            conn_request (DatabaseConnectionRequest): Database connection request.
            schema (Dict): Database schema information.
        
        Returns:
            Dict[str, Any]: Impact analysis dictionary.
        """
        if is_elasticsearch_delete:
            return self._analyze_elasticsearch_delete_impact(generated_query, conn_request)
        elif is_elasticsearch_update:
            return self._analyze_elasticsearch_update_impact(generated_query, conn_request)
        elif is_elasticsearch_insert:
            return self._analyze_elasticsearch_insert_impact(generated_query, conn_request)
        else:
            return self._analyze_query_impact(query_upper, generated_query, conn_request, schema)

    def _build_warning_message(self, is_elasticsearch_delete: bool, is_elasticsearch_update: bool,
                               is_elasticsearch_insert: bool,
                               query_upper: str, impact_analysis: Dict, is_elasticsearch_create_index: bool = False) -> \
    Tuple[str, str]:
        """
        Build warning message based on operation type.
        
        Args:
            is_elasticsearch_delete (bool): Whether query is Elasticsearch DELETE.
            is_elasticsearch_update (bool): Whether query is Elasticsearch UPDATE.
            is_elasticsearch_insert (bool): Whether query is Elasticsearch INSERT.
            query_upper (str): Uppercase query string.
            impact_analysis (Dict): Impact analysis dictionary.
            is_elasticsearch_create_index (bool): Whether query is CREATE INDEX.
        
        Returns:
            Tuple[str, str]: (warning_message, operation_type).
        """
        if is_elasticsearch_delete:
            return (WARNING_DELETE_PREVIEW_ONLY, "DELETE")
        elif is_elasticsearch_update:
            return (WARNING_UPDATE_PREVIEW_ONLY, "UPDATE")
        elif is_elasticsearch_insert:
            return (WARNING_INSERT_PREVIEW_ONLY, "INSERT")
        elif is_elasticsearch_create_index:
            # For CREATE INDEX, always show a warning (even if impact_analysis has no warnings)
            warnings = impact_analysis.get('warnings', [])
            default_warning = WARNING_CREATE_INDEX_CANNOT_EXECUTE

            if warnings:
                warning_text = default_warning + "\n" + "\n".join(
                    [WARNING_IMPACT_ANALYSIS_PREFIX.format(warning=w) for w in warnings])
                return (warning_text, "CREATE INDEX")
            # No warnings from impact analysis, but still show default warning
            return (default_warning, "CREATE INDEX")
        else:
            operation = query_upper.split()[0]
            # Import directly to avoid potential circular import issues
            from app.apis.query_generation.utils.messages import build_impact_warning_message
            return (build_impact_warning_message(operation, impact_analysis), operation)

    async def _build_safety_response_data(self, generated_query: str, explanation: str,
                                    warning_msg: str, impact_analysis: Dict,
                                    request, conn_request: DatabaseConnectionRequest,
                                    schema: Dict, processing_time_ms: int,
                                    insert_warning: Optional[Dict], is_elasticsearch_create_index: bool = False) -> \
    Dict[str, Any]:
        """
        Build response data for safety-blocked queries.
        
        Args:
            generated_query (str): Generated SQL query.
            explanation (str): Query explanation.
            warning_msg (str): Warning message.
            impact_analysis (Dict[str, Any]): Impact analysis dictionary.
            request (Any): Request object.
            conn_request (DatabaseConnectionRequest): Database connection request.
            schema (Dict[str, Any]): Database schema information.
            processing_time_ms (int): Processing time in milliseconds.
            insert_warning (Optional[Dict[str, Any]]): INSERT warning information if applicable.
            is_elasticsearch_create_index (bool): Whether query is CREATE INDEX.
        
        Returns:
            Dict[str, Any]: Response data dictionary.
        """
        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "safety_warning": True,
            "execution_blocked": True,
            "warning_message": warning_msg if warning_msg else None,  # Set to None if empty
            "impact_analysis": impact_analysis,
            "provider": request.provider if isinstance(request.provider, str) else request.provider.value,
            "processing_time_ms": processing_time_ms,
            "database_type": conn_request.database_type,
            "schema": schema
        }

        # For CREATE INDEX, only show warning_message if warnings exist
        if is_elasticsearch_create_index:
            response_data["warning_message"] = warning_msg if warning_msg else None

        # Always include insert_warning if provided (even if has_warning=False, it contains useful schema info)
        # For INSERT queries, always try to generate insert_warning if not provided
        query_upper_for_insert = generated_query.strip().upper()
        if query_upper_for_insert.startswith('INSERT') and insert_warning is None:
            # Generate insert_warning on the fly if missing
            from app.apis.query_generation.services.generation.engine import _maybe_generate_insert_warning_safe
            insert_warning = await _maybe_generate_insert_warning_safe(
                generated_query,
                schema,
                request.question if hasattr(request, 'question') else '',
                self.logger,
                conn_request
            )
            if insert_warning:
                self.logger.info("Generated insert_warning on the fly in _build_safety_response_data")
        
        if insert_warning is not None:
            response_data["insert_warning"] = insert_warning
            # Also enhance warning_message if insert_warning has details
            if insert_warning.get('has_warning') and insert_warning.get('warning_message'):
                insert_warning_msg = insert_warning.get('warning_message', '')
                if insert_warning_msg and query_upper_for_insert.startswith('INSERT'):
                    # Ensure INSERT warning is in warning_message
                    if insert_warning_msg not in response_data.get('warning_message', ''):
                        current_warning = response_data.get('warning_message', '')
                        response_data['warning_message'] = f"{current_warning}\n\n{insert_warning_msg}" if current_warning else insert_warning_msg

        return response_data

    def _build_safety_message(self, is_elasticsearch_delete: bool,
                              is_elasticsearch_update: bool, is_elasticsearch_insert: bool,
                              impact_analysis: Dict) -> str:
        """Build final message for safety-blocked queries.
        
        Args:
            is_elasticsearch_delete (bool): Whether this is a DELETE operation
            is_elasticsearch_update (bool): Whether this is an UPDATE operation
            is_elasticsearch_insert (bool): Whether this is an INSERT operation
            impact_analysis (Dict): Impact analysis dictionary with estimated_affected count
            
        Returns:
            str: Safety warning message for the operation
        """
        if is_elasticsearch_delete:
            affected_count = impact_analysis.get("estimated_affected", 0)
            if affected_count > 0:
                return f"🔒 DELETE query generated - Preview shows {affected_count} document(s) would be affected. No data will be deleted for safety."
            return "🔒 DELETE query generated - No matching documents found. No data will be deleted for safety."

        if is_elasticsearch_update:
            affected_count = impact_analysis.get("estimated_affected", 0)
            if affected_count > 0:
                return WARNING_UPDATE_PREVIEW_WITH_COUNT.format(count=affected_count)
            return WARNING_UPDATE_NO_MATCHING_DOCUMENTS

        if is_elasticsearch_insert:
            return WARNING_INSERT_ELASTICSEARCH_PREVIEW

        return "Query generated successfully but execution blocked for safety"

    def _analyze_query_impact(
            self,
            query_upper: str,
            generated_query: str,
            conn_request: DatabaseConnectionRequest,
            schema: Dict
    ) -> Dict[str, Any]:
        """Analyze query impact based on operation type. Cognitive Complexity: 5
        
        Args:
            query_upper (str): Uppercase SQL query string for operation detection
            generated_query (str): Generated SQL query string
            conn_request (DatabaseConnectionRequest): Database connection request
            schema (Dict): Database schema dictionary
            
        Returns:
            Dict[str, Any]: Impact analysis dictionary with operation details, warnings, and recommendations
        """
        # DDL operations (CREATE, DROP, ALTER, TRUNCATE)
        if query_upper.startswith(("CREATE", "DROP", "ALTER", "TRUNCATE")):
            # DDL queries don't need complex impact analysis, just basic info
            operation = query_upper.split()[0]
            return {
                "analyzed": True,
                "operation": operation,
                "query": generated_query,
                "database_type": conn_request.database_type,
                "warning_level": "HIGH",
                "warnings": [f"{operation} operations modify database structure and are blocked for safety"]
            }

        # DELETE operations
        if query_upper.startswith("DELETE"):
            return query_impact_analyzer.analyze_delete_impact(
                generated_query, conn_request, schema
            )

        # INSERT operations
        if query_upper.startswith("INSERT"):
            return query_impact_analyzer.analyze_insert_impact(
                generated_query, schema
            )

        # UPDATE operations
        return query_impact_analyzer.analyze_update_impact(
            generated_query, conn_request, schema
        )

    def _analyze_elasticsearch_delete_impact(
            self,
            generated_query: str,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Analyze Elasticsearch DELETE query impact and show preview.
        
        Args:
            generated_query (str): Elasticsearch DELETE query JSON string
            conn_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            Dict[str, Any]: Impact analysis dictionary with:
                - operation_type: "DELETE"
                - estimated_affected: Number of documents that would be deleted
                - preview_available: Whether preview data is available
                - safety_score: Safety score (0-100)
                - risk_level: Risk level string
        """
        analysis = {
            "operation_type": "DELETE",
            "target": ELASTICSEARCH_TARGET,
            "estimated_affected": 0,
            "preview_available": True,
            "safety_score": 0,
            "risk_level": "HIGH"
        }

        try:
            # Parse the DELETE query
            query_dict = json.loads(generated_query)
            delete_by_query = query_dict.get("delete_by_query", {})
            inner_query = delete_by_query.get("query", {})

            # Create Elasticsearch service to get preview
            es_service = ElasticsearchService()

            # Try to get the first index from the schema
            index_name = conn_request.database if conn_request.database else "ecommerce_products"

            # Execute search to preview what would be deleted
            search_query = {"query": inner_query}
            data_list, total_count = es_service.execute_elasticsearch_query(
                conn_request,
                index_name,
                search_query,
                page=1,
                limit=10
            )

            analysis["estimated_affected"] = total_count
            analysis["preview_documents"] = data_list[:5]  # Show first 5 documents
            analysis["message"] = f"This DELETE operation would affect approximately {total_count} document(s)."

            # Calculate safety score (0-100)
            if total_count > 1000:
                analysis["safety_score"] = 10
            elif total_count > 100:
                analysis["safety_score"] = 30
            elif total_count > 10:
                analysis["safety_score"] = 50
            else:
                analysis["safety_score"] = 70

            # Set risk level
            if total_count > 100:
                analysis["risk_level"] = "HIGH"
            elif total_count > 10:
                analysis["risk_level"] = "MEDIUM"
            else:
                analysis["risk_level"] = "LOW"

        except Exception:
            self.logger.warning("Could not analyze Elasticsearch DELETE impact")
            analysis["message"] = "Could not analyze the DELETE operation impact."
            analysis["preview_available"] = False

        return analysis

    def _analyze_elasticsearch_insert_impact(
            self,
            generated_query: str,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """
        Analyze Elasticsearch INSERT query impact and show preview.
        
        Args:
            generated_query (str): Generated Elasticsearch INSERT query JSON string.
            conn_request (DatabaseConnectionRequest): Database connection request.
        
        Returns:
            Dict[str, Any]: Impact analysis dictionary with preview information.
        """

        analysis = {
            "operation_type": "INSERT",
            "target": ELASTICSEARCH_TARGET,
            "estimated_affected": 1,  # INSERT affects 1 document
            "preview_available": True,
            "safety_score": 80,  # INSERT is relatively safe
            "risk_level": "LOW"
        }

        try:
            # Parse the INSERT query
            query_dict = json.loads(generated_query)
            document = query_dict.get("doc", query_dict.get("document", {}))

            # Get index name
            index_name = conn_request.database if conn_request.database else "ecommerce_products"

            analysis["document_preview"] = document
            analysis["target_index"] = index_name
            analysis["message"] = f"This INSERT operation will add 1 document to index '{index_name}'."

            # Add document field information
            if document:
                analysis["document_fields"] = list(document.keys())
                analysis["field_count"] = len(document)

            # Calculate safety score (INSERT is generally safe)
            analysis["safety_score"] = 80  # High safety score for INSERT
            analysis["risk_level"] = "LOW"

        except Exception:
            self.logger.warning("Could not analyze Elasticsearch INSERT impact")
            analysis["message"] = "Could not analyze the INSERT operation impact."
            analysis["preview_available"] = False
            analysis["safety_score"] = 60  # Lower score if analysis failed
            analysis["risk_level"] = "MEDIUM"

        return analysis

    def _analyze_elasticsearch_update_impact(
            self,
            generated_query: str,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Analyze Elasticsearch UPDATE query impact and show preview.
        
        Args:
            generated_query (str): Elasticsearch UPDATE query JSON string
            conn_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            Dict[str, Any]: Impact analysis dictionary with:
                - operation_type: "UPDATE"
                - estimated_affected: Number of documents that would be updated
                - preview_available: Whether preview data is available
                - safety_score: Safety score (0-100)
                - risk_level: Risk level string
        """

        analysis = {
            "operation_type": "UPDATE",
            "target": ELASTICSEARCH_TARGET,
            "estimated_affected": 0,
            "preview_available": True,
            "safety_score": 0,
            "risk_level": "HIGH"
        }

        try:
            # Parse the UPDATE query
            query_dict = json.loads(generated_query)

            # Extract the query part
            if "update_by_query" in query_dict:
                update_query = query_dict.get("update_by_query", {})
                inner_query = update_query.get("query", {})
                script_info = update_query.get("script", {})
            elif "script" in query_dict:
                inner_query = query_dict.get("query", {})
                script_info = query_dict.get("script", {})
            else:
                inner_query = {}
                script_info = {}

            # Create Elasticsearch service to get preview
            es_service = ElasticsearchService()

            # Try to get the first index from the schema
            index_name = conn_request.database if conn_request.database else "ecommerce_products"

            # Execute search to preview what would be updated
            search_query = {"query": inner_query}
            data_list, total_count = es_service.execute_elasticsearch_query(
                conn_request,
                index_name,
                search_query,
                page=1,
                limit=10
            )

            analysis["estimated_affected"] = total_count
            analysis["preview_documents"] = data_list[:5]  # Show first 5 documents
            analysis["message"] = f"This UPDATE operation would affect approximately {total_count} document(s)."

            # Add script information if available
            if script_info:
                analysis["script_info"] = script_info

            # Calculate safety score (0-100)
            if total_count > 1000:
                analysis["safety_score"] = 20
            elif total_count > 100:
                analysis["safety_score"] = 40
            elif total_count > 10:
                analysis["safety_score"] = 60
            else:
                analysis["safety_score"] = 80

            # Set risk level
            if total_count > 100:
                analysis["risk_level"] = "HIGH"
            elif total_count > 10:
                analysis["risk_level"] = "MEDIUM"
            else:
                analysis["risk_level"] = "LOW"

        except Exception:
            self.logger.warning("Could not analyze Elasticsearch UPDATE impact")
            analysis["message"] = "Could not analyze the UPDATE operation impact."
            analysis["preview_available"] = False

        return analysis


# ============ Helper Functions for Routes ============

def setup_database_connection(request_id: str, connection_data: Dict, logger) -> DatabaseConnectionRequest:
    """Setup database connection with error handling.
    
    Args:
        request_id (str): Unique request identifier for logging
        connection_data (Dict[str, Any]): Connection parameters dictionary
        logger (logging.Logger): Logger instance for logging
        
    Returns:
        DatabaseConnectionRequest: Database connection request object
        
    Raises:
        HTTPException: If connection setup fails
    """
    try:
        conn_request = query_generator_service.create_connection_request(connection_data)
        logger.info(f"[{request_id}] ✅ Connection request created for {conn_request.database_type}")
        return conn_request
    except Exception as conn_error:
        logger.error(ERROR_CONNECTION_SETUP_FAILED.format(request_id=request_id, error=str(conn_error)))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ERROR_INVALID_CONNECTION_PARAMETERS.format(error=str(conn_error))
        )


async def fetch_and_validate_schema(request_id: str, conn_request: DatabaseConnectionRequest, logger) -> Dict:
    """
    Fetch and validate database schema with caching and parallel fetching.
    
    This function now uses async schema fetching with:
    - Parallel table schema fetching (5-10x faster)
    - Schema caching (instant for repeat requests)
    """
    try:
        # Use async schema fetching with cache
        schema = await response_builder.fetch_database_schema(conn_request, use_cache=True)

        if conn_request.database_type == "neo4j":
            node_count = len(schema.get('nodes', {}))
            logger.info(f"[{request_id}] 📊 Schema fetched successfully: {node_count} nodes available")

            if node_count == 0:
                logger.warning(WARNING_NO_NODES_FOUND.format(request_id=request_id))
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No nodes found in the database. Please check your database connection and ensure nodes exist."
                )
        else:
            table_count = len(schema.get('tables', {}))
            logger.info(f"[{request_id}] 📊 Schema fetched successfully: {table_count} tables available")

            if table_count == 0:
                logger.warning(WARNING_NO_TABLES_FOUND.format(request_id=request_id))
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No tables found in the database. Please check your database connection and ensure tables exist."
                )

        return schema
    except HTTPException:
        raise
    except Exception as schema_error:
        logger.error(ERROR_SCHEMA_FETCHING_FAILED.format(request_id=request_id, error=str(schema_error)))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ERROR_FAILED_TO_FETCH_DATABASE_SCHEMA.format(error=str(schema_error))
        )


async def generate_sql_query(request_id: str, request: schemas.GenerateAndExecuteRequest,
                             schema: Dict, conn_request: DatabaseConnectionRequest, logger) -> Tuple[
    str, str, Optional[Dict]]:
    """Generate SQL query with error handling."""
    try:
        generated_query, explanation, insert_warning = await query_generator_service.generate_sql_with_nlp(request,
                                                                                                           schema,
                                                                                                           conn_request)
        logger.info(f"[{request_id}] 🤖 SQL generated successfully: {generated_query[:100]}...")

        if not generated_query or generated_query.strip() == "":
            logger.warning(WARNING_EMPTY_SQL_QUERY_GENERATED.format(request_id=request_id))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=ERROR_FAILED_TO_GENERATE_SQL_REPHRASE
            )

        return generated_query, explanation, insert_warning
    except HTTPException:
        raise
    except Exception as gen_error:
        logger.error(ERROR_SQL_GENERATION_FAILED.format(request_id=request_id, error=str(gen_error)))
        raise gen_error


def check_elasticsearch_operations(generated_query: str, request_id: str, logger) -> Tuple[bool, bool, bool]:
    """Check if Elasticsearch query is DELETE, UPDATE, or INSERT operation.
    
    Args:
        generated_query (str): Elasticsearch query JSON string
        request_id (str): Unique request identifier for logging
        logger (logging.Logger): Logger instance for logging
        
    Returns:
        Tuple[bool, bool, bool]: Tuple of (is_delete, is_update, is_insert) flags
    """
    is_elasticsearch_delete = False
    is_elasticsearch_update = False
    is_elasticsearch_insert = False

    try:
        query_dict = json.loads(generated_query)

        if "delete_by_query" in query_dict:
            is_elasticsearch_delete = True
            logger.info(f"[{request_id}] 🛡️ Elasticsearch DELETE query detected")
        elif "insert_by_query" in query_dict:
            is_elasticsearch_insert = True
            logger.info(f"[{request_id}] 🛡️ Elasticsearch INSERT query detected (insert_by_query)")
        elif "update_by_query" in query_dict:
            is_elasticsearch_update = True
            logger.info(f"[{request_id}] 🛡️ Elasticsearch UPDATE query detected (update_by_query)")
        elif "script" in query_dict and "query" in query_dict:
            is_elasticsearch_update = True
            logger.info(f"[{request_id}] 🛡️ Elasticsearch UPDATE query detected (script+query)")
        elif "doc" in query_dict or "document" in query_dict:
            # Check if this is actually an UPDATE operation disguised as INSERT
            # If it has both doc and query, it's likely an UPDATE
            if "query" in query_dict:
                is_elasticsearch_update = True
                logger.info(
                    f"[{request_id}] 🛡️ Elasticsearch UPDATE query detected (doc+query - AI generated wrong format)")
            else:
                is_elasticsearch_insert = True
                logger.info(f"[{request_id}] 🛡️ Elasticsearch INSERT query detected")
    except json.JSONDecodeError:
        pass

    return is_elasticsearch_delete, is_elasticsearch_update, is_elasticsearch_insert


def check_elasticsearch_create_index(conn_request: DatabaseConnectionRequest, generated_query: str) -> bool:
    """
    Check if query is Elasticsearch CREATE INDEX operation (module-level helper).
    
    Args:
        conn_request (DatabaseConnectionRequest): Database connection request.
        generated_query (str): Generated Elasticsearch query JSON string.
    
    Returns:
        bool: True if CREATE INDEX operation detected, False otherwise.
    """
    # Delegate to the class method to keep logic single-sourced and simpler
    return query_generator_service._check_elasticsearch_create_index(conn_request, generated_query)


def fix_elasticsearch_query_format(generated_query: str, user_question: str, request_id: str, logger) -> str:
    """
    Fix Elasticsearch query format when AI generates incorrect structure.
    
    This function handles cases where the AI generates:
    - UPDATE queries in INSERT format or doesn't wrap UPDATE queries properly in update_by_query
    - INSERT queries in wrong format (e.g., {"index": ..., "body": {...}} instead of {"insert_by_query": {"doc": {...}}})
    
    Args:
        generated_query (str): Generated Elasticsearch query JSON string.
        user_question (str): Original user question.
        request_id (str): Request identifier for logging.
        logger (logging.Logger): Logger instance.
    
    Returns:
        str: Fixed query JSON string.
    
    IMPORTANT: Does NOT modify CREATE INDEX queries - they should be left as-is.
    """
    try:
        def _looks_like_create_index_text(q: str) -> bool:
            """Check if query text looks like CREATE INDEX operation.
            
            Args:
                q (str): Query text to check
                
            Returns:
                bool: True if CREATE INDEX detected, False otherwise
            """
            return _es_create_index_text_signals(q.lower(), q.upper(), logger)

        def _looks_like_create_index_json(obj: dict) -> bool:
            """Check if JSON object looks like CREATE INDEX operation.
            
            Args:
                obj (dict): JSON object to check
                
            Returns:
                bool: True if CREATE INDEX detected, False otherwise
            """
            return _es_create_index_json_signals(obj, user_question.lower(), logger)

        # Guard: skip create-index queries
        try:
            parsed = json.loads(generated_query)
            if isinstance(parsed, dict) and _looks_like_create_index_json(parsed):
                logger.info(f"[{request_id}] 🔍 Query appears to be CREATE INDEX - skipping format fix")
                return generated_query
        except (json.JSONDecodeError, TypeError):
            if _looks_like_create_index_text(generated_query):
                logger.info(f"[{request_id}] 🔍 Query appears to be CREATE INDEX (text format) - skipping format fix")
                return generated_query

        # Parse JSON once
        query_obj = json.loads(generated_query)

        # Strategy 0: Fix INSERT queries with wrong format {"index": ..., "body": {...}} → {"insert_by_query": {"doc": {...}}}
        is_insert_intent = any(k in user_question.lower() for k in ['insert', 'add', 'add new', 'create new'])
        if is_insert_intent and "index" in query_obj and "body" in query_obj:
            body = query_obj.get("body", {})
            # Only fix if body contains data fields (not mappings/settings)
            if isinstance(body, dict) and "mappings" not in body and "settings" not in body:
                logger.info(
                    f"[{request_id}] 🔧 Fixing INSERT query format: Converting {{'index': ..., 'body': ...}} to {{'insert_by_query': {{'doc': ...}}}}")
                fixed_query = {"insert_by_query": {"doc": body}}
                logger.info(f"[{request_id}] ✅ Fixed INSERT query format to insert_by_query")
                return json.dumps(fixed_query)

        # Strategy 1: doc-only → update_by_query (for UPDATE operations)
        is_update_intent = any(k in user_question.lower() for k in ['update', 'modify', 'change', 'set', 'edit'])
        if is_update_intent and "doc" in query_obj and "query" not in query_obj:
            logger.info(f"[{request_id}] 🔧 Fixing UPDATE query format: Converting doc format to update_by_query")
            doc_updates = query_obj["doc"]
            where_match = re.search(r'(?:where\s+|and\s+)(\w+)\s+(?:is\s+)?([^\s]+)', user_question.lower())
            if not where_match:
                return generated_query
            field_name = where_match.group(1)
            field_value = where_match.group(2).strip('"\'')
            script_parts = [
                (f'ctx._source.{field} = "{value}"' if isinstance(value, str) else f'ctx._source.{field} = {value}')
                for field, value in doc_updates.items()
            ]
            fixed_query = {
                "update_by_query": {
                    "query": {"term": {field_name: field_value}},
                    "script": {"source": '; '.join(script_parts)}
                }
            }
            logger.info(f"[{request_id}] ✅ Fixed UPDATE query format")
            return json.dumps(fixed_query)

        # Strategy 2: script + query → wrap in update_by_query
        if "script" in query_obj and "query" in query_obj and "update_by_query" not in query_obj:
            logger.info(f"[{request_id}] 🔧 Fixing UPDATE query format: Wrapping script+query in update_by_query")
            fixed_query = {"update_by_query": {"query": query_obj["query"], "script": query_obj["script"]}}
            logger.info(f"[{request_id}] ✅ Fixed UPDATE query format")
            return json.dumps(fixed_query)

        # Strategy 3: Fix aggregation queries missing "aggs" wrapper
        # Detection: Query has aggregation-like keys (terms, date_histogram, etc.) but no "aggs" or "aggregations" key
        aggregation_keywords = ["terms", "date_histogram", "avg", "sum", "min", "max", "cardinality", 
                               "stats", "extended_stats", "percentiles", "histogram", "range", "filters"]
        has_agg_keywords = any(keyword in str(query_obj).lower() for keyword in aggregation_keywords)
        has_agg_structure = any(
            isinstance(v, dict) and any(agg_kw in str(v).lower() for agg_kw in ["terms", "date_histogram", "avg", "sum"])
            for v in query_obj.values()
        )
        has_aggs_key = "aggs" in query_obj or "aggregations" in query_obj
        is_count_intent = any(k in user_question.lower() for k in ['count', 'group', 'aggregate', 'by', 'category wise', 'wise'])
        
        # Strategy 3a: Fix field names in aggregations - remove .keyword suffix for keyword type fields
        # This needs schema info, but we'll fix common cases
        if has_aggs_key or (has_agg_keywords and not has_aggs_key):
            fixed_query = _fix_aggregation_field_names(query_obj, request_id, logger)
            if fixed_query != query_obj:
                query_obj = fixed_query
                generated_query = json.dumps(query_obj)
        
        # If it looks like an aggregation but missing aggs wrapper
        if (has_agg_keywords or has_agg_structure) and not has_aggs_key and not is_insert_intent:
            logger.info(f"[{request_id}] 🔧 Fixing aggregation query: Wrapping in aggs structure")
            
            # Check if root level keys look like aggregation definitions
            # E.g., {"by_category": {"terms": {...}}} → should be {"size": 0, "aggs": {"by_category": {"terms": {...}}}}
            root_keys = list(query_obj.keys())
            looks_like_agg_keys = all(
                not key in ["query", "size", "from", "sort", "_source", "script", "doc", "delete_by_query", 
                           "update_by_query", "insert_by_query", "mappings", "settings"]
                for key in root_keys
            )
            
            if looks_like_agg_keys and len(root_keys) > 0:
                # Wrap the entire query in aggs
                fixed_query = {
                    "size": 0,  # Aggregation queries typically don't return documents
                    "aggs": query_obj
                }
                logger.info(f"[{request_id}] ✅ Fixed aggregation query format: Added aggs wrapper and size: 0")
                return json.dumps(fixed_query)

        # Strategy 4: Fix simple count queries
        # Detection: User wants count, query has invalid count keys, or simply missing track_total_hits
        if is_count_intent:
            # Check for invalid count structures that should be standard search count
            has_invalid_count = any(k in query_obj for k in ["count", "total", "doc_count"])
            is_empty_query = len(query_obj) == 0 or (len(query_obj) == 1 and "query" in query_obj)
            
            if has_invalid_count or is_empty_query:
                # If it's not already an aggregation (checked in Strat 3), it's likely a simple doc count
                if not has_aggs_key and not has_agg_structure:
                    logger.info(f"[{request_id}] 🔧 Fixing simple count query: rewriting to standard count format")
                    # Preserve existing query if present, else use match_all
                    existing_query = query_obj.get("query", {"match_all": {}})
                    fixed_query = {
                        "size": 0,
                        "track_total_hits": True,
                        "query": existing_query
                    }
                    return json.dumps(fixed_query)

        return generated_query
    except Exception as e:
        logger.warning(WARNING_COULD_NOT_FIX_ELASTICSEARCH_QUERY.format(request_id=request_id, error=e))
        return generated_query


def _fix_aggregation_field_names(query_obj: Dict[str, Any], request_id: str, logger) -> Dict[str, Any]:
    """
    Fix field names in aggregation queries by removing .keyword suffix for keyword type fields.
    
    Args:
        query_obj: Elasticsearch query dictionary
        request_id: Request identifier for logging
        logger: Logger instance
        
    Returns:
        Fixed query dictionary
    """
    import copy
    fixed_query = copy.deepcopy(query_obj)
    
    def fix_field_recursive(obj, path=""):
        """Recursively fix field names in aggregation structures."""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "field" and isinstance(value, str):
                    # Check if field ends with .keyword
                    if value.endswith(".keyword"):
                        base_field = value[:-8]  # Remove .keyword
                        # For now, always remove .keyword in aggregations
                        # The schema check will validate if the field exists
                        obj[key] = base_field
                        logger.info(f"[{request_id}] 🔧 Fixed aggregation field: {value} → {base_field}")
                else:
                    fix_field_recursive(value, f"{path}.{key}" if path else key)
        elif isinstance(obj, list):
            for item in obj:
                fix_field_recursive(item, path)
    
    fix_field_recursive(fixed_query)
    return fixed_query


async def execute_insert_query_and_build_response(
        conn_request: DatabaseConnectionRequest,
        sql_query: str,
        start_time: datetime
) -> DetailedResponse:
    """
    Execute INSERT query and build response.
    
    Args:
        conn_request (DatabaseConnectionRequest): Database connection request.
        sql_query (str): INSERT SQL query to execute.
        start_time (datetime): Start time for calculating processing time.
    
    Returns:
        DetailedResponse: Response with execution results.
    
    Example:
        >>> await execute_insert_query_and_build_response(conn_request, "INSERT INTO...", start_time)
    """

    rows, columns, total_count = await query_executor.execute_query(
        request=conn_request,
        sql_query=sql_query,
        limit=1,
        bypass_safety_checks=True
    )
    formatted_results = qe_utils.format_query_results(rows, columns)

    if conn_request.database_type == "elasticsearch":
        rows_inserted = len(
            [r for r in formatted_results if r.get('status') == 'success' or r.get('operation') == 'INSERT'])
    else:
        rows_inserted = formatted_results[0].get('rows_affected', 0) if formatted_results else 0
        if rows_inserted == 0:
            rows_inserted = len(rows) if rows else 0

    processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

    return DetailedResponse(
        success=True,
        message=SUCCESS_INSERT_QUERY_EXECUTED.format(rows_inserted=rows_inserted),
        data={
            "generated_query": sql_query,
            "rows": formatted_results,
            "columns": columns,
            "row_count": len(rows),
            "total_count": total_count,
            "safety_warning": False,
            "execution_blocked": False,
            "manually_executed": True,
            "processing_time_ms": processing_time_ms,
            "database_type": conn_request.database_type
        }
    )


async def execute_and_return_results(request_id: str, generated_query: str, explanation: str,
                                     conn_request: DatabaseConnectionRequest, schema: Dict,
                                     request: schemas.GenerateAndExecuteRequest, start_time: datetime,
                                     logger) -> DetailedResponse:
    """Execute query and return formatted results."""
    logger.info(f"[{request_id}] ⚡ Executing generated SQL...")
    try:
        # Check if this is an INSERT query for Elasticsearch - auto-execute it
        bypass_safety = False
        if conn_request.database_type.lower() == "elasticsearch":
            _, _, is_insert = check_elasticsearch_operations(generated_query, request_id, logger)
            if is_insert:
                bypass_safety = True
                logger.info(f"[{request_id}] ✅ INSERT query detected - auto-executing without preview")
        
        async def _execute_async():
            # execute_query is now async and handles thread pool internally
            return await query_executor.execute_query(
                request=conn_request,
                sql_query=generated_query,
                limit=request.limit,
                bypass_safety_checks=bypass_safety
            )

        def _build_success(rows, columns, total_count, processing_time_ms) -> DetailedResponse:
            """Build success response for query execution.
            
            Args:
                rows (List[Dict[str, Any]]): Query result rows
                columns (List[str]): Query result columns
                total_count (int): Total number of rows (without limit)
                processing_time_ms (int): Processing time in milliseconds
                
            Returns:
                DetailedResponse: Success response with query results
            """
            response_data_local = response_builder.build_success_response_data(
                generated_query, explanation, rows, columns, total_count,
                schema, request.provider, processing_time_ms, conn_request, request.limit
            )
            msg = SUCCESS_QUERY_GENERATED_AND_EXECUTED.format(
                rows=len(rows),
                columns=len(columns),
                time=processing_time_ms
            )
            if total_count > len(rows):
                msg += SUCCESS_QUERY_SHOWING_LIMITED_ROWS.format(
                    showing=len(rows),
                    total=total_count
                )
            return DetailedResponse(
                success=True,
                message=msg,
                data=response_data_local,
                details={"request_id": request_id, "processing_time_ms": processing_time_ms}
            )

        rows, columns, total_count = await _execute_async()
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        logger.info(f"[{request_id}] ✅ Query executed successfully: {len(rows)} rows in {processing_time_ms}ms")
        return _build_success(rows, columns, total_count, processing_time_ms)
    except Exception as exec_error:
        logger.error(ERROR_QUERY_EXECUTION_FAILED.format(request_id=request_id, error=str(exec_error)))

        error_message = str(exec_error)
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
        user_message, error_code = get_execution_error_message(error_message, schema)

        def _build_error() -> DetailedResponse:
            """Build error response for query execution failure.
            
            Returns:
                DetailedResponse: Error response with error details
            """
            response_data_local = response_builder.build_error_response_data(
                generated_query, explanation, request.provider,
                processing_time_ms, conn_request, request.limit, error_message, error_code
            )
            return DetailedResponse(
                success=False,
                message=user_message,
                data=response_data_local,
                error_code=error_code,
                details={
                    "request_id": request_id,
                    "original_error": error_message,
                    "generated_query": generated_query,
                    "processing_time_ms": processing_time_ms
                }
            )

        logger.info(f"[{request_id}] 📝 User-friendly error message generated: {error_code}")
        return _build_error()


# Service instance
query_generator_service = QueryGeneratorService()

__all__ = [
    'QueryGeneratorService',
    'query_generator_service',
    'setup_database_connection',
    'fetch_and_validate_schema',
    'generate_sql_query',
    'check_elasticsearch_operations',
    'check_elasticsearch_create_index',
    'fix_elasticsearch_query_format',
    'execute_and_return_results'
]

