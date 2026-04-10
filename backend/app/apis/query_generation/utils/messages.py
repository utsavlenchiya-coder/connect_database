"""
Message Formatting Utilities

Functions for building user-friendly error messages and impact warnings.
"""

from typing import Dict

from app.core.constants import (
    ERROR_NOT_FOUND,
    MSG_QUERY_NOT_EXECUTED_LOCKED,
    MSG_SCHEMA_ERROR,
    ERROR_EXECUTION_ERROR,
    ERROR_QUERY_EXECUTION_FAILED,
    ERROR_QUERY_BLOCKED_SAFETY,
    ERROR_API_QUOTA_EXCEEDED,
    ERROR_AI_MODEL_UNAVAILABLE,
    ERROR_SQL_SYNTAX_ERROR,
    ERROR_FAILED_TO_GENERATE_SQL,
    ERROR_PERMISSION_ERROR,
    ERROR_SYNTAX_ERROR,
    WARNING_SAFETY_PROTECTION_INSERT,
    WARNING_SAFETY_PROTECTION_DELETE,
    WARNING_SECTION_HEADER,
    WARNING_ITEM_FORMAT,
    RECOMMENDATIONS_SECTION_HEADER,
    RECOMMENDATION_ITEM_FORMAT,
    RISK_LEVEL_CRITICAL,
    RISK_LEVEL_HIGH,
    RISK_LEVEL_MEDIUM,
    CASCADE_WARNING_FORMAT,
)


def get_user_friendly_error_message(error_message: str, schema: Dict) -> str:
    """Generate user-friendly error message from exception.
    
    Converts technical error messages into user-friendly messages with
    helpful suggestions and available table listings.
    
    Args:
        error_message: Original technical error message from exception.
        schema: Database schema dictionary for providing table suggestions.
        
    Returns:
        User-friendly error message string with suggestions and available
        tables if applicable.
    """
    # Handle AI safety filter blocks
    if "finish_reason" in error_message and "2" in error_message:
        return ERROR_QUERY_BLOCKED_SAFETY
    
    # Handle API quota issues
    if "quota" in error_message.lower():
        return ERROR_API_QUOTA_EXCEEDED
    
    # Handle model availability issues
    if "model" in error_message.lower() and ERROR_NOT_FOUND in error_message.lower():
        return ERROR_AI_MODEL_UNAVAILABLE
    
    # Handle schema/table/column errors with improved messaging
    if any(keyword in error_message.lower() for keyword in ["table", "column", "schema", "doesn't exist", ERROR_NOT_FOUND]):
        available_tables = list(schema.get('tables', {}).keys())
        if available_tables:
            table_list = ", ".join(available_tables)
            return f"{MSG_SCHEMA_ERROR}\n\nAvailable tables: {table_list}\n\n💡 Try asking about:\n• Show all data from {available_tables[0]}\n• How many records are in {available_tables[0]}\n• What columns are in {available_tables[0]} table"
        else:
            return MSG_SCHEMA_ERROR
    
    # Handle malformed SQL queries (like the "with the current database schema" issue)
    if any(phrase in error_message.lower() for phrase in ["with the current database schema", "near \"current\"", "syntax error"]):
        available_tables = list(schema.get('tables', {}).keys())
        if available_tables:
            table_list = ", ".join(available_tables)
            return f"{MSG_SCHEMA_ERROR}\n\nAvailable tables: {table_list}\n\n💡 Try asking about:\n• Show all data from {available_tables[0]}\n• How many records are in {available_tables[0]}\n• What columns are in {available_tables[0]} table"
        else:
            return MSG_SCHEMA_ERROR
    
    # Handle general SQL syntax errors
    if "syntax" in error_message.lower() or "sql" in error_message.lower():
        return ERROR_SQL_SYNTAX_ERROR
    
    # Default fallback
    return f"{ERROR_FAILED_TO_GENERATE_SQL}: {error_message}"




def append_warnings_section(message: str, warnings: list) -> str:
    """Append warnings section to message.
    
    Args:
        message: Base message string to append warnings to.
        warnings: List of warning message strings.
        
    Returns:
        Message string with warnings section appended, or original message
        if no warnings provided.
    """
    if warnings:
        message += WARNING_SECTION_HEADER
        for warning in warnings:
            message += WARNING_ITEM_FORMAT.format(warning=warning)
    return message




def append_recommendations_section(message: str, recommendations: list, limit: int = None) -> str:
    """Append recommendations section to message.
    
    Args:
        message: Base message string to append recommendations to.
        recommendations: List of recommendation message strings.
        limit: Optional limit on number of recommendations to include.
            If None, includes all recommendations.
        
    Returns:
        Message string with recommendations section appended, or original
        message if no recommendations provided.
    """
    if recommendations:
        message += RECOMMENDATIONS_SECTION_HEADER
        recs_to_show = recommendations[:limit] if limit else recommendations
        for rec in recs_to_show:
            message += RECOMMENDATION_ITEM_FORMAT.format(rec=rec)
    return message




def append_risk_level_section(message: str, risk_level: str) -> str:
    """Append risk level section to message.
    
    Args:
        message: Base message string to append risk level to.
        risk_level: Risk level string ("CRITICAL", "HIGH", or "MEDIUM").
        
    Returns:
        Message string with risk level section appended if risk level is
        CRITICAL or HIGH, or original message otherwise.
    """
    if risk_level == 'CRITICAL':
        message += RISK_LEVEL_CRITICAL
    elif risk_level == 'HIGH':
        message += RISK_LEVEL_HIGH
    elif risk_level == 'MEDIUM':
        message += RISK_LEVEL_MEDIUM
    return message




def build_insert_impact_message(impact_analysis: Dict) -> str:
    """Build INSERT operation impact message.
    
    Formats INSERT operation impact analysis into a human-readable message
    with warnings and recommendations.
    
    Args:
        impact_analysis: Dictionary containing INSERT impact analysis with
            target_table, columns, values_count, warnings, and recommendations.
        
    Returns:
        Formatted impact message string with INSERT analysis details.
    """
    msg = "\n\n📊 INSERT Impact Analysis:"
    
    # Basic info
    target_table = impact_analysis.get('target_table', 'unknown')
    msg += f"\n   • Target Table: {target_table}"
    
    if impact_analysis.get('columns'):
        msg += f"\n   • Columns to Insert: {', '.join(impact_analysis['columns'])}"
    
    if impact_analysis.get('values_count'):
        msg += f"\n   • Number of Rows: {impact_analysis['values_count']}"
    
    # Add warnings and recommendations
    msg = append_warnings_section(msg, impact_analysis.get('warnings', []))
    msg = append_recommendations_section(msg, impact_analysis.get('recommendations', []))
    
    msg += "\n\n✅ Click 'Execute Query' button below to insert the data."
    return msg




def build_delete_impact_message(impact_analysis: Dict) -> str:
    """Build DELETE operation impact message.
    
    Formats DELETE operation impact analysis into a human-readable message
    with foreign key analysis, warnings, recommendations, and risk level.
    
    Args:
        impact_analysis: Dictionary containing DELETE impact analysis with
            affected_records, foreign_key_analysis, warnings, recommendations,
            and risk_level.
        
    Returns:
        Formatted impact message string with DELETE analysis details.
    """
    msg = "\n\n📊 DELETE Impact Analysis:"
    
    # Basic info
    if impact_analysis.get('affected_records') is not None:
        msg += f"\n   • Estimated Rows Affected: {impact_analysis['affected_records']}"
    
    # Foreign Key Analysis
    fk_analysis = impact_analysis.get('foreign_key_analysis', {})
    
    # Show incoming FKs (child tables that reference this table)
    incoming_fks = fk_analysis.get('incoming_fks', [])
    if incoming_fks:
        msg += "\n\n🔗 Foreign Key Constraints (Child Tables):"
        for fk in incoming_fks:
            table_name = fk.get('table', 'unknown')
            column = fk.get('column', 'unknown')
            delete_rule = fk.get('delete_rule', 'NO ACTION')
            msg += f"\n   • {table_name}.{column} → DELETE RULE: {delete_rule}"
    
    # Show outgoing FKs (this table references other tables)
    outgoing_fks = fk_analysis.get('outgoing_fks', [])
    if outgoing_fks:
        msg += "\n\n🔗 References to Other Tables:"
        for fk in outgoing_fks:
            foreign_table = fk.get('foreign_table', 'unknown')
            column = fk.get('column', 'unknown')
            msg += f"\n   • {column} → {foreign_table}"
    
    # Add warnings and recommendations (limit to 4)
    msg = append_warnings_section(msg, impact_analysis.get('warnings', []))
    msg = append_recommendations_section(msg, impact_analysis.get('recommendations', []), limit=4)
    
    # Add risk level
    msg = append_risk_level_section(msg, impact_analysis.get('risk_level', 'UNKNOWN'))
    
    return msg




def build_legacy_impact_message(impact_analysis: Dict) -> str:
    """Build legacy format impact message.
    
    Formats impact analysis in legacy format for backward compatibility.
    
    Args:
        impact_analysis: Dictionary containing legacy format impact analysis
            with target_table, estimated_rows_affected, has_where_clause,
            related_tables, and cascade_effects.
        
    Returns:
        Formatted impact message string in legacy format.
    """
    msg = "\n\n📊 Impact Analysis:"
    msg += f"\n   • Target Table: {impact_analysis.get('target_table')}"
    msg += f"\n   • Estimated Rows Affected: {impact_analysis.get('estimated_rows_affected', 'Unknown')}"
    msg += f"\n   • Has WHERE Clause: {'Yes' if impact_analysis.get('has_where_clause') else 'No (affects ALL rows!)'}"
        
    # Show related tables
    related = impact_analysis.get('related_tables', {})
    if related.get('referenced_by'):
        msg += f"\n   • Child Tables (FK references): {', '.join(related['referenced_by'])}"
        
    # Show cascade warning
    cascade = impact_analysis.get('cascade_effects', {})
    if cascade.get('has_child_tables'):
        msg += CASCADE_WARNING_FORMAT.format(cascade_message=cascade.get('cascade_message', ''))
    
    return msg




def build_impact_warning_message(operation: str, impact_analysis: Dict) -> str:
    """Build warning message with impact analysis.
    
    Creates a comprehensive warning message for destructive operations
    (INSERT, DELETE, UPDATE) by combining base warning with operation-specific
    impact analysis.
    
    Args:
        operation: Operation type string ("INSERT", "DELETE", or "UPDATE").
        impact_analysis: Dictionary containing impact analysis with
            operation_type, warnings, recommendations, and other analysis data.
        
    Returns:
        Formatted warning message string combining base warning with
        operation-specific impact details.
    """
    # Different message for INSERT (not data loss, but data modification)
    if operation == "INSERT":
        base_msg = WARNING_SAFETY_PROTECTION_INSERT.format(operation=operation)
    else:
        base_msg = WARNING_SAFETY_PROTECTION_DELETE.format(operation=operation)
    
    # Route to appropriate handler based on operation type
    operation_type = impact_analysis.get("operation_type")
    
    if operation_type == "INSERT":
        return base_msg + build_insert_impact_message(impact_analysis)
    
    if operation_type == "DELETE":
        warning_msg = base_msg + build_delete_impact_message(impact_analysis)
        warning_msg += MSG_QUERY_NOT_EXECUTED_LOCKED
        return warning_msg
    
    # Handle legacy format
    if not impact_analysis.get("analyzed"):
        return base_msg + MSG_QUERY_NOT_EXECUTED_LOCKED
    
    # Legacy format with analysis
    warning_msg = base_msg + build_legacy_impact_message(impact_analysis)
    warning_msg += MSG_QUERY_NOT_EXECUTED_LOCKED
    return warning_msg




def get_execution_error_message(error_message: str, schema: Dict) -> tuple:
    """Get user-friendly message and error code for execution errors.
    
    Analyzes error messages to determine the error type and generates
    user-friendly messages with helpful suggestions and available tables.
    
    Args:
        error_message: Original error message from exception.
        schema: Database schema dictionary for providing table suggestions.
        
    Returns:
        Tuple of (user_message, error_code) where:
            - user_message: User-friendly error message with suggestions
            - error_code: Machine-readable error code string
    """
    error_lower = error_message.lower()
    
    # Handle malformed SQL queries (second priority)
    # This includes queries like "with the current database schema" or "Unsupported query type: WITH"
    malformed_phrases = [
        "your question cannot be answered with the current database schema",
        "malformed_query",
        "with the current database schema",
        "near \"current\"",
        "syntax error",
        "unsupported query type: with",  # Catch "Unsupported query type: WITH" errors
        "unsupported query type",  # Generic catch for malformed queries
    ]

    if any(phrase in error_lower for phrase in malformed_phrases):
        available_tables = list(schema.get('tables', {}).keys())
        if available_tables:
            table_list = ", ".join(available_tables)
            user_message = f"{MSG_SCHEMA_ERROR}\n\nAvailable tables: {table_list}\n\n💡 Try asking about:\n• Show all data from {available_tables[0]}\n• How many records are in {available_tables[0]}\n• What columns are in {available_tables[0]} table"
        else:
            user_message = MSG_SCHEMA_ERROR
        return user_message, "SCHEMA_ERROR"
    
    # Handle schema/table/column errors with improved messaging
    if any(keyword in error_lower for keyword in ["table", "doesn't exist", ERROR_NOT_FOUND, "relation"]):
        available_tables = list(schema.get('tables', {}).keys())
        if available_tables:
            table_list = ", ".join(available_tables)
            user_message = f"{MSG_SCHEMA_ERROR}\n\nAvailable tables: {table_list}\n\n💡 Try asking about:\n• Show all data from {available_tables[0]}\n• How many records are in {available_tables[0]}\n• What columns are in {available_tables[0]} table"
        else:
            user_message = MSG_SCHEMA_ERROR
        return user_message, "SCHEMA_ERROR"
    
    # Handle general SQL syntax errors
    if "syntax" in error_lower or "invalid" in error_lower:
        return ERROR_SYNTAX_ERROR, "SYNTAX_ERROR"
    
    # Handle permission errors
    if "permission" in error_lower or "access" in error_lower:
        return ERROR_PERMISSION_ERROR, "PERMISSION_ERROR"
    
    # Default fallback
    return f"{ERROR_QUERY_EXECUTION_FAILED}: {error_message}", ERROR_EXECUTION_ERROR


