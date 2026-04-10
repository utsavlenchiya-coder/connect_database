"""
Schema Analyzer

This module provides database schema analysis functionality,
including schema extraction, relationship mapping, and metadata analysis.
"""

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.schemas import DatabaseConnectionRequest
from app.core.constants import (
    ERROR_SCHEMA_ANALYSIS_FAILED,
    ERROR_FAILED_TO_ANALYZE_TABLE,
    WARNING_FAILED_GET_STATISTICS_TABLE
)
from app.core.exceptions import DatabaseConnectionException


class SchemaAnalyzer:
    """
    Database schema analyzer.
    
    Provides comprehensive schema analysis functionality including
    table extraction, relationship mapping, and metadata analysis.
    """

    def __init__(self):
        """
        Initialize schema analyzer.
        """
        self.logger = logging.getLogger(self.__class__.__name__)

    async def analyze_schema(
            self,
            database_service: BaseDatabaseService,
            connection_request: DatabaseConnectionRequest
    ) -> Dict[str, Any]:
        """
        Analyze database schema comprehensively.
        
        Args:
            database_service (BaseDatabaseService): Database service instance
            connection_request (DatabaseConnectionRequest): Database connection request
            
        Returns:
            Dict[str, Any]: Comprehensive schema analysis
            
        Raises:
            Exception: If schema analysis fails
        """
        self.logger.info(f"Analyzing schema for {connection_request.database_type} database")

        try:
            # Get basic schema information
            tables = database_service.get_tables(connection_request)

            # Analyze each table
            table_analyses = {}
            for table in tables:
                table_name = table['name']
                table_analysis = await self._analyze_table(
                    database_service, connection_request, table_name
                )
                table_analyses[table_name] = table_analysis

            # Analyze relationships
            relationships = self._analyze_relationships(table_analyses)

            # Generate schema summary
            summary = self._generate_schema_summary(table_analyses, relationships)

            # Create comprehensive analysis result
            analysis_result = {
                'database_type': connection_request.database_type,
                'database_name': connection_request.database,
                'host': connection_request.host,
                'port': connection_request.port,
                'tables': table_analyses,
                'relationships': relationships,
                'summary': summary,
                'analysis_metadata': {
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'total_tables': len(tables),
                    'total_columns': sum(len(table.get('columns', {})) for table in table_analyses.values()),
                    'total_relationships': len(relationships)
                }
            }

            self.logger.info(f"Successfully analyzed schema with {len(tables)} tables")
            return analysis_result

        except Exception as e:
            self.logger.error(ERROR_SCHEMA_ANALYSIS_FAILED.format(error=e))
            raise DatabaseConnectionException(
                message=ERROR_SCHEMA_ANALYSIS_FAILED.format(error=str(e)),
                error_code="SCHEMA_ANALYSIS_ERROR"
            )

    async def _analyze_table(
            self,
            database_service: BaseDatabaseService,
            connection_request: DatabaseConnectionRequest,
            table_name: str
    ) -> Dict[str, Any]:
        """
        Analyze a single table.
        
        Args:
            database_service (BaseDatabaseService): Database service instance
            connection_request (DatabaseConnectionRequest): Database connection request
            table_name (str): Name of the table to analyze
            
        Returns:
            Dict[str, Any]: Table analysis result
        """
        try:
            # Get table schema
            if asyncio.iscoroutinefunction(database_service.get_table_schema):
                schema_data = await database_service.get_table_schema(connection_request, table_name)
            else:
                schema_data = await asyncio.to_thread(
                    database_service.get_table_schema, connection_request, table_name
                )

            # Analyze columns
            column_analysis = self._analyze_columns(schema_data)

            # Analyze constraints
            constraint_analysis = self._analyze_constraints(schema_data)

            # Analyze indexes (if available)
            index_analysis = self._analyze_indexes(schema_data)

            # Get table statistics
            table_stats = await self._get_table_statistics(
                database_service, connection_request, table_name
            )

            return {
                'name': table_name,
                'columns': column_analysis,
                'constraints': constraint_analysis,
                'indexes': index_analysis,
                'statistics': table_stats,
                'analysis_metadata': {
                    'column_count': len(column_analysis),
                    'constraint_count': len(constraint_analysis),
                    'index_count': len(index_analysis)
                }
            }

        except Exception as e:
            self.logger.error(ERROR_FAILED_TO_ANALYZE_TABLE.format(table_name=table_name, error=e))
            return {
                'name': table_name,
                'error': str(e),
                'columns': {},
                'constraints': {},
                'indexes': {},
                'statistics': {}
            }

    def _analyze_columns(self, schema_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze table columns.
        
        Args:
            schema_data (List[Dict[str, Any]]): Table schema data
            
        Returns:
            Dict[str, Any]: Column analysis result
        """
        column_analysis = {}

        for column_info in schema_data:
            column_name = column_info.get('column_name', 'unknown')

            # Analyze data type
            data_type = column_info.get('data_type', 'unknown')
            type_analysis = self._analyze_data_type(data_type)

            # Analyze constraints
            is_nullable = column_info.get('is_nullable', True)
            is_primary_key = column_info.get('column_key') == 'PK'
            is_foreign_key = column_info.get('column_key') == 'FK'

            # Analyze default value
            default_value = column_info.get('column_default')
            default_analysis = self._analyze_default_value(default_value)

            column_analysis[column_name] = {
                'data_type': data_type,
                'type_analysis': type_analysis,
                'is_nullable': is_nullable,
                'is_primary_key': is_primary_key,
                'is_foreign_key': is_foreign_key,
                'default_value': default_value,
                'default_analysis': default_analysis,
                'column_key': column_info.get('column_key'),
                'extra': column_info.get('extra', '')
            }

        return column_analysis

    def _analyze_data_type(self, data_type: str) -> Dict[str, Any]:
        """
        Analyze data type characteristics.
        
        Args:
            data_type (str): Data type string
            
        Returns:
            Dict[str, Any]: Data type analysis
        """
        data_type_lower = data_type.lower()

        analysis = {
            'category': 'unknown',
            'is_numeric': False,
            'is_text': False,
            'is_date': False,
            'is_boolean': False,
            'is_binary': False,
            'max_length': None,
            'precision': None,
            'scale': None
        }

        # Categorize data type
        if any(t in data_type_lower for t in ['int', 'bigint', 'smallint', 'tinyint', 'serial']):
            analysis['category'] = 'integer'
            analysis['is_numeric'] = True
        elif any(t in data_type_lower for t in ['decimal', 'numeric', 'float', 'double', 'real']):
            analysis['category'] = 'decimal'
            analysis['is_numeric'] = True
        elif any(t in data_type_lower for t in ['varchar', 'char', 'text', 'string']):
            analysis['category'] = 'text'
            analysis['is_text'] = True
        elif any(t in data_type_lower for t in ['date', 'time', 'timestamp', 'datetime']):
            analysis['category'] = 'datetime'
            analysis['is_date'] = True
        elif any(t in data_type_lower for t in ['bool', 'boolean']):
            analysis['category'] = 'boolean'
            analysis['is_boolean'] = True
        elif any(t in data_type_lower for t in ['blob', 'binary', 'bytea']):
            analysis['category'] = 'binary'
            analysis['is_binary'] = True

        # Extract length/precision information
        length_match = re.search(r'\((\d+)\)', data_type)
        if length_match:
            analysis['max_length'] = int(length_match.group(1))

        # Extract precision and scale for decimal types
        precision_match = re.search(r'\((\d+),(\d+)\)', data_type)
        if precision_match:
            analysis['precision'] = int(precision_match.group(1))
            analysis['scale'] = int(precision_match.group(2))

        return analysis

    def _analyze_default_value(self, default_value: Any) -> Dict[str, Any]:
        """
        Analyze default value characteristics.
        
        Args:
            default_value (Any): Default value
            
        Returns:
            Dict[str, Any]: Default value analysis
        """
        if default_value is None:
            return {
                'type': 'none',
                'value': None,
                'is_function': False,
                'is_constant': False
            }

        default_str = str(default_value).lower()

        # Check if it's a function call
        is_function = any(func in default_str for func in [
            'now()', 'current_timestamp', 'current_date', 'current_time',
            'uuid_generate', 'random()', 'nextval'
        ])

        # Check if it's a constant
        is_constant = not is_function and not default_str.startswith('(')

        # Determine default type
        if is_function:
            default_type = 'function'
        elif is_constant:
            default_type = 'constant'
        else:
            default_type = 'expression'

        return {
            'type': default_type,
            'value': default_value,
            'is_function': is_function,
            'is_constant': is_constant
        }

    def _analyze_constraints(self, schema_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze table constraints.
        
        Args:
            schema_data (List[Dict[str, Any]]): Table schema data
            
        Returns:
            Dict[str, Any]: Constraint analysis result
        """
        constraints = {
            'primary_keys': [],
            'foreign_keys': [],
            'unique_constraints': [],
            'check_constraints': [],
            'not_null_constraints': []
        }

        for column_info in schema_data:
            column_name = column_info.get('column_name', 'unknown')
            column_key = column_info.get('column_key', '')
            is_nullable = column_info.get('is_nullable', True)

            # Primary key
            if column_key == 'PK':
                constraints['primary_keys'].append({
                    'column': column_name,
                    'type': 'primary_key'
                })

            # Foreign key
            elif column_key == 'FK':
                constraints['foreign_keys'].append({
                    'column': column_name,
                    'type': 'foreign_key'
                })

            # Unique constraint
            elif column_key == 'UNI':
                constraints['unique_constraints'].append({
                    'column': column_name,
                    'type': 'unique'
                })

            # Not null constraint
            if not is_nullable:
                constraints['not_null_constraints'].append({
                    'column': column_name,
                    'type': 'not_null'
                })

        return constraints

    def _analyze_indexes(self, schema_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze table indexes.
        
        Args:
            schema_data (List[Dict[str, Any]]): Table schema data
            
        Returns:
            Dict[str, Any]: Index analysis result
        """
        # This is a simplified analysis - in a real implementation,
        # you would query the database for actual index information
        indexes = {
            'primary_indexes': [],
            'unique_indexes': [],
            'regular_indexes': []
        }

        for column_info in schema_data:
            column_name = column_info.get('column_name', 'unknown')
            column_key = column_info.get('column_key', '')

            if column_key == 'PK':
                indexes['primary_indexes'].append({
                    'column': column_name,
                    'type': 'primary'
                })
            elif column_key == 'UNI':
                indexes['unique_indexes'].append({
                    'column': column_name,
                    'type': 'unique'
                })

        return indexes

    async def _get_table_statistics(
            self,
            database_service: BaseDatabaseService,
            connection_request: DatabaseConnectionRequest,
            table_name: str
    ) -> Dict[str, Any]:
        """
        Get table statistics.
        
        Args:
            database_service (BaseDatabaseService): Database service instance
            connection_request (DatabaseConnectionRequest): Database connection request
            table_name (str): Name of the table
            
        Returns:
            Dict[str, Any]: Table statistics
        """
        try:
            # Get table data with limit to estimate row count
            # Check if the driver's get_table_data method is async or sync
            import inspect
            if inspect.iscoroutinefunction(database_service.get_table_data):
                # Async method (MySQL, PostgreSQL, Elasticsearch) - await directly
                table_data, total_count = await database_service.get_table_data(
                    connection_request, table_name, limit=1, offset=0
                )
            else:
                # Sync method (SQLite, Neo4j) - run in thread pool
                table_data, total_count = await asyncio.to_thread(
                    database_service.get_table_data,
                    connection_request, table_name, limit=1, offset=0
                )

            return {
                'estimated_row_count': total_count,
                'has_data': total_count > 0,
                'sample_size': len(table_data)
            }

        except Exception as e:
            self.logger.warning(WARNING_FAILED_GET_STATISTICS_TABLE.format(table_name=table_name, error=e))
            return {
                'estimated_row_count': 0,
                'has_data': False,
                'sample_size': 0,
                'error': str(e)
            }

    def _analyze_relationships(self, table_analyses: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Analyze relationships between tables.
        
        Args:
            table_analyses (Dict[str, Any]): Table analysis results dictionary
            
        Returns:
            List[Dict[str, Any]]: Relationship analysis
        """
        relationships = []

        for table_name, table_analysis in table_analyses.items():
            constraints = table_analysis.get('constraints', {})
            foreign_keys = constraints.get('foreign_keys', [])

            for fk in foreign_keys:
                # Try to infer the referenced table from column name
                column_name = fk['column']
                referenced_table = self._infer_referenced_table(column_name, table_analyses)

                if referenced_table:
                    relationships.append({
                        'from_table': table_name,
                        'from_column': column_name,
                        'to_table': referenced_table,
                        'to_column': self._infer_referenced_column(column_name),
                        'relationship_type': 'foreign_key',
                        'cardinality': 'many_to_one'
                    })

        return relationships

    def _infer_referenced_table(self, column_name: str, table_analyses: Dict[str, Any]) -> Optional[str]:
        """
        Infer the referenced table from a foreign key column name.
        
        Args:
            column_name (str): Foreign key column name
            table_analyses (Dict[str, Any]): Table analysis results
            
        Returns:
            Optional[str]: Inferred referenced table name
        """
        # Get available table names (case-insensitive)
        available_tables = {table.lower(): table for table in table_analyses.keys()}

        # Common patterns for foreign key column names
        patterns = [
            r'(\w+)_id$',  # table_id
            r'(\w+)_fk$',  # table_fk
            r'(\w+)id$',  # tableid
        ]

        for pattern in patterns:
            match = re.search(pattern, column_name.lower())
            if match:
                potential_table = match.group(1)
                # Try exact match first
                if potential_table in available_tables:
                    return available_tables[potential_table]
                # Try pluralized version
                plural_table = potential_table + 's'
                if plural_table in available_tables:
                    return available_tables[plural_table]
                # Try singular if potential_table ends with 's'
                if potential_table.endswith('s'):
                    singular_table = potential_table[:-1]
                    if singular_table in available_tables:
                        return available_tables[singular_table]

        return None

    def _infer_referenced_column(self, column_name: str) -> str:
        """
        Infer the referenced column name from a foreign key column name.
        
        Args:
            column_name (str): Foreign key column name
            
        Returns:
            str: Inferred referenced column name
        """
        # Usually foreign keys reference the primary key, which is often 'id'
        if column_name.endswith('_id') or column_name.endswith('_fk'):
            return 'id'
        elif column_name.endswith('id'):
            return 'id'
        else:
            # For other patterns, try to infer based on column name
            if 'user' in column_name.lower():
                return 'user_id'
            elif 'order' in column_name.lower():
                return 'order_id'
            else:
                return 'id'  # Default assumption

    def _generate_schema_summary(
            self,
            table_analyses: Dict[str, Any],
            relationships: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate schema summary.
        
        Args:
            table_analyses (Dict[str, Any]): Table analysis results dictionary
            relationships (List[Dict[str, Any]]): Relationship analysis results list
            
        Returns:
            Dict[str, Any]: Schema summary
        """
        total_tables = len(table_analyses)
        total_columns = sum(
            len(table.get('columns', {})) for table in table_analyses.values()
        )
        total_relationships = len(relationships)

        # Analyze data types
        data_type_counts = {}
        for table_analysis in table_analyses.values():
            columns = table_analysis.get('columns', {})
            for column_info in columns.values():
                data_type = column_info.get('data_type', 'unknown')
                data_type_counts[data_type] = data_type_counts.get(data_type, 0) + 1

        # Analyze constraints
        constraint_counts = {
            'primary_keys': 0,
            'foreign_keys': 0,
            'unique_constraints': 0,
            'not_null_constraints': 0
        }

        for table_analysis in table_analyses.values():
            constraints = table_analysis.get('constraints', {})
            for constraint_type, constraint_list in constraints.items():
                if constraint_type in constraint_counts:
                    constraint_counts[constraint_type] += len(constraint_list)

        return {
            'total_tables': total_tables,
            'total_columns': total_columns,
            'total_relationships': total_relationships,
            'data_type_distribution': data_type_counts,
            'constraint_distribution': constraint_counts,
            'average_columns_per_table': total_columns / total_tables if total_tables > 0 else 0,
            'tables_with_relationships': len(
                {rel['from_table'] for rel in relationships} |
                {rel['to_table'] for rel in relationships}
            )
        }
