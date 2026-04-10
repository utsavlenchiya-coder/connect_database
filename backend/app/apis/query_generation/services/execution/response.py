"""Response Builder Service.

Handles building consistent API responses for query generation endpoints.
Includes response data formatting, file responses, and message building.

Performance optimizations:
- Async schema fetching with parallel table fetching
- Schema caching to reduce redundant database queries
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from app.apis.connection import utils as conn_utils
from app.apis.connection.drivers.schema_batch_fetcher import fetch_batch_schemas
from app.apis.connection.drivers.sqlite import SQLiteService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.connection.services.connection_manager import connection_manager
from app.apis.query_executor import utils as qe_utils
from app.apis.query_generation.services.analysis.cache import schema_cache
from app.core.constants import (
    WARNING_NEO4J_DELETE_BLOCKED,
    WARNING_NEO4J_WRITE_BLOCKED,
    WARNING_DELETE_BLOCKED_SAFETY,
    WARNING_CRITICAL_DDL_BLOCKED,
    WARNING_ELASTICSEARCH_CACHED_SCHEMA_MISSING_INDEX,
    WARNING_ELASTICSEARCH_INVALID_SCHEMA_STRUCTURE,
    WARNING_ELASTICSEARCH_SCHEMA_MISSING_INDEX,
    WARNING_ELASTICSEARCH_FAILED_FETCH_FIRST_INDEX,
    WARNING_ELASTICSEARCH_FAILED_FETCH_INDEX_NO_FALLBACK,
    WARNING_WRITE_OPERATION_BLOCKED,
    WARNING_CHANGES_NOT_PERSISTED,
    WARNING_INSERT_REQUIRES_MANUAL,
    WARNING_UPDATE_BLOCKED_SAFETY,
    LOG_CACHE_HIT_SCHEMA_TEMPLATE,
    LOG_CACHE_MISS_SCHEMA_TEMPLATE,
    LOG_CACHE_HIT_AFTER_WAIT_TEMPLATE,
    LOG_CACHE_HIT_READY_TEMPLATE,
    LOG_SCHEMA_FETCHED_TEMPLATE,
    LOG_SCHEMA_FETCHED_BATCH_TEMPLATE,
    LOG_NEO4J_RELATIONSHIPS_FETCHED_TEMPLATE,
    ERROR_FALLBACK_SCHEMA_FETCH_FAILED,
    WARNING_FAILED_FETCH_SCHEMA_ELASTICSEARCH_INDEX,
    WARNING_FAILED_FETCH_SCHEMA_TABLE,
    WARNING_BATCH_SCHEMA_FETCH_FAILED,
    WARNING_FAILED_FETCH_SCHEMA_NEO4J_LABEL,
    WARNING_FAILED_FETCH_RELATIONSHIPS_NEO4J,
    SUCCESS_INSERT_QUERY_EXECUTED_SQLITE
)
from app.core.schemas import DetailedResponse
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)


class ResponseBuilder:
    """Service for building consistent API responses.
    
    Provides methods for building standardized API responses for query
    generation endpoints, including success responses, error responses,
    and file responses. Also handles database schema fetching with caching
    and parallel processing optimizations.
    
    Attributes:
        logger: Logger instance for this class.
    """

    def __init__(self):
        """Initialize response builder.
        
        Sets up the response builder with a logger instance.
        """
        self.logger = logger

    async def fetch_database_schema(
            self,
            conn_request: DatabaseConnectionRequest,
            use_cache: bool = True,
            wait_for_prefetch: bool = True
    ) -> Dict[str, Any]:
        """Fetch comprehensive database schema with caching and parallel fetching.
        
        Fetches database schema with support for caching and parallel table
        fetching. First checks cache, then waits for prefetch if in progress,
        and finally fetches fresh schema if needed. Supports PostgreSQL, MySQL,
        SQLite, Neo4j, and Elasticsearch databases.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            use_cache (bool): Whether to use schema cache. Defaults to True.
            wait_for_prefetch (bool): If True, wait for prefetch to complete if in
                progress. Defaults to True.
            
        Returns:
            Dictionary containing database schema with 'tables' key for SQL
            databases or 'nodes' and 'relationships' for Neo4j.
        """
        schema_start = time.time()

        # Try cache first
        if use_cache:
            cached_schema = await self._try_get_cached_schema(
                conn_request, schema_start, wait_for_prefetch
            )
            if cached_schema is not None:
                return cached_schema

        # Fetch fresh schema
        schema = await self._fetch_schema_by_type(conn_request)

        # Cache the schema
        await self._cache_schema_if_enabled(
            conn_request, schema, use_cache, schema_start
        )

        return schema

    async def _try_get_cached_schema(
            self,
            conn_request: DatabaseConnectionRequest,
            schema_start: float,
            wait_for_prefetch: bool
    ) -> Optional[Dict[str, Any]]:
        """Try to get schema from cache or wait for prefetch.
        
        Attempts to retrieve schema from cache. If not found and prefetch
        is in progress, optionally waits for prefetch to complete.
        
        **Elasticsearch-Specific Validation:**
        For Elasticsearch, validates that the cached schema contains the requested
        index name. If the cached schema doesn't have the requested index, treats
        it as a cache miss and fetches fresh schema. This ensures index-specific
        cache integrity.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            schema_start (float): Timestamp when schema fetching started (for logging).
            wait_for_prefetch (bool): Whether to wait for prefetch if in progress.
            
        Returns:
            Cached schema dictionary if found and valid, None otherwise.
        """
        # Check cache directly
        cached_schema = schema_cache.get(conn_request)
        if cached_schema is not None:
            # For Elasticsearch, validate that cached schema contains the requested index
            if conn_request.database_type == "elasticsearch" and conn_request.database:
                requested_index = conn_request.database.strip()
                tables = cached_schema.get('tables', {})

                # Check if the requested index is in the cached schema
                if requested_index not in tables:
                    cache_key = f"{conn_request.host}/{requested_index}"
                    self.logger.warning(
                        WARNING_ELASTICSEARCH_CACHED_SCHEMA_MISSING_INDEX.format(
                            requested_index=requested_index,
                            cached_indices=list(tables.keys())
                        )
                    )
                    return None  # Cache miss - schema doesn't have the requested index

                # Validate schema structure for Elasticsearch
                index_schema = tables.get(requested_index)
                if not index_schema or not isinstance(index_schema, (list, dict)):
                    self.logger.warning(
                        WARNING_ELASTICSEARCH_INVALID_SCHEMA_STRUCTURE.format(
                            requested_index=requested_index,
                            additional_info=""
                        )
                    )
                    return None  # Invalid schema structure

            # Cache hit - schema is valid
            schema_time = time.time() - schema_start
            cache_key = f"{conn_request.host}/{conn_request.database}"
            self.logger.info(
                LOG_CACHE_HIT_SCHEMA_TEMPLATE.format(key=cache_key) +
                f" (took {schema_time:.3f}s)"
            )

            # For Elasticsearch, log which index is being used from cache
            if conn_request.database_type == "elasticsearch" and conn_request.database:
                self.logger.info(
                    f"✅ [ELASTICSEARCH] Using cached schema for index: '{conn_request.database}'"
                )

            return cached_schema

        # Handle prefetch scenarios
        if wait_for_prefetch:
            return await self._wait_for_prefetch_if_needed(
                conn_request, schema_start
            )

        cache_key = f"{conn_request.host}/{conn_request.database}"
        self.logger.warning(
            LOG_CACHE_MISS_SCHEMA_TEMPLATE.format(key=cache_key) + " - will fetch"
        )
        return None

    async def _wait_for_prefetch_if_needed(
            self,
            conn_request: DatabaseConnectionRequest,
            schema_start: float
    ) -> Optional[Dict[str, Any]]:
        """Wait for prefetch and check cache.
        
        Waits for prefetch operation to complete if in progress, then checks
        cache again. Also checks cache one more time if prefetch just completed.
        
        **Elasticsearch-Specific Validation:**
        For Elasticsearch, validates that the cached schema contains the requested
        index name before returning it.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            schema_start (float): Timestamp when schema fetching started (for logging).
            
        Returns:
            Cached schema dictionary if found and valid, None otherwise.
        """
        if schema_cache.is_prefetch_in_progress(conn_request):
            self.logger.info(
                f"⏳ [WAITING] Prefetch in progress for "
                f"{conn_request.host}/{conn_request.database}, waiting..."
            )
            prefetch_completed = await schema_cache.wait_for_prefetch(
                conn_request, max_wait_seconds=10.0
            )

            if prefetch_completed:
                cached_schema = schema_cache.get(conn_request)
                # Validate cached schema for Elasticsearch
                if cached_schema is not None:
                    if self._validate_elasticsearch_cached_schema(cached_schema, conn_request):
                        schema_time = time.time() - schema_start
                        self.logger.info(
                            LOG_CACHE_HIT_AFTER_WAIT_TEMPLATE.format(time=schema_time)
                        )
                        return cached_schema
                    else:
                        # Invalid schema, treat as cache miss
                        return None
        else:
            # Check one more time in case prefetch just completed
            cached_schema = schema_cache.get(conn_request)
            if cached_schema is not None:
                # Validate cached schema for Elasticsearch
                if self._validate_elasticsearch_cached_schema(cached_schema, conn_request):
                    schema_time = time.time() - schema_start
                    self.logger.info(
                        LOG_CACHE_HIT_READY_TEMPLATE.format(time=schema_time)
                    )
                    return cached_schema
                else:
                    # Invalid schema, treat as cache miss
                    return None

        return None

    def _validate_elasticsearch_cached_schema(
            self,
            cached_schema: Dict[str, Any],
            conn_request: DatabaseConnectionRequest
    ) -> bool:
        """Validate that cached Elasticsearch schema contains the requested index.
        
        For Elasticsearch, ensures that the cached schema actually contains the
        requested index name. This prevents using cached schemas from different
        indices.
        
        Args:
            cached_schema (Dict[str, Any]): Cached schema dictionary.
            conn_request (DatabaseConnectionRequest): Database connection request object.
            
        Returns:
            bool: True if schema is valid and contains the requested index, False otherwise.
        """
        # Only validate for Elasticsearch
        if conn_request.database_type != "elasticsearch":
            return True  # No validation needed for other DB types

        # If no index specified, can't validate
        if not conn_request.database or not conn_request.database.strip():
            return True  # Will be handled by first index fetch logic

        requested_index = conn_request.database.strip()
        tables = cached_schema.get('tables', {})

        # Check if the requested index is in the cached schema
        if requested_index not in tables:
            self.logger.warning(
                WARNING_ELASTICSEARCH_CACHED_SCHEMA_MISSING_INDEX.format(
                    requested_index=requested_index,
                    cached_indices=list(tables.keys())
                )
            )
            return False

        # Validate schema structure
        index_schema = tables.get(requested_index)
        if not index_schema or not isinstance(index_schema, (list, dict)):
            self.logger.warning(
                WARNING_ELASTICSEARCH_INVALID_SCHEMA_STRUCTURE.format(
                    requested_index=requested_index,
                    additional_info=f"Schema type: {type(index_schema)}. "
                )
            )
            return False

        # Schema is valid
        self.logger.debug(
            f"✅ [ELASTICSEARCH] Cached schema validated - contains index '{requested_index}'"
        )
        return True

    async def _fetch_schema_by_type(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch schema based on database type.
        
        Routes schema fetching to the appropriate method based on database type.
        Supports Neo4j, Elasticsearch, and SQL databases (PostgreSQL, MySQL,
        SQLite).
        
        **Elasticsearch Index-Specific Caching:**
        For Elasticsearch, this method implements index-specific schema fetching:
        - If database field is set (contains index name), fetches only that index
        - If database field is empty, fetches the first available index (for prefetch)
        - Each index is cached separately with an index-specific cache key
        - Other indices are fetched on-demand when selected, without affecting cached indices
        - This optimization applies ONLY to Elasticsearch; other databases remain unchanged
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
                For Elasticsearch, the database field should contain the index name.
            
        Returns:
            Dictionary containing database schema appropriate for the database type.
            For Elasticsearch, returns schema with 'tables' key containing the index schema.
        """
        self.logger.info(
            f"Fetching database schema for "
            f"{conn_request.host}/{conn_request.database}..."
        )

        if conn_request.database_type == "neo4j":
            return await self._fetch_neo4j_schema_async(conn_request)
        elif conn_request.database_type == "elasticsearch":
            # For Elasticsearch, always use single index fetching
            # If database field is empty or None, fetch first index
            if conn_request.database and conn_request.database.strip():
                # Index specified - fetch that index
                self.logger.info(
                    f"🔍 [ELASTICSEARCH] Index specified in request: '{conn_request.database}' - fetching schema for this index")
                return await self._fetch_elasticsearch_single_index_schema_async(conn_request)
            else:
                # No index specified - fetch first available index
                self.logger.info("🔍 [ELASTICSEARCH] No index specified - fetching first available index")
                return await self._fetch_elasticsearch_first_index_schema_async(conn_request)
        else:
            return await self._fetch_sql_schema_async(conn_request)

    async def _cache_schema_if_enabled(
            self,
            conn_request: DatabaseConnectionRequest,
            schema: Dict[str, Any],
            use_cache: bool,
            schema_start: float
    ) -> None:
        """Cache schema if caching is enabled.
        
        Caches the fetched schema if caching is enabled. Logs schema fetching
        time and table/node count.
        
        **Elasticsearch-Specific Caching:**
        For Elasticsearch, ensures the schema is properly structured with the index
        name as the key in the 'tables' dictionary. This enables index-specific
        cache validation and retrieval.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            schema (Dict[str, Any]): Schema dictionary to cache.
            use_cache (bool): Whether caching is enabled.
            schema_start (float): Timestamp when schema fetching started (for logging).
        """
        schema_time = time.time() - schema_start

        # For Elasticsearch, validate schema structure before caching
        if conn_request.database_type == "elasticsearch" and conn_request.database:
            requested_index = conn_request.database.strip()
            tables = schema.get('tables', {})

            # Ensure the requested index is in the schema
            if requested_index not in tables:
                self.logger.warning(
                    WARNING_ELASTICSEARCH_SCHEMA_MISSING_INDEX.format(
                        requested_index=requested_index,
                        schema_indices=list(tables.keys())
                    )
                )
            else:
                self.logger.debug(
                    f"✅ [ELASTICSEARCH] Schema validated - contains index '{requested_index}' "
                    f"with {len(tables[requested_index]) if isinstance(tables[requested_index], list) else 'N/A'} fields"
                )

        table_count = (
            len(schema.get('tables', {})) if 'tables' in schema
            else len(schema.get('nodes', {}))
        )
        self.logger.info(
            LOG_SCHEMA_FETCHED_TEMPLATE.format(time=schema_time, count=table_count)
        )

        if use_cache:
            await asyncio.to_thread(schema_cache.set, conn_request, schema)

            # Log cache details for Elasticsearch
            if conn_request.database_type == "elasticsearch" and conn_request.database:
                cache_key = schema_cache._get_cache_key(conn_request)
                self.logger.info(
                    f"💾 [ELASTICSEARCH] Schema cached for index '{conn_request.database}' "
                    f"(cache key: {cache_key[:16]}...)"
                )
            else:
                self.logger.info("💾 Schema cached for future requests")

    def fetch_database_schema_sync(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Synchronous version for backward compatibility.
        
        DEPRECATED: Use fetch_database_schema() instead.
        
        Synchronous wrapper around the async fetch_database_schema method.
        This method is deprecated and should not be used in new code.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
    
        Returns:
            Dict[str, Any]: Dictionary containing database schema.
        """
        self.logger.warning("Using deprecated sync schema fetching. Consider migrating to async version.")
        return asyncio.run(self.fetch_database_schema(conn_request, use_cache=True))

    async def _fetch_elasticsearch_first_index_schema_async(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch Elasticsearch schema for the first available index (async).
        
        Fetches schema for the first Elasticsearch index when no specific index
        is specified. This is used during prefetch to cache the first index.
        
        **Elasticsearch Index-Specific Caching:**
        This method is part of the index-specific caching implementation. When
        the database field is empty, it fetches the first available index and
        updates conn_request.database to ensure proper cache key generation.
        Each index gets its own cache entry, enabling on-demand fetching of
        other indices without affecting cached indices.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
                The database field may be empty. Will be updated to first index name
                for proper cache key generation.
            
        Returns:
            Dictionary containing schema with 'tables' key mapping to the
            first index schema. Returns empty schema if no indices found or on error.
        """
        self.logger.info("🔍 [ELASTICSEARCH] No index specified, fetching first available index for prefetch...")
        schema = {"tables": {}}

        try:
            # Get list of indices
            tables_response = await connection_manager.get_tables(conn_request, include_row_counts=False)

            if isinstance(tables_response, list) and len(tables_response) > 0:
                # Get first index name
                first_index = tables_response[0]
                first_index_name = first_index.get("name", first_index) if isinstance(first_index,
                                                                                      dict) else first_index

                self.logger.info(
                    f"📋 [ELASTICSEARCH] Found {len(tables_response)} indices, fetching schema for first index: {first_index_name}")

                # Fetch schema for first index
                table_schema = await connection_manager.get_table_schema(
                    conn_request,
                    first_index_name
                )
                schema["tables"][first_index_name] = table_schema

                # Update conn_request.database to the first index for proper caching
                # This ensures the cache key includes the index name
                conn_request.database = first_index_name

                self.logger.info(f"✅ [ELASTICSEARCH] Fetched and cached schema for index: {first_index_name}")
            else:
                self.logger.warning("⚠️ [ELASTICSEARCH] No indices found in cluster")
                return schema
        except Exception as e:
            self.logger.warning(
                WARNING_ELASTICSEARCH_FAILED_FETCH_FIRST_INDEX.format(error=str(e))
            )
            # Return empty schema on error
            return schema

        return schema

    async def _fetch_elasticsearch_single_index_schema_async(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch Elasticsearch schema for a single selected index (async).
        
        Fetches schema for the specific Elasticsearch index specified in
        conn_request.database. This enables index-specific caching where each
        index has its own cache entry.
        
        **Elasticsearch Index-Specific Caching:**
        This method is part of the index-specific caching implementation. It
        fetches only the specified index, which is then cached with an index-specific
        cache key. Other indices are fetched on-demand when selected, ensuring
        efficient memory usage and faster query generation for frequently used indices.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object with database
                field set to the index name.
            
        Returns:
            Dictionary containing schema with 'tables' key mapping to the
            index schema. Returns empty schema if index fetch fails (no fallback
            to all indices to maintain index-specific caching behavior).
        """
        index_name = conn_request.database
        self.logger.info(f"🔍 [ELASTICSEARCH] Fetching schema for selected index: {index_name}")
        schema = {"tables": {}}

        try:
            # ConnectionManager.get_table_schema is async and handles threadoffloading internally
            table_schema = await connection_manager.get_table_schema(
                conn_request,
                index_name
            )
            schema["tables"][index_name] = table_schema
            self.logger.info(
                f"✅ [ELASTICSEARCH] Fetched schema for index: {index_name} (will be cached with index-specific key)")
        except Exception as e:
            self.logger.warning(
                WARNING_FAILED_FETCH_SCHEMA_ELASTICSEARCH_INDEX.format(index_name=index_name, error=str(e)))
            # Don't fallback to all indices - return empty schema
            # This ensures we only cache the requested index and maintain index-specific caching
            self.logger.warning(
                WARNING_ELASTICSEARCH_FAILED_FETCH_INDEX_NO_FALLBACK.format(index_name=index_name)
            )
            return schema

        return schema

    async def _fetch_all_elasticsearch_indices_async(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch schema for all Elasticsearch indices (async, parallel).
        
        Fetches schema for all Elasticsearch indices in parallel for better
        performance. Skips row counts during table listing for optimization.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            
        Returns:
            Dictionary containing schema with 'tables' key mapping index
            names to their schemas.
        """
        schema = {"tables": {}}

        # Get table list
        # OPTIMIZED: Skip row counts for schema fetching
        tables_response = await connection_manager.get_tables(conn_request, include_row_counts=False)

        if isinstance(tables_response, list):
            table_names = [table.get("name", table) if isinstance(table, dict) else table for table in tables_response]

            # Fetch all schemas in parallel
            async def fetch_table_schema(table_name: str):
                try:
                    return table_name, await connection_manager.get_table_schema(
                        conn_request,
                        table_name
                    )
                except Exception as e:
                    self.logger.warning(WARNING_FAILED_FETCH_SCHEMA_TABLE.format(table_name=table_name, error=str(e)))
                    return table_name, None

            # Execute all schema fetches in parallel
            results = await asyncio.gather(*[
                fetch_table_schema(table_name) for table_name in table_names
            ])

            # Build schema dict from results
            for table_name, table_schema in results:
                if table_schema is not None:
                    schema["tables"][table_name] = table_schema

        return schema

    async def _fetch_sql_schema_async(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch schema for SQL databases with OPTIMIZED unified batch fetching.
        
        Fetches schema for SQL databases (PostgreSQL, MySQL, SQLite) using
        optimized batch fetching. Uses unified batch schema fetcher for
        supported databases, which uses a single connection for all schema
        fetches, eliminating connection overhead. Falls back to parallel
        individual fetches for unsupported databases or if batch fetch fails.
        
        Performance improvement: ~10-20x faster for databases with many tables.
        Skips row counts during table listing for optimization.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            
        Returns:
            Dictionary containing schema with 'tables' key mapping table
            names to their column schemas.
        """
        # Get table list (must be done first)
        # OPTIMIZED: Skip row counts for schema fetching (saves 5-15 seconds!)
        # We don't need row counts for LLM query generation
        tables_response = await connection_manager.get_tables(conn_request, include_row_counts=False)

        # Extract table names from the response
        if isinstance(tables_response, list):
            table_names = [table.get("name", table) if isinstance(table, dict) else table for table in tables_response]
        else:
            table_names = []

        self.logger.info(f"Found {len(table_names)} tables: {table_names}")

        if not table_names:
            self.logger.warning("No tables found in database")
            return {"tables": {}}

        # Try unified batch schema fetcher first (PostgreSQL, MySQL, SQLite)
        db_type = conn_request.database_type.lower()
        if db_type in ["postgresql", "mysql", "sqlite"]:
            try:
                self.logger.info(f"Using unified batch schema fetcher for {db_type}...")
                start_time = time.time()

                schema_dict = await fetch_batch_schemas(
                    conn_request,
                    table_names
                )

                elapsed = time.time() - start_time
                successful_count = sum(1 for v in schema_dict.values() if v)
                self.logger.info(
                    LOG_SCHEMA_FETCHED_BATCH_TEMPLATE.format(
                        successful=successful_count,
                        total=len(table_names),
                        time=elapsed
                    )
                )

                return {"tables": schema_dict}
            except Exception as e:
                self.logger.warning(WARNING_BATCH_SCHEMA_FETCH_FAILED.format(db_type=db_type, error=str(e)))
                # Fall through to parallel individual fetches

        # Fallback: Parallel individual fetches for unsupported databases or if batch fails
        self.logger.info(f"Using parallel individual schema fetches for {db_type}...")
        start_time = time.time()

        async def fetch_table_schema(table_name: str):
            """Fetch schema for a single table."""
            try:
                # ConnectionManager.get_table_schema is async and handles threadoffloading internally
                return table_name, await connection_manager.get_table_schema(
                    conn_request,
                    table_name
                )
            except Exception as e:
                self.logger.warning(f"Failed to fetch schema for table {table_name}: {str(e)}")
                return table_name, []

        # Execute all schema fetches in parallel
        results = await asyncio.gather(*[
            fetch_table_schema(table_name) for table_name in table_names
        ])

        # Build schema dict from results
        schema_dict = {}
        for table_name, table_schema in results:
            schema_dict[table_name] = table_schema

        elapsed = time.time() - start_time
        successful_count = sum(1 for v in schema_dict.values() if v)
        self.logger.info(
            f"✅ Fetched schema for {successful_count}/{len(table_names)} tables in {elapsed:.2f}s (parallel)")

        return {"tables": schema_dict}

    async def _try_fallback_schema_async(
            self,
            conn_request: DatabaseConnectionRequest,
            table_name: str
    ) -> List:
        """Try fallback method to get table schema (async).
        
        Attempts to fetch table schema using SQLiteService as a fallback
        method if the primary method fails.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            table_name (str): Name of the table to fetch schema for.
            
        Returns:
            List of column dictionaries. Returns empty list if fallback fails.
        """
        try:
            sqlite_service = SQLiteService()
            return await asyncio.to_thread(
                sqlite_service.get_table_schema,
                conn_request,
                table_name
            )
        except Exception as e:
            self.logger.error(ERROR_FALLBACK_SCHEMA_FETCH_FAILED.format(table_name=table_name, error=str(e)))
            return []

    async def _fetch_neo4j_schema_async(
            self,
            conn_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """Fetch Neo4j schema with nodes and relationships (async, parallel).
        
        Fetches Neo4j schema including node labels (with their properties)
        and relationships. Fetches all label schemas in parallel for better
        performance.
        
        Args:
            conn_request (DatabaseConnectionRequest): Database connection request object.
            
        Returns:
            Dictionary containing:
                - nodes: Dictionary mapping label names to their schemas
                - relationships: Dictionary of relationship patterns
                - database_type: "neo4j"
        """
        self.logger.info("Fetching Neo4j schema...")

        # Get Neo4j service
        neo4j_service = connection_manager.get_service(conn_request.database_type)

        # Get all labels (node types)
        labels_response = await asyncio.to_thread(neo4j_service.get_tables, conn_request)

        # Build nodes schema in parallel
        async def fetch_label_schema(label_info):
            """Fetch schema for a single Neo4j label."""
            if isinstance(label_info, dict):
                label_name = label_info.get("name", label_info)
                estimated_rows = label_info.get("estimated_rows", 0)
            else:
                label_name = label_info
                estimated_rows = 0

            try:
                # Get schema for this label
                label_schema = await asyncio.to_thread(
                    neo4j_service.get_table_schema,
                    conn_request,
                    label_name
                )
                self.logger.info(f"Fetched schema for Neo4j label: {label_name}")
                return label_name, {
                    "columns": label_schema,
                    "estimated_rows": estimated_rows,
                    "type": "node_label"
                }
            except Exception as e:
                self.logger.warning(WARNING_FAILED_FETCH_SCHEMA_NEO4J_LABEL.format(label_name=label_name, error=str(e)))
                return label_name, {
                    "columns": [],
                    "estimated_rows": estimated_rows,
                    "type": "node_label"
                }

        # Fetch all label schemas in parallel
        results = await asyncio.gather(*[
            fetch_label_schema(label_info) for label_info in labels_response
        ])

        # Build nodes dict from parallel results
        nodes = dict(results)

        # Fetch actual relationships from Neo4j with source, target, and patterns
        try:
            relationships = await asyncio.to_thread(
                neo4j_service.get_relationships,
                conn_request
            )
            self.logger.info(
                LOG_NEO4J_RELATIONSHIPS_FETCHED_TEMPLATE.format(count=len(relationships))
            )
        except Exception as e:
            self.logger.warning(WARNING_FAILED_FETCH_RELATIONSHIPS_NEO4J.format(error=str(e)))
            relationships = {}

        schema = {
            "nodes": nodes,
            "relationships": relationships,
            "database_type": "neo4j"
        }

        self.logger.info(f"✅ Fetched Neo4j schema: {len(nodes)} nodes, {len(relationships)} relationships")
        return schema

    def build_success_response_data(
            self,
            generated_query: str,
            explanation: str,
            rows: List,
            columns: List,
            total_count: int,
            schema: Dict,
            provider: str,
            processing_time_ms: int,
            conn_request,
            limit: int
    ) -> Dict[str, Any]:
        """Build successful query execution response data.
        
        Constructs a standardized response dictionary for successful query
        executions. Formats query results and includes metadata such as
        processing time, provider, and database type. Also extracts graph_data
        for Neo4j queries if present.
        
        Args:
            generated_query (str): The generated SQL/Cypher query string.
            explanation (str): Human-readable explanation of the query.
            rows (List): Query result rows as a list.
            columns (List): List of column names.
            total_count (int): Total number of rows (before limit).
            schema (Dict): Database schema dictionary.
            provider (str): LLM provider name (string or enum value).
            processing_time_ms (int): Processing time in milliseconds.
            conn_request (DatabaseConnectionRequest): Database connection request object.
            limit (int): Query limit that was applied.
    
        Returns:
            Dictionary containing:
                - generated_query: The executed query
                - explanation: Query explanation
                - rows: Formatted query results
                - columns: Column names
                - row_count: Number of rows returned
                - total_count: Total rows before limit
                - safety_warning: False for successful queries
                - execution_blocked: False for successful queries
                - provider: LLM provider name
                - processing_time_ms: Processing time
                - database_type: Database type
                - limit: Query limit
                - schema: Database schema
                - graph_data: (Optional) Graph data for Neo4j queries
        """
        formatted_results = qe_utils.format_query_results(rows, columns)

        # Extract graph_data from rows if present (for Neo4j queries)
        graph_data = None
        if rows:
            # Check if rows have _graph_data attribute (could be a RowsWithGraphData instance)
            if hasattr(rows, '_graph_data'):
                graph_data = getattr(rows, '_graph_data', None)
            elif hasattr(rows, '__dict__') and '_graph_data' in rows.__dict__:
                graph_data = rows.__dict__.get('_graph_data')

        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": formatted_results,
            "columns": columns,
            "row_count": len(rows),
            "total_count": total_count,
            "safety_warning": False,
            "execution_blocked": False,
            "provider": provider if isinstance(provider, str) else provider.value,
            "processing_time_ms": processing_time_ms,
            "database_type": conn_request.database_type,
            "limit": limit,
            "schema": schema
        }

        # Add graph_data to response if present (for Neo4j)
        if graph_data:
            response_data["graph_data"] = graph_data

        return response_data

    def build_error_response_data(
            self,
            generated_query: str,
            explanation: str,
            provider: str,
            processing_time_ms: int,
            conn_request,
            limit: int,
            error_message: str,
            error_code: str
    ) -> Dict[str, Any]:
        """Build error query execution response data.
        
        Constructs a standardized response dictionary for failed query
        executions. Determines if the query was destructive and builds
        appropriate warning messages. Sets execution_blocked to True.
        
        Args:
            generated_query (str): The generated SQL/Cypher query string.
            explanation (str): Human-readable explanation of the query.
            provider (str): LLM provider name (string or enum value).
            processing_time_ms (int): Processing time in milliseconds.
            conn_request (DatabaseConnectionRequest): Database connection request object.
            limit (int): Query limit that was applied.
            error_message (str): Error message describing what went wrong.
            error_code (str): Error code categorizing the error type.
    
        Returns:
            Dictionary containing:
                - generated_query: The attempted query
                - explanation: Query explanation
                - rows: Empty list
                - columns: Empty list
                - row_count: 0
                - total_count: 0
                - safety_warning: True if query is destructive
                - execution_blocked: True
                - provider: LLM provider name
                - processing_time_ms: Processing time
                - database_type: Database type
                - limit: Query limit
                - error_details: Dictionary with original_error and error_type
                - warning_message: (Optional) Warning message for destructive queries
        """
        # Determine if this is a destructive operation that should show safety warning
        query_upper = generated_query.strip().upper()
        is_destructive = self._is_destructive_query(query_upper, conn_request.database_type)

        # Build warning message for destructive operations
        warning_message = None
        if is_destructive:
            warning_message = self._build_destructive_query_warning(
                query_upper,
                conn_request.database_type,
                error_message
            )

        response_data = {
            "generated_query": generated_query,
            "explanation": explanation,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "total_count": 0,
            "safety_warning": is_destructive,
            "execution_blocked": True,
            "provider": provider if isinstance(provider, str) else provider.value,
            "processing_time_ms": processing_time_ms,
            "database_type": conn_request.database_type,
            "limit": limit,
            "error_details": {
                "original_error": error_message,
                "error_type": error_code
            }
        }

        # Add warning message if present
        if warning_message:
            response_data["warning_message"] = warning_message

        return response_data

    def build_sqlite_delete_response_data(
            self,
            question: str,
            generated_query: str,
            explanation: str,
            file,
            content: bytes,
            provider: str,
            start_time: datetime,
            schema: Dict,
            delete_analysis: Dict
    ) -> Dict[str, Any]:
        """Build response data for SQLite DELETE operations.
        
        Constructs a standardized response dictionary for SQLite DELETE
        operations that were blocked for safety. Includes delete analysis
        information and safety warnings.
        
        Args:
            question (str): User's natural language question.
            generated_query (str): The generated SQL DELETE query.
            explanation (str): Human-readable explanation of the query.
            file (UploadFile): Uploaded SQLite file object.
            content (bytes): File content as bytes.
            provider (str): LLM provider name.
            start_time (datetime): Query start timestamp.
            schema (Dict): Database schema dictionary.
            delete_analysis (Dict): DELETE operation impact analysis dictionary.
    
        Returns:
            Dictionary containing:
                - question: Original question
                - generated_query: The DELETE query
                - explanation: Query explanation
                - results: Empty list
                - columns: Empty list
                - row_count: 0
                - execution_time_ms: Processing time in milliseconds
                - database_type: "sqlite"
                - filename: Original filename
                - file_size: File size in bytes
                - safety_warning: True
                - execution_blocked: True
                - delete_analysis: DELETE impact analysis
                - warning_message: Safety warning message
                - schema: Database schema
                - provider: LLM provider name
                - processing_time_ms: Processing time
        """
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        return {
            "question": question,
            "generated_query": generated_query,
            "explanation": explanation,
            "results": [],
            "columns": [],
            "row_count": 0,
            "execution_time_ms": processing_time_ms,
            "database_type": "sqlite",
            "filename": file.filename,
            "file_size": len(content),
            "safety_warning": True,
            "execution_blocked": True,
            "delete_analysis": delete_analysis,
            "warning_message": WARNING_DELETE_BLOCKED_SAFETY,
            "schema": schema,
            "provider": provider,
            "processing_time_ms": processing_time_ms
        }

    def build_sqlite_insert_response_data(
            self,
            question: str,
            generated_query: str,
            explanation: str,
            file,
            content: bytes,
            provider: str,
            start_time: datetime,
            schema: Dict,
            insert_warning: Optional[Dict]
    ) -> Dict[str, Any]:
        """Build response data for SQLite INSERT operations.
        
        Constructs a standardized response dictionary for SQLite INSERT
        operations that require manual execution. Includes insert warning
        information about missing required columns.
        
        Args:
            question (str): User's natural language question.
            generated_query (str): The generated SQL INSERT query.
            explanation (str): Human-readable explanation of the query.
            file (UploadFile): Uploaded SQLite file object.
            content (bytes): File content as bytes.
            provider (str): LLM provider name.
            start_time (datetime): Query start timestamp.
            schema (Dict): Database schema dictionary.
            insert_warning (Optional[Dict]): Optional dictionary containing INSERT warning
                information (missing columns, sample data, etc.).
    
        Returns:
            Dictionary containing:
                - question: Original question
                - generated_query: The INSERT query
                - explanation: Query explanation
                - results: Empty list
                - columns: Empty list
                - row_count: 0
                - execution_time_ms: Processing time in milliseconds
                - database_type: "sqlite"
                - filename: Original filename
                - file_size: File size in bytes
                - safety_warning: True
                - execution_blocked: True
                - insert_warning: INSERT warning information
                - warning_message: Manual execution required message
                - schema: Database schema
                - provider: LLM provider name
                - processing_time_ms: Processing time
        """
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        return {
            "question": question,
            "generated_query": generated_query,
            "explanation": explanation,
            "results": [],
            "columns": [],
            "row_count": 0,
            "execution_time_ms": processing_time_ms,
            "database_type": "sqlite",
            "filename": file.filename,
            "file_size": len(content),
            "safety_warning": True,
            "execution_blocked": True,
            "insert_warning": insert_warning,
            "warning_message": WARNING_INSERT_REQUIRES_MANUAL,
            "schema": schema,
            "provider": provider,
            "processing_time_ms": processing_time_ms
        }

    def build_sqlite_update_response_data(
            self,
            question: str,
            generated_query: str,
            explanation: str,
            file,
            content: bytes,
            provider: str,
            start_time: datetime,
            schema: Dict,
            update_analysis: Dict
    ) -> Dict[str, Any]:
        """Build response data for SQLite UPDATE operations.
        
        Constructs a standardized response dictionary for SQLite UPDATE
        operations that were blocked for safety. Includes update impact
        analysis information.
        
        Args:
            question (str): User's natural language question.
            generated_query (str): The generated SQL UPDATE query.
            explanation (str): Human-readable explanation of the query.
            file (UploadFile): Uploaded SQLite file object.
            content (bytes): File content as bytes.
            provider (str): LLM provider name.
            start_time (datetime): Query start timestamp.
            schema (Dict): Database schema dictionary.
            update_analysis (Dict): UPDATE operation impact analysis dictionary.
    
        Returns:
            Dictionary containing:
                - question: Original question
                - generated_query: The UPDATE query
                - explanation: Query explanation
                - results: Empty list
                - columns: Empty list
                - row_count: 0
                - execution_time_ms: Processing time in milliseconds
                - database_type: "sqlite"
                - filename: Original filename
                - file_size: File size in bytes
                - safety_warning: True
                - execution_blocked: True
                - impact_analysis: UPDATE impact analysis
                - warning_message: Safety warning message
                - schema: Database schema
                - provider: LLM provider name
                - processing_time_ms: Processing time
        """
        processing_time_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)

        return {
            "question": question,
            "generated_query": generated_query,
            "explanation": explanation,
            "results": [],
            "columns": [],
            "row_count": 0,
            "execution_time_ms": processing_time_ms,
            "database_type": "sqlite",
            "filename": file.filename,
            "file_size": len(content),
            "safety_warning": True,
            "execution_blocked": True,
            "impact_analysis": update_analysis,
            "warning_message": WARNING_UPDATE_BLOCKED_SAFETY,
            "schema": schema,
            "provider": provider,
            "processing_time_ms": processing_time_ms
        }

    def create_file_response(
            self,
            temp_file_path: str,
            original_filename: str,
            file_extension: str,
            row_count: int,
            execution_time: int
    ) -> FileResponse:
        """Create FileResponse for modified database download.
        
        Creates a FastAPI FileResponse for downloading a modified SQLite
        database file. Generates a new filename with modification indicator
        and includes metadata in response headers.
        
        Args:
            temp_file_path (str): Path to temporary database file.
            original_filename (str): Original uploaded filename.
            file_extension (str): File extension (e.g., ".db", ".sqlite").
            row_count (int): Number of rows affected by the operation.
            execution_time (int): Execution time in milliseconds.
    
        Returns:
            FileResponse: FastAPI FileResponse object configured for database file download
            with appropriate headers and media type.
        """
        self.logger.info(f"Returning modified database file: {original_filename}")
        new_filename = conn_utils.generate_modified_filename(original_filename, file_extension)

        return FileResponse(
            path=temp_file_path,
            filename=new_filename,
            media_type="application/x-sqlite3",
            headers={
                "X-Rows-Inserted": str(row_count),
                "X-Execution-Time-Ms": str(execution_time),
                "X-Original-Filename": original_filename,
                "Content-Disposition": f'attachment; filename="{new_filename}"'
            }
        )

    def create_json_response(
            self,
            temp_file_path: str,
            sql_query: str,
            row_count: int,
            execution_time: int,
            filename: str
    ) -> Dict[str, Any]:
        """Create JSON response for INSERT execution.
        
        Creates a JSON response for INSERT operations executed on temporary
        database files. Cleans up the temporary file and includes a warning
        that changes were made to a temporary copy.
        
        Args:
            temp_file_path (str): Path to temporary database file (will be cleaned up).
            sql_query (str): The executed SQL INSERT query.
            row_count (int): Number of rows inserted.
            execution_time (int): Execution time in milliseconds.
            filename (str): Original database filename.
    
        Returns:
            Dictionary containing:
                - success: True
                - message: Success message with warning about temporary copy
                - data: Dictionary with sql_query, rows_inserted, execution_time_ms,
                    database_type, filename, and warning
        """
        # Clean up temp file
        conn_utils.cleanup_temp_file(temp_file_path)

        return {
            "success": True,
            "message": SUCCESS_INSERT_QUERY_EXECUTED_SQLITE.format(row_count=row_count),
            "data": {
                "sql_query": sql_query,
                "rows_inserted": row_count,
                "execution_time_ms": execution_time,
                "database_type": "sqlite",
                "filename": filename,
                "warning": WARNING_CHANGES_NOT_PERSISTED
            }
        }

    def _is_destructive_query(
            self,
            query_upper: str,
            database_type: str
    ) -> bool:
        """Determine if a query is destructive (write operation).
        
        Checks if a query is a write operation that modifies the database.
        For Neo4j, checks if query starts with write operations. For SQL,
        checks if query starts with write/DDL operations.
        
        Args:
            query_upper (str): Query string in uppercase for case-insensitive matching.
            database_type (str): Type of database (neo4j, postgresql, mysql, sqlite, etc.).
    
        Returns:
            bool: True if query is destructive (write operation), False otherwise.
        """
        # Neo4j write operations - check if query STARTS with write operation
        # Read operations (MATCH, RETURN, OPTIONAL MATCH, CALL) are allowed
        if database_type == "neo4j":
            neo4j_write_ops = ['DELETE', 'CREATE', 'SET', 'REMOVE', 'MERGE', 'DETACH']
            return any(query_upper.startswith(op) for op in neo4j_write_ops)

        # SQL write operations
        sql_write_ops = ['DELETE', 'INSERT', 'UPDATE', 'DROP', 'TRUNCATE', 'ALTER', 'CREATE']
        return any(query_upper.startswith(op) for op in sql_write_ops)

    def _build_destructive_query_warning(
            self,
            query_upper: str,
            database_type: str,
            error_message: str
    ) -> str:
        """Build appropriate warning message for destructive queries.
        
        Constructs a warning message appropriate for the type of destructive
        operation detected. Provides database-specific warnings for Neo4j and
        SQL databases.
        
        Args:
            query_upper (str): Query string in uppercase for pattern matching.
            database_type (str): Type of database (neo4j, postgresql, mysql, sqlite, etc.).
            error_message (str): Original error message to include in warning.
    
        Returns:
            str: Formatted warning message string appropriate for the operation type.
        """
        # Neo4j-specific warnings
        if database_type == "neo4j":
            if 'DELETE' in query_upper:
                return WARNING_NEO4J_DELETE_BLOCKED.format(error_message=error_message)
            elif 'CREATE' in query_upper or 'MERGE' in query_upper:
                return WARNING_NEO4J_WRITE_BLOCKED.format(error_message=error_message)

        # SQL-specific warnings
        if 'DELETE' in query_upper:
            return WARNING_DELETE_BLOCKED_SAFETY
        elif 'DROP' in query_upper or 'TRUNCATE' in query_upper:
            return WARNING_CRITICAL_DDL_BLOCKED

        return WARNING_WRITE_OPERATION_BLOCKED.format(error_message=error_message)

    def create_sql_generation_error_response(
            self,
            question: str,
            tables: List[str],
            error_message: str = None
    ) -> DetailedResponse:
        """Create error response for SQL generation failure.
        
        Constructs a DetailedResponse for cases where SQL generation fails.
        Includes helpful suggestions for the user to rephrase their question
        and lists available tables.
        
        Args:
            question (str): Natural language question that failed to generate SQL.
            tables (List[str]): List of available table names in the database.
            error_message (Optional[str]): Optional custom error message. If None, uses default
                message with suggestions.
    
        Returns:
            DetailedResponse object with:
                - success: False
                - message: Error message with suggestions
                - data: Dictionary containing question, available_tables, and
                    suggestions list
        """
        default_message = (
            f"Unable to generate SQL query from the question: '{question}'. "
            f"Please try rephrasing your question or being more specific. "
            f"Available tables: {', '.join(tables) if tables else 'None'}"
        )

        return DetailedResponse(
            success=False,
            message=error_message or default_message,
            data={
                "question": question,
                "available_tables": tables,
                "suggestions": [
                    "Try being more specific about which table you want to query",
                    "Mention specific columns or conditions",
                    "Use keywords like 'show', 'list', 'count', 'find'",
                    f"Example: 'show all records from {tables[0]}'" if tables else "Example: 'show all users'"
                ]
            }
        )


# Global instance
response_builder = ResponseBuilder()

__all__ = ['ResponseBuilder', 'response_builder']
