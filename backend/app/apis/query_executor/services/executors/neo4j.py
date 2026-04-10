"""
Neo4j Query Executor

Neo4j-specific implementation of the query executor with full graph data support.
"""

import json
import re
from typing import List, Dict, Any, Tuple

from app.apis.connection.schemas import DatabaseConnectionRequest
from app.apis.query_executor.services.executors.base import BaseExecutor
from app.core.constants import (
    ERROR_NEO4J_QUERY_EXECUTION_FAILED,
    ERROR_NEO4J_WRITE_OPERATION_FAILED,
    ERROR_QUERY_EXECUTION_ERROR,
    WARNING_FAILED_CONVERT_NEO4J_TEMPORAL,
    WARNING_FAILED_SERIALIZE_NEO4J_VALUE,
    WARNING_ERROR_VALIDATING_NEO4J_NODES,
    WARNING_ERROR_VALIDATING_NEO4J_MERGE_NODES,
    WARNING_NEO4J_NODE_CREATED_WITH_PROPS,
    WARNING_NEO4J_NODE_CREATED,
    WARNING_NEO4J_NODES_NEWLY_CREATED,
    WARNING_NEO4J_NODES_NEWLY_CREATED_FOOTER,
    NEO4J_TIME_MODULE
)
from app.core.exceptions import DatabaseConnectionException
from neo4j import GraphDatabase
from neo4j.graph import Node, Path, Relationship
from neo4j.time import DateTime, Date, Time, Duration


class Neo4jExecutor(BaseExecutor):
    """
    Neo4j-specific query executor.
    
    Supports Cypher queries with graph data extraction, serialization,
    and comprehensive write operation handling.
    """

    def execute(
            self,
            request: DatabaseConnectionRequest,
            sql_query: str,
            limit: int = 100,
            bypass_safety_checks: bool = False,
            dry_run: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute Cypher query on Neo4j.
        
        Supports both read and write operations. Write operations require bypass_safety_checks=True.
        Uses explicit transactions for write operations to ensure atomicity.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request.
            sql_query (str): Cypher query string.
            limit (int): Maximum number of rows to return.
            bypass_safety_checks (bool): If True, allow write operations.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (rows, columns, total_count).
        
        Raises:
            DatabaseConnectionException: If query execution fails.
        """
        self._validate_neo4j_query(sql_query, bypass_safety_checks)

        is_write_operation = self._is_neo4j_write_operation(sql_query)

        try:
            # Create connection URI
            protocol = "neo4j+s" if request.ssl else "neo4j"
            uri = f"{protocol}://{request.host}:{request.port}"

            # Connect to Neo4j
            driver = GraphDatabase.driver(
                uri,
                auth=(request.username, request.password),
                max_connection_lifetime=30000,
                max_connection_pool_size=1,
                connection_timeout=request.timeout or 10
            )

            try:
                # Use default database if not specified
                database_name = request.database.strip() if request.database and request.database.strip() else 'neo4j'
                # Clean database name - remove any spaces or special characters
                database_name = database_name.replace(' ', '_')

                # Execute query with transaction management for write operations
                with driver.session(database=database_name) as session:
                    if is_write_operation:
                        # Use explicit transaction for write operations
                        return self._execute_neo4j_write(session, sql_query, dry_run)
                    else:
                        # Use auto-commit for read operations
                        return self._execute_neo4j_query(session, sql_query, limit)

            finally:
                driver.close()

        except DatabaseConnectionException:
            raise
        except Exception as e:
            self.logger.error(ERROR_NEO4J_QUERY_EXECUTION_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_NEO4J_QUERY_EXECUTION_FAILED.format(error=str(e)),
                ERROR_QUERY_EXECUTION_ERROR,
                {"query": sql_query, "error": str(e)}
            )

    def _is_neo4j_write_operation(self, sql_query: str) -> bool:
        """
        Check if Neo4j query is a write operation.
        
        Args:
            sql_query (str): Cypher query string.
        
        Returns:
            bool: True if query contains write operations, False otherwise.
        """
        query_upper = sql_query.strip().upper()
        write_operations = ['DELETE', 'CREATE', 'SET', 'REMOVE', 'MERGE', 'DETACH']
        # Check if query starts with a write operation
        starts_with_write = any(query_upper.startswith(op) for op in write_operations)
        # Also check if query contains write operations (for MATCH ... SET ... patterns)
        contains_write = any(
            re.search(rf'\b{re.escape(op)}\b', query_upper) is not None
            for op in write_operations
        )
        return starts_with_write or contains_write

    def _validate_neo4j_query(self, sql_query: str, bypass_safety_checks: bool = False) -> None:
        """
        Validate Neo4j query.
        
        Args:
            sql_query (str): Cypher query string.
            bypass_safety_checks (bool): If True, allow write operations.
        
        Raises:
            DatabaseConnectionException: If query is invalid or write operation requires confirmation.
        """
        query_upper = sql_query.strip().upper()

        # Check if this is a write operation
        if self._is_neo4j_write_operation(sql_query):
            if not bypass_safety_checks:
                raise DatabaseConnectionException(
                    "Write operations (CREATE, DELETE, MERGE, SET, REMOVE, DETACH) require confirmation. "
                    "Please confirm execution to proceed.",
                    "WRITE_OPERATION_REQUIRES_CONFIRMATION",
                    {"query": sql_query, "requires_confirmation": True}
                )

        # For read operations, validate they start with allowed keywords
        if not self._is_neo4j_write_operation(sql_query):
            if not (query_upper.startswith('MATCH') or query_upper.startswith('RETURN') or
                    query_upper.startswith('OPTIONAL') or query_upper.startswith('CALL')):
                raise DatabaseConnectionException(
                    "Neo4j queries must start with MATCH, OPTIONAL MATCH, RETURN, or CALL",
                    "INVALID_QUERY_TYPE",
                    {"query": sql_query}
                )

    def _execute_neo4j_query(self, session, sql_query: str, limit: int) -> Tuple[List, List, int]:
        """
        Execute Neo4j read query and return formatted results.
        
        Args:
            session: Neo4j session object.
            sql_query (str): Cypher query string.
            limit (int): Maximum number of rows to return.
        
        Returns:
            Tuple[List, List, int]: Tuple containing (rows, columns, total_count).
        """
        # Get total count
        total_count = self._get_neo4j_count(session, sql_query)

        # Add LIMIT if not already present
        modified_query = sql_query
        if limit > 0 and 'LIMIT' not in sql_query.upper():
            modified_query = f"{sql_query} LIMIT {limit}"

        result = session.run(modified_query)
        columns = result.keys()

        # Fetch all records and collect graph data
        rows = []
        graph_nodes = {}
        graph_relationships = []

        for record in result:
            row_dict = self._process_neo4j_record(record, columns, graph_nodes, graph_relationships)
            rows.append(row_dict)

        # Build graph data and wrap rows
        graph_data = self._build_graph_data(graph_nodes, graph_relationships)
        rows = self._wrap_rows_with_graph_data(rows, graph_data)

        total_count = total_count or len(rows)
        return rows, list(columns), total_count

    def _execute_neo4j_write(self, session, sql_query: str, dry_run: bool = False) -> Tuple[List[Dict[str, Any]], List[str], int]:
        """
        Execute Neo4j write operation with explicit transaction management.
        
        Args:
            session: Neo4j session object.
            sql_query (str): Cypher write query string.
        
        Returns:
            Tuple[List[Dict[str, Any]], List[str], int]: Tuple containing (result rows, column names, row count).
        
        Raises:
            DatabaseConnectionException: If write operation fails.
        """
        try:
            query_upper = sql_query.strip().upper()

            # For MERGE operations, check which nodes exist BEFORE execution
            nodes_before_execution = {}
            if 'MERGE' in query_upper:
                with session.begin_transaction() as read_tx:
                    if 'MATCH' in query_upper:
                        missing_before = self._validate_neo4j_match_nodes_in_tx(read_tx, sql_query)
                        for node in missing_before:
                            key = f"{node.get('label')}_{node.get('properties', '')}"
                            nodes_before_execution[key] = False
                    else:
                        missing_before = self._validate_neo4j_merge_nodes_in_tx(read_tx, sql_query)
                        for node in missing_before:
                            key = f"{node.get('label')}_{node.get('properties', '')}"
                            nodes_before_execution[key] = False

            # Start explicit transaction for write operation
            with session.begin_transaction() as tx:
                # Modify query to return created nodes if it's a CREATE operation
                modified_query = sql_query

                # For CREATE operations, add RETURN clause if not present
                if query_upper.startswith('CREATE') and 'RETURN' not in query_upper:
                    create_match = re.search(r'CREATE\s+\((\w+)', sql_query, re.IGNORECASE)
                    if create_match:
                        node_var = create_match.group(1)
                        modified_query = f"{sql_query.rstrip(';')} RETURN {node_var}"

                # For MERGE operations, ensure we return something to verify execution
                if 'MERGE' in query_upper and 'RETURN' not in query_upper:
                    if 'MATCH' in query_upper:
                        match_vars = re.findall(r'MATCH\s+\((\w+):', sql_query, re.IGNORECASE)
                        if match_vars:
                            modified_query = f"{sql_query.rstrip(';')} RETURN {match_vars[0]}"

                # Execute query within transaction
                result = tx.run(modified_query)

                # Fetch results
                columns = result.keys()
                rows = []
                graph_nodes = {}
                graph_relationships = []

                for record in result:
                    row_dict = self._process_neo4j_record(record, columns, graph_nodes, graph_relationships)
                    rows.append(row_dict)

                # Build graph data
                graph_data = self._build_graph_data(graph_nodes, graph_relationships)
                rows = self._wrap_rows_with_graph_data(rows, graph_data)

                if dry_run:
                    tx.rollback()
                else:
                    tx.commit()

                # For MERGE operations, check if nodes were newly created
                if 'MERGE' in query_upper and nodes_before_execution:
                    newly_created_nodes = []
                    for key, existed_before in nodes_before_execution.items():
                        if not existed_before:
                            parts = key.split('_', 1)
                            if len(parts) == 2:
                                label = parts[0]
                                props = parts[1] if parts[1] != 'None' else None
                                newly_created_nodes.append({
                                    'label': label,
                                    'properties': props
                                })

                    if newly_created_nodes:
                        warning_msg = self._build_newly_created_nodes_warning(newly_created_nodes)
                        rows = [{
                            'status': 'warning',
                            'message': warning_msg,
                            'operation': 'MERGE',
                            'query': sql_query
                        }]
                        columns = ['status', 'message', 'operation', 'query']
                        return rows, list(columns), len(rows)

                # If no rows returned but operation succeeded, create success message
                if not rows:
                    operation_type = "created" if query_upper.startswith('CREATE') else "modified"
                    rows = [{
                        'status': 'success',
                        'message': (
                            f"Dry run preview successful. Would have {operation_type} node(s) in Neo4j."
                            if dry_run else
                            f'Successfully {operation_type} node(s) in Neo4j'
                        ),
                        'operation': query_upper.split()[0],
                        'query': sql_query
                    }]
                    columns = ['status', 'message', 'operation', 'query']
                elif dry_run and rows:
                    rows = [
                        {
                            **row,
                            'sandbox_mode': True,
                            'message': row.get('message') or 'Dry run preview completed. No changes were committed.'
                        }
                        if isinstance(row, dict) else row
                        for row in rows
                    ]

                return rows, list(columns), len(rows)

        except Exception as e:
            self.logger.error(ERROR_NEO4J_WRITE_OPERATION_FAILED.format(error=str(e)))
            raise DatabaseConnectionException(
                ERROR_NEO4J_WRITE_OPERATION_FAILED.format(error=str(e)),
                ERROR_QUERY_EXECUTION_ERROR,
                {"query": sql_query, "error": str(e)}
            )

    def _process_neo4j_record(self, record, columns, graph_nodes: Dict, graph_relationships: List) -> Dict:
        """Process a single Neo4j record."""
        row_dict = {}
        for key in columns:
            value = record[key]

            # Extract graph data from Neo4j types
            if isinstance(value, Node):
                self._process_neo4j_node(value, graph_nodes)
            elif isinstance(value, Relationship):
                self._process_neo4j_relationship(value, graph_nodes, graph_relationships)

            # Convert Neo4j nodes/relationships to flat dictionaries
            row_dict[key] = self._serialize_neo4j_value(value)
        return row_dict

    def _process_neo4j_node(self, node: Node, graph_nodes: Dict[str, Any]) -> None:
        """Process a Neo4j node and add to graph data."""
        if not isinstance(node, Node):
            return

        node_id = str(node.id)
        if node_id not in graph_nodes:
            graph_nodes[node_id] = {
                'id': node_id,
                'label': ', '.join(node.labels),
                'properties': dict(node.items()),
                'labels': list(node.labels)
            }

    def _process_neo4j_relationship(self, relationship: Relationship, graph_nodes: Dict[str, Any],
                                    graph_relationships: List[Dict[str, Any]]) -> None:
        """Process a Neo4j relationship and add nodes/edges to graph data."""
        if not isinstance(relationship, Relationship):
            return

        start_id = str(relationship.start_node.id)
        end_id = str(relationship.end_node.id)

        # Process start and end nodes
        self._process_neo4j_node(relationship.start_node, graph_nodes)
        self._process_neo4j_node(relationship.end_node, graph_nodes)

        # Add relationship
        graph_relationships.append({
            'id': str(relationship.id),
            'source': start_id,
            'target': end_id,
            'type': relationship.type,
            'properties': dict(relationship.items())
        })

    def _build_graph_data(self, graph_nodes: Dict[str, Any], graph_relationships: List[Dict[str, Any]]) -> Dict[
        str, Any]:
        """Build graph data structure from nodes and relationships."""
        return {
            'nodes': list(graph_nodes.values()),
            'relationships': graph_relationships,
            'has_graph': len(graph_nodes) > 0
        }

    def _wrap_rows_with_graph_data(self, rows: List[Dict[str, Any]], graph_data: Dict[str, Any]) -> List:
        """Wrap rows with graph data."""
        if hasattr(rows, '__dict__'):
            rows.__dict__['_graph_data'] = graph_data
            return rows

        class RowsWithGraphData(list):
            """List subclass that wraps rows with graph data for Neo4j queries."""

            def __init__(self, data, graph_data):
                super().__init__(data)
                self._graph_data = graph_data

        return RowsWithGraphData(rows, graph_data)

    def _convert_to_neo4j_count_query(self, cypher_query: str) -> str | None:
        """Convert a Cypher MATCH query to a COUNT query."""
        try:
            query_without_limit = re.sub(r'\s+LIMIT\s+\d+', '', cypher_query, flags=re.IGNORECASE)
            query_without_skip = re.sub(r'\s+SKIP\s+\d+', '', query_without_limit, flags=re.IGNORECASE)
            query_without_order = re.sub(r'\s+ORDER\s+BY\s+[^;]+(?=LIMIT|SKIP|$)', '', query_without_skip,
                                         flags=re.IGNORECASE)

            return_match = re.search(r'RETURN\s+(\w+)', query_without_order, re.IGNORECASE)
            if return_match:
                var_name = return_match.group(1)
                count_query = re.sub(
                    r'RETURN\s+.+$',
                    f'RETURN count({var_name})',
                    query_without_order,
                    flags=re.IGNORECASE | re.DOTALL
                )
            else:
                count_query = re.sub(
                    r'RETURN\s+.+$',
                    'RETURN count(*)',
                    query_without_order,
                    flags=re.IGNORECASE | re.DOTALL
                )

            return count_query.strip()
        except Exception:
            return None

    def _get_neo4j_count(self, session, sql_query: str) -> int:
        """Get total count for Neo4j query."""
        try:
            count_query = self._convert_to_neo4j_count_query(sql_query)
            if count_query:
                count_result = session.run(count_query)
                count_record = count_result.single()
                if count_record:
                    return count_record[0]
        except Exception as e:
            self.logger.debug(f"Could not get total count for Neo4j: {str(e)}")
        return 0

    def _validate_neo4j_match_nodes_in_tx(self, tx, sql_query: str) -> List[Dict[str, Any]]:
        """Validate that nodes specified in MATCH clause exist before MERGE operation."""
        missing_nodes = []
        try:
            match_pattern = r'MATCH\s+\((\w+):(\w+)(?:\s*\{([^}]+)\})?\)'
            matches = re.finditer(match_pattern, sql_query, re.IGNORECASE)

            for match in matches:
                var_name = match.group(1)
                label = match.group(2)
                props_str = match.group(3) if match.group(3) else None

                if props_str:
                    prop_pairs = re.findall(r'(\w+)\s*:\s*([^,}]+)', props_str)
                    where_conditions = []
                    for prop_name, prop_value in prop_pairs:
                        prop_value = prop_value.strip().strip("'\"")
                        prop_value = prop_value.replace("'", "\\'")
                        where_conditions.append(f"{var_name}.{prop_name} = '{prop_value}'")

                    where_clause = " AND ".join(where_conditions)
                    check_query = f"MATCH ({var_name}:{label}) WHERE {where_clause} RETURN {var_name} LIMIT 1"
                else:
                    check_query = f"MATCH ({var_name}:{label}) RETURN {var_name} LIMIT 1"

                result = tx.run(check_query)
                record = result.single()

                if not record:
                    missing_nodes.append({
                        'variable': var_name,
                        'label': label,
                        'properties': props_str
                    })
        except Exception as e:
            self.logger.warning(WARNING_ERROR_VALIDATING_NEO4J_NODES.format(error=str(e)))
        return missing_nodes

    def _validate_neo4j_merge_nodes_in_tx(self, tx, sql_query: str) -> List[Dict[str, Any]]:
        """Validate that nodes specified in MERGE clauses exist."""
        missing_nodes = []
        try:
            merge_pattern = r'MERGE\s+\((\w+):(\w+)(?:\s*\{([^}]+)\})?\)'
            matches = re.finditer(merge_pattern, sql_query, re.IGNORECASE)

            for match in matches:
                var_name = match.group(1)
                label = match.group(2)
                props_str = match.group(3) if match.group(3) else None

                if props_str:
                    prop_pairs = re.findall(r'(\w+)\s*:\s*([^,}]+)', props_str)
                    where_conditions = []
                    for prop_name, prop_value in prop_pairs:
                        prop_value = prop_value.strip().strip("'\"")
                        prop_value = prop_value.replace("'", "\\'")
                        where_conditions.append(f"{var_name}.{prop_name} = '{prop_value}'")

                    where_clause = " AND ".join(where_conditions)
                    check_query = f"MATCH ({var_name}:{label}) WHERE {where_clause} RETURN {var_name} LIMIT 1"
                else:
                    check_query = f"MATCH ({var_name}:{label}) RETURN {var_name} LIMIT 1"

                result = tx.run(check_query)
                record = result.single()

                if not record:
                    missing_nodes.append({
                        'variable': var_name,
                        'label': label,
                        'properties': props_str
                    })
        except Exception as e:
            self.logger.warning(WARNING_ERROR_VALIDATING_NEO4J_MERGE_NODES.format(error=str(e)))
        return missing_nodes

    def _build_newly_created_nodes_warning(self, newly_created_nodes: List[Dict[str, Any]]) -> str:
        """Build a warning message for nodes that were newly created."""
        if not newly_created_nodes:
            return "Operation completed successfully."

        warnings = []
        for node in newly_created_nodes:
            label = node.get('label', 'Unknown')
            props = node.get('properties', '')

            if props and props != 'None':
                prop_pairs = re.findall(r'(\w+)\s*:\s*([^,}]+)', props)
                prop_display = []
                for prop_name, prop_value in prop_pairs:
                    prop_value = prop_value.strip().strip("'\"")
                    prop_display.append(f"{prop_name} = '{prop_value}'")

                props_str = ", ".join(prop_display)
                warnings.append(WARNING_NEO4J_NODE_CREATED_WITH_PROPS.format(label=label, props=props_str))
            else:
                warnings.append(WARNING_NEO4J_NODE_CREATED.format(label=label))

        message = WARNING_NEO4J_NODES_NEWLY_CREATED
        message += "\n".join(warnings)
        message += WARNING_NEO4J_NODES_NEWLY_CREATED_FOOTER
        return message

    def _serialize_neo4j_value(self, value):
        """Serialize Neo4j values to JSON-compatible format."""
        if value is None:
            return None
        if isinstance(value, Node):
            return self._serialize_neo4j_node(value)
        if isinstance(value, Relationship):
            return self._serialize_neo4j_relationship(value)
        if isinstance(value, Path):
            return {
                'nodes': [self._serialize_neo4j_value(node) for node in value.nodes],
                'relationships': [self._serialize_neo4j_value(rel) for rel in value.relationships]
            }
        if isinstance(value, (list, tuple)):
            return [self._serialize_neo4j_value(item) for item in value]
        if isinstance(value, dict):
            return {k: self._serialize_neo4j_value(v) for k, v in value.items()}

        # Check for Neo4j temporal types
        try:
            if isinstance(value, (DateTime, Date, Time, Duration)):
                return self._serialize_neo4j_temporal(value)
        except (AttributeError, TypeError):
            pass

        module_name = getattr(value.__class__, '__module__', '')
        if NEO4J_TIME_MODULE in module_name:
            return self._serialize_neo4j_temporal(value)

        # Handle other special types
        try:
            return self._serialize_special_type(value)
        except Exception as e:
            self.logger.warning(WARNING_FAILED_SERIALIZE_NEO4J_VALUE.format(value_type=type(value), error=e))
            return str(value)

    def _serialize_neo4j_node(self, node):
        """Serialize Neo4j Node to dictionary."""
        serialized_properties = {}
        for key, prop_value in node.items():
            serialized_properties[key] = self._serialize_neo4j_value(prop_value)

        return {
            **serialized_properties,
            '_id': node.id,
            '_labels': list(node.labels)
        }

    def _serialize_neo4j_relationship(self, relationship):
        """Serialize Neo4j Relationship to dictionary."""
        serialized_properties = {}
        for key, prop_value in relationship.items():
            serialized_properties[key] = self._serialize_neo4j_value(prop_value)

        return {
            **serialized_properties,
            '_id': relationship.id,
            '_type': relationship.type,
            '_start_node_id': relationship.start_node.id,
            '_end_node_id': relationship.end_node.id
        }

    def _serialize_neo4j_temporal(self, value):
        """Serialize Neo4j temporal types to ISO string."""
        if hasattr(value, 'to_native'):
            try:
                native_dt = value.to_native()
                if hasattr(native_dt, 'isoformat'):
                    return native_dt.isoformat()
                return str(native_dt)
            except Exception as e:
                self.logger.warning(WARNING_FAILED_CONVERT_NEO4J_TEMPORAL.format(error=e))

        if hasattr(value, 'to_iso_string'):
            try:
                return value.to_iso_string()
            except Exception:
                pass
        if hasattr(value, 'iso_format'):
            try:
                return value.iso_format()
            except Exception:
                pass
        if hasattr(value, 'iso_string'):
            try:
                return value.iso_string()
            except Exception:
                pass

        return str(value)

    def _try_json_serialize(self, value):
        """Try to serialize value to JSON, return string if fails."""
        if hasattr(value, 'isoformat'):
            try:
                return value.isoformat()
            except Exception:
                pass

        try:
            json.dumps(value)
            return value
        except (TypeError, ValueError):
            if 'DateTime' in str(type(value)) or 'datetime' in str(type(value)).lower():
                return str(value)
            return str(value)

    def _serialize_special_type(self, value):
        """Serialize Neo4j special types (temporal, spatial, etc.)."""
        if not hasattr(value, '__class__'):
            return value

        try:
            if isinstance(value, (DateTime, Date, Time, Duration)):
                return self._serialize_neo4j_temporal(value)
        except (AttributeError, TypeError):
            pass

        class_name = str(value.__class__)
        module_name = getattr(value.__class__, '__module__', '')

        if NEO4J_TIME_MODULE in module_name or NEO4J_TIME_MODULE in class_name:
            return self._serialize_neo4j_temporal(value)
        if 'DateTime' in class_name and ('neo4j' in module_name.lower() or 'neo4j' in class_name.lower()):
            return self._serialize_neo4j_temporal(value)
        if 'neo4j.spatial' in class_name or 'neo4j.spatial' in module_name:
            return str(value)

        return self._try_json_serialize(value)
