"""
Elasticsearch Query Executor

Elasticsearch-specific implementation of the query executor with full DSL support.
"""

import asyncio
import json
import re
import time
from typing import List, Dict, Any, Tuple, Optional

from app.apis.connection.drivers.elasticsearch import ElasticsearchService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor.services.executors.base import BaseExecutor
from app.core.constants import (
    ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED,
    ERROR_ELASTICSEARCH_DELETE_PREVIEW_FAILED,
    ERROR_ELASTICSEARCH_UPDATE_PREVIEW_FAILED,
    ERROR_ELASTICSEARCH_INSERT_EXECUTION_FAILED,
    ERROR_INVALID_ELASTICSEARCH_DSL,
    SUCCESS_ELASTICSEARCH_INSERTED,
    WARNING_CLICK_EXECUTE_QUERY_INSERT
)
from app.core.exceptions import DatabaseConnectionException


class ElasticsearchExecutor(BaseExecutor):
    """
    Elasticsearch-specific query executor.
    
    Supports Elasticsearch DSL queries with INSERT, DELETE, UPDATE, and SELECT operations.
    """

    async def execute(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute Elasticsearch DSL query.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): Elasticsearch DSL query as JSON string.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, bypass safety checks.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (rows, columns, total_count).
        
        Raises:
            DatabaseConnectionException: If query execution fails.
        """
        try:
            # Parse the Elasticsearch DSL query
            index_name, query_body = self._parse_elasticsearch_dsl(sql_query, request.database)

            # Check if this is a CREATE INDEX operation
            if self._is_create_index_operation(sql_query):
                self.logger.warning("CREATE INDEX operation detected - cannot execute through query executor")
                raise DatabaseConnectionException(
                    "CREATE INDEX operations cannot be executed through the query executor. "
                    "Please use the Elasticsearch index management API directly with PUT request.",
                    "CREATE_INDEX_NOT_SUPPORTED",
                    {
                        "query": sql_query,
                        "suggestion": "Use PUT /index_name endpoint with the mapping and settings JSON"
                    }
                )

            # Check if this is an INSERT operation
            if self._is_insert_operation(sql_query):
                if bypass_safety_checks:
                    return self._handle_insert_execution(request, index_name, query_body)
                else:
                    return self._handle_insert_preview(index_name, query_body)

            # Check if this is a DELETE operation
            if self._is_delete_operation(sql_query):
                return self._handle_delete_preview(request, index_name, query_body, limit)

            # Check if this is an UPDATE operation
            if self._is_update_operation(sql_query):
                if bypass_safety_checks:
                    return await self._handle_update_execution(request, index_name, query_body, limit)
                else:
                    return self._handle_update_preview(request, index_name, query_body, limit)

            # Execute search query
            es_service = ElasticsearchService()
            data_list, total_count = es_service.execute_elasticsearch_query(
                request,
                index_name,
                query_body,
                page=1,
                limit=limit
            )

            # Extract columns
            columns = self._extract_columns(data_list)

            return data_list, columns, total_count

        except Exception as e:
            self.logger.error(ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_ELASTICSEARCH_QUERY_EXECUTION_FAILED.format(error=str(e)),
                "ELASTICSEARCH_EXECUTION_ERROR",
                {"query": sql_query, "error": str(e)}
            )

    def _sanitize_elasticsearch_query_string(self, query_str: str) -> str:
        """
        Sanitize Elasticsearch query string to handle edge cases.
        
        Args:
            query_str (str): Potentially malformed JSON query string
            
        Returns:
            str: Sanitized JSON query string
        """
        if not query_str or not isinstance(query_str, str):
            return query_str
        
        # Strip whitespace
        query_str = query_str.strip()
        
        # Handle double-encoded JSON (string that contains JSON as a string)
        if query_str.startswith('"') and query_str.endswith('"') and len(query_str) > 2:
            try:
                # Try to decode once (remove outer quotes)
                decoded = json.loads(query_str)
                if isinstance(decoded, str):
                    # It might be double-encoded, try to parse the inner string
                    try:
                        inner_json = json.loads(decoded)
                        if isinstance(inner_json, dict):
                            self.logger.info("Fixed double-encoded JSON in query string")
                            return json.dumps(inner_json)
                    except (json.JSONDecodeError, TypeError):
                        # Not double-encoded, use the decoded string
                        return decoded
            except json.JSONDecodeError:
                pass
        
        # Remove trailing characters that might break JSON parsing
        # Find the last valid closing brace
        if query_str.startswith('{'):
            brace_count = 0
            last_valid_idx = -1
            in_string = False
            escape_next = False
            
            for i, char in enumerate(query_str):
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
            
            if last_valid_idx > 0 and last_valid_idx < len(query_str) - 1:
                # There's trailing text, trim it
                trimmed = query_str[:last_valid_idx + 1]
                self.logger.warning(
                    f"Removed trailing text from Elasticsearch query "
                    f"(kept first {len(trimmed)} of {len(query_str)} chars)"
                )
                return trimmed
        
        return query_str

    def _parse_elasticsearch_dsl(self, elasticsearch_query: str, index_name: Optional[str] = None) -> Tuple[
        str, Dict[str, Any]]:
        """
        Parse Elasticsearch DSL query to extract index name and query body.
        
        Enhanced with better error handling and query sanitization.
        
        Args:
            elasticsearch_query (str): Elasticsearch DSL query as JSON string.
            index_name (str | None): Name of the Elasticsearch index (from request.database field).
        
        Returns:
            Tuple[str, Dict[str, Any]]: Tuple of (index_name, query_body).
        
        Raises:
            DatabaseConnectionException: If query parsing fails.
        """
        if not elasticsearch_query:
            raise DatabaseConnectionException(
                "Empty Elasticsearch query string provided",
                "INVALID_ELASTICSEARCH_QUERY",
                {"query": "", "error": "Query string is empty"}
            )
        
        try:
            # Log the raw query for debugging (truncated to avoid log spam)
            query_preview = elasticsearch_query[:200] + "..." if len(elasticsearch_query) > 200 else elasticsearch_query
            self.logger.debug(f"Parsing Elasticsearch query (length: {len(elasticsearch_query)}): {query_preview}")
            
            # Sanitize the query string first
            sanitized_query = self._sanitize_elasticsearch_query_string(elasticsearch_query)
            
            # Parse the JSON query
            query_dict = json.loads(sanitized_query)
            
            # Validate it's a dictionary
            if not isinstance(query_dict, dict):
                raise DatabaseConnectionException(
                    f"Elasticsearch query must be a JSON object, got {type(query_dict).__name__}",
                    "INVALID_ELASTICSEARCH_QUERY",
                    {"query": sanitized_query[:100], "error": "Query is not a JSON object"}
                )

            # Use provided index name or fallback to default
            selected_index = index_name or "ecommerce_products"  # Default fallback

            # Return the query body (the entire JSON query)
            self.logger.debug(f"Successfully parsed Elasticsearch query for index '{selected_index}'")
            return selected_index, query_dict

        except json.JSONDecodeError as e:
            # Provide more detailed error information
            error_pos = getattr(e, 'pos', None)
            error_msg = str(e)
            
            if error_pos is not None:
                # Show context around the error
                start = max(0, error_pos - 50)
                end = min(len(elasticsearch_query), error_pos + 50)
                context = elasticsearch_query[start:end]
                error_msg = f"{error_msg} at position {error_pos} (context: ...{context}...)"
            
            self.logger.error(f"Failed to parse Elasticsearch DSL query: {error_msg}")
            self.logger.debug(f"Query that failed to parse (first 500 chars): {elasticsearch_query[:500]}")
            
            raise DatabaseConnectionException(
                ERROR_INVALID_ELASTICSEARCH_DSL.format(error=error_msg),
                "INVALID_ELASTICSEARCH_QUERY",
                {
                    "query": elasticsearch_query[:500],  # Truncate for error details
                    "error": error_msg,
                    "query_length": len(elasticsearch_query)
                }
            )
        except Exception as e:
            # Catch any other unexpected errors
            self.logger.error(f"Unexpected error parsing Elasticsearch query: {e}", exc_info=True)
            raise DatabaseConnectionException(
                f"Unexpected error parsing Elasticsearch query: {str(e)}",
                "INVALID_ELASTICSEARCH_QUERY",
                {"query": elasticsearch_query[:500], "error": str(e)}
            )

    def _is_insert_operation(self, elasticsearch_query: str) -> bool:
        """
        Check if the Elasticsearch query is an INSERT operation.
        
        Args:
            elasticsearch_query (str): Elasticsearch DSL query as JSON string.
        
        Returns:
            bool: True if it's an INSERT operation, False otherwise.
        """
        try:
            query_dict = json.loads(elasticsearch_query)

            # If query has top-level mappings or settings, it's CREATE INDEX, not INSERT
            if "mappings" in query_dict or "settings" in query_dict:
                return False

            # Check for insert_by_query wrapper (new format, similar to delete_by_query)
            if "insert_by_query" in query_dict:
                return True

            # Legacy support: Check if the query contains doc/document/body field (insert operation)
            has_doc_data = "doc" in query_dict or "document" in query_dict or "body" in query_dict

            # Additional check: if "body" exists and contains document fields (not mappings/settings)
            if "body" in query_dict:
                body = query_dict["body"]
                if isinstance(body, dict):
                    has_mappings = "mappings" in body
                    has_settings = "settings" in body
                    if has_mappings or has_settings:
                        return False
                    if body and not has_mappings and not has_settings:
                        return True

            return has_doc_data
        except (json.JSONDecodeError, TypeError):
            return False

    def _is_delete_operation(self, elasticsearch_query: str) -> bool:
        """
        Check if the Elasticsearch query is a DELETE operation.
        
        Args:
            elasticsearch_query (str): Elasticsearch DSL query as JSON string.
        
        Returns:
            bool: True if it's a DELETE operation, False otherwise.
        """
        try:
            query_dict = json.loads(elasticsearch_query)
            return "delete_by_query" in query_dict or "delete" in elasticsearch_query.lower()
        except (json.JSONDecodeError, TypeError):
            return False

    def _is_update_operation(self, elasticsearch_query: str) -> bool:
        """
        Check if the Elasticsearch query is an UPDATE operation.
        
        Args:
            elasticsearch_query (str): Elasticsearch DSL query as JSON string.
        
        Returns:
            bool: True if it's an UPDATE operation, False otherwise.
        """
        try:
            query_dict = json.loads(elasticsearch_query)
            return "update_by_query" in query_dict or "script" in query_dict
        except (json.JSONDecodeError, TypeError):
            return False

    def _is_create_index_operation(self, elasticsearch_query: str) -> bool:
        """
        Return True if the query represents an Elasticsearch CREATE INDEX operation.
        
        Args:
            elasticsearch_query (str): Elasticsearch DSL query as JSON string.
        
        Returns:
            bool: True if it's a CREATE INDEX operation, False otherwise.
        """
        query_lower = str(elasticsearch_query).lower()
        query_upper = str(elasticsearch_query).upper()

        try:
            query_dict = json.loads(elasticsearch_query)

            # First, check if this is an INSERT operation
            if self._is_insert_operation(elasticsearch_query):
                return False

            has_mappings = "mappings" in query_dict
            has_settings = "settings" in query_dict
            has_index_name = "index_name" in query_dict
            has_create_index = "create_index" in query_dict
            has_action_create = str(query_dict.get("action", "")).lower() == "create"

            # Check if "body" contains mappings or settings
            body = query_dict.get("body", {})
            body_has_mappings = isinstance(body, dict) and "mappings" in body
            body_has_settings = isinstance(body, dict) and "settings" in body

            # create and index keys handling
            create_value = query_dict.get("create") if "create" in query_dict else None
            create_indicates = (
                    isinstance(create_value, dict) and bool(create_value) and
                    ("mappings" in create_value or "settings" in create_value)
            )

            return any([
                has_mappings,
                has_settings,
                body_has_mappings,
                body_has_settings,
                has_create_index,
                has_action_create and ("mapping" in query_lower or "setting" in query_lower),
                has_index_name and (has_mappings or has_settings),
                create_indicates,
            ])
        except (json.JSONDecodeError, TypeError):
            return (
                    ("PUT" in query_upper and ("MAPPING" in query_upper or "INDEX" in query_upper))
                    or re.search(r"create\s+index", query_lower) is not None
                    or re.search(r"put\s+.*index", query_lower) is not None
            )

    def _extract_columns(self, data_list: List[Dict[str, Any]], min_document_percentage: float = 0.1) -> List[str]:
        """
        Extract columns from Elasticsearch documents with smart filtering.
        
        Args:
            data_list (List[Dict[str, Any]]): List of Elasticsearch documents.
            min_document_percentage (float): Minimum percentage of documents that must contain a field.
        
        Returns:
            List[str]: List of column names, sorted alphabetically (metadata fields excluded).
        """
        if not data_list:
            return []

        # Elasticsearch metadata fields (exclude these from output)
        metadata_fields = ['_id', '_index', '_score']

        # Get all unique keys from all documents and count occurrences
        all_keys = set()
        key_counts = {}

        for doc in data_list:
            doc_keys = set(doc.keys())
            all_keys.update(doc_keys)
            for key in doc_keys:
                key_counts[key] = key_counts.get(key, 0) + 1

        # Calculate minimum threshold (at least 10% of documents, but minimum 1)
        min_threshold = max(1, int(len(data_list) * min_document_percentage))

        # Filter columns: exclude metadata fields and only include fields that meet threshold
        columns = []
        for key in sorted(all_keys):
            if key in metadata_fields:
                continue
            if key_counts.get(key, 0) >= min_threshold:
                columns.append(key)

        # If no columns meet threshold (very diverse data), include all non-metadata columns
        if not columns:
            columns = sorted([key for key in all_keys if key not in metadata_fields])

        return columns

    def _handle_insert_execution(self, request: DatabaseConnectionRequest, index_name: str,
                                 query_body: Dict[str, Any]) -> Tuple[List[Dict], List[str], int]:
        """
        Execute Elasticsearch INSERT query.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            index_name (str): Name of the Elasticsearch index.
            query_body (Dict[str, Any]): Elasticsearch DSL query body containing document data.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result data, columns, total count).
        
        Raises:
            DatabaseConnectionException: If INSERT execution fails.
        """
        try:
            es_service = ElasticsearchService()

            # Extract document data from the query body
            # Support both insert_by_query wrapper format and legacy direct doc format
            if "insert_by_query" in query_body:
                insert_wrapper = query_body.get("insert_by_query", {})
                document = insert_wrapper.get("doc") or insert_wrapper.get("document") or insert_wrapper.get("body", {})
            else:
                document = query_body.get("doc") or query_body.get("document") or query_body.get("body", {})

            if not document:
                raise DatabaseConnectionException(
                    "No document data found in INSERT query",
                    "INVALID_INSERT_QUERY",
                    {"index": index_name, "query": query_body}
                )

            # Execute the INSERT operation
            result = es_service.execute_elasticsearch_insert(
                request,
                index_name,
                document
            )

            # Return success result
            success_result = [{
                'status': 'success',
                'message': SUCCESS_ELASTICSEARCH_INSERTED.format(index_name=index_name),
                'document_id': result.get('document_id'),
                'index': result.get('index'),
                'result': result.get('result'),
                'shards': result.get('shards', {}),
                'operation': 'INSERT'
            }]

            columns = ['status', 'message', 'document_id', 'index', 'result', 'shards', 'operation']
            total_count = 1

            self.logger.info(f"Elasticsearch INSERT executed successfully: {result.get('document_id')}")

            return success_result, columns, total_count

        except Exception as e:
            self.logger.error(ERROR_ELASTICSEARCH_INSERT_EXECUTION_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_ELASTICSEARCH_INSERT_EXECUTION_FAILED.format(error=str(e)),
                "ELASTICSEARCH_INSERT_EXECUTION_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )

    def _handle_insert_preview(self, index_name: str, query_body: Dict[str, Any]) -> Tuple[List[Dict], List[str], int]:
        """
        Handle INSERT operations by showing a preview of what would be inserted.
        
        Args:
            index_name (str): Name of the Elasticsearch index.
            query_body (Dict[str, Any]): Elasticsearch DSL query body containing document data.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (preview data, columns, total count).
        
        Raises:
            DatabaseConnectionException: If preview generation fails.
        """
        try:
            # Extract document data from the query body
            # Support both insert_by_query wrapper format and legacy direct doc format
            if "insert_by_query" in query_body:
                insert_wrapper = query_body.get("insert_by_query", {})
                document = insert_wrapper.get("doc") or insert_wrapper.get("document") or insert_wrapper.get("body", {})
            else:
                document = query_body.get("doc") or query_body.get("document") or query_body.get("body", {})

            if not document:
                raise DatabaseConnectionException(
                    "No document data found in INSERT query",
                    "INVALID_INSERT_QUERY",
                    {"index": index_name, "query": query_body}
                )

            # Create preview result showing what would be inserted
            preview_result = [{
                'status': 'preview',
                'message': f'Document preview for index {index_name}',
                'document_preview': document,
                'target_index': index_name,
                'operation': 'INSERT',
                'execution_blocked': True,
                'safety_warning': WARNING_CLICK_EXECUTE_QUERY_INSERT
            }]

            columns = ['status', 'message', 'document_preview', 'target_index', 'operation', 'execution_blocked',
                       'safety_warning']
            total_count = 1

            self.logger.info(f"Elasticsearch INSERT preview generated for index '{index_name}'")

            return preview_result, columns, total_count

        except Exception as e:
            self.logger.error(f"Elasticsearch insert preview failed: {str(e)}")
            raise DatabaseConnectionException(
                f"Elasticsearch insert preview failed: {str(e)}",
                "ELASTICSEARCH_INSERT_PREVIEW_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )

    def _handle_delete_preview(self, request: DatabaseConnectionRequest, index_name: str, query_body: Dict[str, Any],
                               limit: int) -> Tuple[List[Dict], List[str], int]:
        """
        Handle DELETE operations by showing a preview of what would be deleted.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            index_name (str): Name of the Elasticsearch index.
            query_body (Dict[str, Any]): Elasticsearch DSL query body.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (preview data, columns, total count).
        
        Raises:
            DatabaseConnectionException: If preview generation fails.
        """
        try:
            es_service = ElasticsearchService()

            # Extract the inner query from delete_by_query structure
            search_query_body = query_body.copy()
            if "delete_by_query" in query_body:
                inner_query = query_body.get("delete_by_query", {}).get("query", {})
                search_query_body = {"query": inner_query}
                self.logger.info("DELETE query detected - showing preview only")
            elif "delete" in query_body:
                inner_query = query_body.get("delete", {}).get("query", {})
                search_query_body = {"query": inner_query}
                self.logger.info("DELETE query detected - showing preview only")

            # Execute the query as a search to show what would be deleted
            data_list, total_count = es_service.execute_elasticsearch_query(
                request,
                index_name,
                search_query_body,
                page=1,
                limit=limit
            )

            # Extract columns with smart filtering
            columns = self._extract_columns(data_list)

            return data_list, columns, total_count

        except Exception as e:
            self.logger.error(ERROR_ELASTICSEARCH_DELETE_PREVIEW_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_ELASTICSEARCH_DELETE_PREVIEW_FAILED.format(error=str(e)),
                "ELASTICSEARCH_DELETE_PREVIEW_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )

    def _handle_update_preview(self, request: DatabaseConnectionRequest, index_name: str, query_body: Dict[str, Any],
                               limit: int) -> Tuple[List[Dict], List[str], int]:
        """
        Handle UPDATE operations by showing a preview of what would be updated.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            index_name (str): Name of the Elasticsearch index.
            query_body (Dict[str, Any]): Elasticsearch DSL query body.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (preview data, columns, total count).
        
        Raises:
            DatabaseConnectionException: If preview generation fails.
        """
        try:
            es_service = ElasticsearchService()

            # Extract the inner query from update_by_query structure
            search_query_body = query_body.copy()
            if "update_by_query" in query_body:
                update_query = query_body.get("update_by_query", {})
                inner_query = update_query.get("query", {})
                search_query_body = {"query": inner_query}
                self.logger.info("UPDATE query detected - showing preview only")
            elif "script" in query_body:
                inner_query = query_body.get("query", {})
                search_query_body = {"query": inner_query}
                self.logger.info("UPDATE query detected (script) - showing preview only")

            # Execute the query as a search to show what would be updated
            data_list, total_count = es_service.execute_elasticsearch_query(
                request,
                index_name,
                search_query_body,
                page=1,
                limit=limit
            )

            # Extract columns with smart filtering
            columns = self._extract_columns(data_list)

            return data_list, columns, total_count

        except Exception as e:
            self.logger.error(ERROR_ELASTICSEARCH_UPDATE_PREVIEW_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_ELASTICSEARCH_UPDATE_PREVIEW_FAILED.format(error=str(e)),
                "ELASTICSEARCH_UPDATE_PREVIEW_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )

    async def _handle_update_execution(self, request: DatabaseConnectionRequest, index_name: str, query_body: Dict[str, Any],
                                       limit: int) -> Tuple[List[Dict], List[str], int]:
        """
        Execute Elasticsearch UPDATE query (when bypass_safety_checks is enabled).
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            index_name (str): Name of the Elasticsearch index.
            query_body (Dict[str, Any]): Elasticsearch DSL query body.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result data, columns, total count).
        
        Raises:
            DatabaseConnectionException: If UPDATE execution fails.
        """
        try:
            es_service = ElasticsearchService()

            # Extract script and query from the request
            payload = query_body
            if "update_by_query" in query_body:
                payload = query_body.get("update_by_query", {})

            script = payload.get("script", {})
            query = payload.get("query", {})

            # Execute the UPDATE with refresh
            es_service.execute_elasticsearch_update(
                request,
                index_name,
                script,
                query
            )

            # Add a small delay to ensure Elasticsearch refresh
            await asyncio.sleep(0.1)

            # Fetch updated documents
            search_query_body = {"query": query}
            data_list, total_count = es_service.execute_elasticsearch_query(
                request,
                index_name,
                search_query_body,
                page=1,
                limit=limit
            )

            # Extract columns with smart filtering
            columns = self._extract_columns(data_list)

            # Return updated documents
            return data_list, columns, total_count

        except Exception as e:
            self.logger.error(f"Elasticsearch update execution failed: {str(e)}")
            raise DatabaseConnectionException(
                f"Elasticsearch update execution failed: {str(e)}",
                "ELASTICSEARCH_UPDATE_EXECUTION_ERROR",
                {"index": index_name, "query": query_body, "error": str(e)}
            )
