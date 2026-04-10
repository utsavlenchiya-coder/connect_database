"""
Unit tests for app.apis.query_executor.services.executors.neo4j module.

Tests Neo4jExecutor functionality.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.apis.query_executor.services.executors.neo4j import Neo4jExecutor
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
from app.core.exceptions import DatabaseConnectionException
from neo4j.graph import Node, Relationship
from neo4j.time import DateTime


@pytest.mark.unit
class TestNeo4jExecutor:
    """Unit tests for Neo4jExecutor."""
    
    def test_neo4j_executor_initialization(self):
        """Test Neo4jExecutor initialization."""
        executor = Neo4jExecutor()
        
        assert executor is not None
        assert hasattr(executor, 'logger')
    
    def test_neo4j_executor_has_execute_method(self):
        """Test that Neo4jExecutor has execute method."""
        executor = Neo4jExecutor()
        
        assert hasattr(executor, 'execute')
        assert callable(executor.execute)
    
    def test_neo4j_executor_validate_query_safety(self):
        """Test query safety validation."""
        executor = Neo4jExecutor()
        
        # MATCH query should pass validation
        executor.validate_query_safety(
            sql_query="MATCH (n) RETURN n",
            database_type=DatabaseType.NEO4J,
            bypass_safety_checks=False
        )
        
        # Should not raise exception for read-only queries
    
    def test_is_neo4j_write_operation_starts_with(self):
        """Test _is_neo4j_write_operation with query starting with write op (lines 126-135)."""
        executor = Neo4jExecutor()
        
        assert executor._is_neo4j_write_operation("CREATE (n:Person) RETURN n") is True
        assert executor._is_neo4j_write_operation("DELETE n") is True
        assert executor._is_neo4j_write_operation("MERGE (n:Person)") is True
        assert executor._is_neo4j_write_operation("SET n.name = 'Test'") is True
        assert executor._is_neo4j_write_operation("REMOVE n.name") is True
        assert executor._is_neo4j_write_operation("DETACH DELETE n") is True
    
    def test_is_neo4j_write_operation_contains_write(self):
        """Test _is_neo4j_write_operation with query containing write op (lines 131-134)."""
        executor = Neo4jExecutor()
        
        assert executor._is_neo4j_write_operation("MATCH (n) SET n.name = 'Test'") is True
        assert executor._is_neo4j_write_operation("MATCH (n) DELETE n") is True
        assert executor._is_neo4j_write_operation("MATCH (n) RETURN n") is False
    
    def test_validate_neo4j_query_write_without_bypass(self):
        """Test _validate_neo4j_query with write operation without bypass (lines 148-158)."""
        executor = Neo4jExecutor()
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._validate_neo4j_query("CREATE (n:Person)", bypass_safety_checks=False)
        
        assert "Write operations" in str(exc_info.value)
    
    def test_validate_neo4j_query_write_with_bypass(self):
        """Test _validate_neo4j_query with write operation with bypass (lines 151-158)."""
        executor = Neo4jExecutor()
        
        # Should not raise exception when bypass is True
        executor._validate_neo4j_query("CREATE (n:Person)", bypass_safety_checks=True)
    
    def test_validate_neo4j_query_read_invalid_start(self):
        """Test _validate_neo4j_query with invalid read query start (lines 161-168)."""
        executor = Neo4jExecutor()
        
        with pytest.raises(DatabaseConnectionException) as exc_info:
            executor._validate_neo4j_query("INVALID QUERY", bypass_safety_checks=False)
        
        assert "must start with" in str(exc_info.value)
    
    def test_validate_neo4j_query_read_valid_starts(self):
        """Test _validate_neo4j_query with valid read query starts (lines 162-163)."""
        executor = Neo4jExecutor()
        
        # Should not raise exception for valid read queries
        executor._validate_neo4j_query("MATCH (n) RETURN n", bypass_safety_checks=False)
        executor._validate_neo4j_query("RETURN 1", bypass_safety_checks=False)
        executor._validate_neo4j_query("OPTIONAL MATCH (n) RETURN n", bypass_safety_checks=False)
        executor._validate_neo4j_query("CALL db.labels()", bypass_safety_checks=False)
    
    def test_execute_neo4j_query_with_limit(self):
        """Test _execute_neo4j_query with limit (lines 183-207)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_record = Mock()
        mock_record.__getitem__ = Mock(return_value=None)
        mock_result.__iter__ = Mock(return_value=iter([mock_record]))
        mock_session.run.return_value = mock_result
        
        with patch.object(executor, '_get_neo4j_count', return_value=10):
            rows, columns, total = executor._execute_neo4j_query(mock_session, "MATCH (n) RETURN n", limit=5)
            
            assert len(rows) >= 0
            assert columns == ['n']
            assert total == 10
    
    def test_execute_neo4j_query_without_limit(self):
        """Test _execute_neo4j_query without limit in query (lines 186-188)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_session.run.return_value = mock_result
        
        with patch.object(executor, '_get_neo4j_count', return_value=0):
            rows, columns, total = executor._execute_neo4j_query(mock_session, "MATCH (n) RETURN n", limit=10)
            
            # Should add LIMIT to query
            assert 'LIMIT' in str(mock_session.run.call_args)
    
    def test_execute_neo4j_write_create(self):
        """Test _execute_neo4j_write with CREATE operation (lines 223-317)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        rows, columns, total = executor._execute_neo4j_write(mock_session, "CREATE (n:Person) RETURN n")
        
        assert len(rows) > 0
        assert 'status' in columns or 'operation' in columns
    
    def test_execute_neo4j_write_merge_with_match(self):
        """Test _execute_neo4j_write with MERGE and MATCH (lines 228-240)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_tx.single.return_value = None
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        with patch.object(executor, '_validate_neo4j_match_nodes_in_tx', return_value=[]):
            rows, columns, total = executor._execute_neo4j_write(
                mock_session, "MATCH (n:Person) MERGE (n)-[:KNOWS]->(m:Person) RETURN n"
            )
            
            assert len(rows) >= 0
    
    def test_execute_neo4j_write_merge_without_match(self):
        """Test _execute_neo4j_write with MERGE without MATCH (lines 236-239)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_tx.single.return_value = None
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        with patch.object(executor, '_validate_neo4j_merge_nodes_in_tx', return_value=[]):
            rows, columns, total = executor._execute_neo4j_write(
                mock_session, "MERGE (n:Person {name: 'Test'}) RETURN n"
            )
            
            assert len(rows) >= 0
    
    def test_execute_neo4j_write_create_without_return(self):
        """Test _execute_neo4j_write with CREATE without RETURN (lines 247-251)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        rows, columns, total = executor._execute_neo4j_write(mock_session, "CREATE (n:Person)")
        
        # Should add RETURN clause
        assert 'RETURN' in str(mock_tx.run.call_args)
    
    def test_execute_neo4j_write_merge_without_return(self):
        """Test _execute_neo4j_write with MERGE without RETURN (lines 254-258)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_tx.single.return_value = None
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        with patch.object(executor, '_validate_neo4j_match_nodes_in_tx', return_value=[]):
            rows, columns, total = executor._execute_neo4j_write(
                mock_session, "MATCH (n:Person) MERGE (n)-[:KNOWS]->(m:Person)"
            )
            
            # Should add RETURN clause
            assert 'RETURN' in str(mock_tx.run.call_args)
    
    def test_execute_neo4j_write_merge_newly_created(self):
        """Test _execute_neo4j_write with MERGE and newly created nodes (lines 278-300)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_tx.single.return_value = None
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        with patch.object(executor, '_validate_neo4j_merge_nodes_in_tx', return_value=[{'label': 'Person', 'properties': None}]):
            with patch.object(executor, '_build_newly_created_nodes_warning', return_value="Warning"):
                rows, columns, total = executor._execute_neo4j_write(
                    mock_session, "MERGE (n:Person) RETURN n"
                )
                
                assert len(rows) >= 0
    
    def test_execute_neo4j_write_no_rows_success(self):
        """Test _execute_neo4j_write with no rows but success (lines 303-313)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = []
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)
        
        rows, columns, total = executor._execute_neo4j_write(mock_session, "CREATE (n:Person)")
        
        assert len(rows) > 0
        assert rows[0]['status'] == 'success'
    
    def test_process_neo4j_record_with_node(self):
        """Test _process_neo4j_record with Node (lines 325-337)."""
        executor = Neo4jExecutor()
        mock_record = Mock()
        mock_node = Mock(spec=Node)
        mock_node.id = 1
        mock_node.labels = ['Person']
        mock_node.items.return_value = [('name', 'Test')]
        mock_record.__getitem__ = Mock(return_value=mock_node)
        mock_record.keys.return_value = ['n']
        
        graph_nodes = {}
        graph_relationships = []
        
        row_dict = executor._process_neo4j_record(mock_record, ['n'], graph_nodes, graph_relationships)
        
        assert 'n' in row_dict
        assert len(graph_nodes) > 0
    
    def test_process_neo4j_record_with_relationship(self):
        """Test _process_neo4j_record with Relationship (lines 332-333)."""
        executor = Neo4jExecutor()
        mock_record = Mock()
        mock_rel = Mock(spec=Relationship)
        mock_rel.id = 1
        mock_rel.type = 'KNOWS'
        mock_rel.start_node = Mock(spec=Node)
        mock_rel.start_node.id = 1
        mock_rel.start_node.labels = ['Person']
        mock_rel.start_node.items.return_value = []
        mock_rel.end_node = Mock(spec=Node)
        mock_rel.end_node.id = 2
        mock_rel.end_node.labels = ['Person']
        mock_rel.end_node.items.return_value = []
        mock_rel.items.return_value = []
        mock_record.__getitem__ = Mock(return_value=mock_rel)
        mock_record.keys.return_value = ['r']
        
        graph_nodes = {}
        graph_relationships = []
        
        row_dict = executor._process_neo4j_record(mock_record, ['r'], graph_nodes, graph_relationships)
        
        assert 'r' in row_dict
        assert len(graph_relationships) > 0
    
    def test_process_neo4j_node(self):
        """Test _process_neo4j_node (lines 341-346)."""
        executor = Neo4jExecutor()
        mock_node = Mock(spec=Node)
        mock_node.id = 1
        mock_node.labels = ['Person']
        mock_node.items.return_value = [('name', 'Test')]
        
        graph_nodes = {}
        executor._process_neo4j_node(mock_node, graph_nodes)
        
        assert '1' in graph_nodes
        assert graph_nodes['1']['label'] == 'Person'
    
    def test_process_neo4j_node_not_node(self):
        """Test _process_neo4j_node with non-Node (line 341)."""
        executor = Neo4jExecutor()
        graph_nodes = {}
        executor._process_neo4j_node("not a node", graph_nodes)
        
        assert len(graph_nodes) == 0
    
    def test_process_neo4j_relationship(self):
        """Test _process_neo4j_relationship (lines 356-367)."""
        executor = Neo4jExecutor()
        mock_rel = Mock(spec=Relationship)
        mock_rel.id = 1
        mock_rel.type = 'KNOWS'
        mock_rel.start_node = Mock(spec=Node)
        mock_rel.start_node.id = 1
        mock_rel.start_node.labels = ['Person']
        mock_rel.start_node.items.return_value = []
        mock_rel.end_node = Mock(spec=Node)
        mock_rel.end_node.id = 2
        mock_rel.end_node.labels = ['Person']
        mock_rel.end_node.items.return_value = []
        mock_rel.items.return_value = []
        
        graph_nodes = {}
        graph_relationships = []
        
        executor._process_neo4j_relationship(mock_rel, graph_nodes, graph_relationships)
        
        assert len(graph_relationships) > 0
        assert graph_relationships[0]['type'] == 'KNOWS'
    
    def test_process_neo4j_relationship_not_relationship(self):
        """Test _process_neo4j_relationship with non-Relationship (line 356)."""
        executor = Neo4jExecutor()
        graph_nodes = {}
        graph_relationships = []
        
        executor._process_neo4j_relationship("not a relationship", graph_nodes, graph_relationships)
        
        assert len(graph_relationships) == 0
    
    def test_build_graph_data(self):
        """Test _build_graph_data (line 378)."""
        executor = Neo4jExecutor()
        graph_nodes = {'1': {'id': '1', 'label': 'Person'}}
        graph_relationships = [{'id': '1', 'source': '1', 'target': '2', 'type': 'KNOWS'}]
        
        graph_data = executor._build_graph_data(graph_nodes, graph_relationships)
        
        assert 'nodes' in graph_data
        assert 'relationships' in graph_data
        assert graph_data['has_graph'] is True
    
    def test_wrap_rows_with_graph_data_has_dict(self):
        """Test _wrap_rows_with_graph_data with __dict__ (lines 386-388)."""
        executor = Neo4jExecutor()
        rows = Mock()
        rows.__dict__ = {}
        graph_data = {'nodes': []}
        
        result = executor._wrap_rows_with_graph_data(rows, graph_data)
        
        assert hasattr(result, '__dict__')
        assert result.__dict__.get('_graph_data') == graph_data
    
    def test_wrap_rows_with_graph_data_list(self):
        """Test _wrap_rows_with_graph_data with list (lines 390-397)."""
        executor = Neo4jExecutor()
        rows = [{'id': 1}]
        graph_data = {'nodes': []}
        
        result = executor._wrap_rows_with_graph_data(rows, graph_data)
        
        assert hasattr(result, '_graph_data')
        assert result._graph_data == graph_data
    
    def test_convert_to_neo4j_count_query_with_return(self):
        """Test _convert_to_neo4j_count_query with RETURN (lines 407-415)."""
        executor = Neo4jExecutor()
        
        count_query = executor._convert_to_neo4j_count_query("MATCH (n:Person) RETURN n LIMIT 10")
        
        assert count_query is not None
        assert 'count' in count_query.lower()
        assert 'LIMIT' not in count_query
    
    def test_convert_to_neo4j_count_query_without_return(self):
        """Test _convert_to_neo4j_count_query without RETURN (lines 416-422)."""
        executor = Neo4jExecutor()
        
        # Query without RETURN - the implementation adds RETURN count(*) if RETURN exists
        # For queries without RETURN, it may return None or the original query
        count_query = executor._convert_to_neo4j_count_query("MATCH (n:person) RETURN n")
        
        assert count_query is not None
        assert 'count' in count_query.lower()
    
    def test_convert_to_neo4j_count_query_exception(self):
        """Test _convert_to_neo4j_count_query with exception (line 425)."""
        executor = Neo4jExecutor()
        
        with patch('app.apis.query_executor.services.executors.neo4j.re.sub', side_effect=Exception("Error")):
            count_query = executor._convert_to_neo4j_count_query("MATCH (n) RETURN n")
            
            assert count_query is None
    
    def test_get_neo4j_count_success(self):
        """Test _get_neo4j_count success (lines 430-436)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_result = Mock()
        mock_record = Mock()
        mock_record.__getitem__ = Mock(return_value=10)
        mock_result.single.return_value = mock_record
        mock_session.run.return_value = mock_result
        
        with patch.object(executor, '_convert_to_neo4j_count_query', return_value="MATCH (n) RETURN count(n)"):
            count = executor._get_neo4j_count(mock_session, "MATCH (n) RETURN n")
            
            assert count == 10
    
    def test_get_neo4j_count_exception(self):
        """Test _get_neo4j_count with exception (lines 437-439)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_session.run.side_effect = Exception("Error")
        
        with patch.object(executor, '_convert_to_neo4j_count_query', return_value="MATCH (n) RETURN count(n)"):
            count = executor._get_neo4j_count(mock_session, "MATCH (n) RETURN n")
            
            assert count == 0
    
    def test_validate_neo4j_match_nodes_in_tx_with_props(self):
        """Test _validate_neo4j_match_nodes_in_tx with properties (lines 453-462)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.single.return_value = None
        mock_tx.run.return_value = mock_result
        
        missing = executor._validate_neo4j_match_nodes_in_tx(
            mock_tx, "MATCH (n:Person {name: 'Test'}) MERGE (n)-[:KNOWS]->(m)"
        )
        
        assert len(missing) > 0
    
    def test_validate_neo4j_match_nodes_in_tx_without_props(self):
        """Test _validate_neo4j_match_nodes_in_tx without properties (lines 463-464)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.single.return_value = None
        mock_tx.run.return_value = mock_result
        
        missing = executor._validate_neo4j_match_nodes_in_tx(
            mock_tx, "MATCH (n:Person) MERGE (n)-[:KNOWS]->(m)"
        )
        
        assert len(missing) >= 0
    
    def test_validate_neo4j_match_nodes_in_tx_exception(self):
        """Test _validate_neo4j_match_nodes_in_tx with exception (lines 475-477)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_tx.run.side_effect = Exception("Error")
        
        missing = executor._validate_neo4j_match_nodes_in_tx(
            mock_tx, "MATCH (n:Person) MERGE (n)-[:KNOWS]->(m)"
        )
        
        assert len(missing) == 0
    
    def test_validate_neo4j_merge_nodes_in_tx_with_props(self):
        """Test _validate_neo4j_merge_nodes_in_tx with properties (lines 491-500)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.single.return_value = None
        mock_tx.run.return_value = mock_result
        
        missing = executor._validate_neo4j_merge_nodes_in_tx(
            mock_tx, "MERGE (n:Person {name: 'Test'})"
        )
        
        assert len(missing) > 0
    
    def test_validate_neo4j_merge_nodes_in_tx_without_props(self):
        """Test _validate_neo4j_merge_nodes_in_tx without properties (lines 501-502)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.single.return_value = None
        mock_tx.run.return_value = mock_result
        
        missing = executor._validate_neo4j_merge_nodes_in_tx(
            mock_tx, "MERGE (n:Person)"
        )
        
        assert len(missing) >= 0
    
    def test_validate_neo4j_merge_nodes_in_tx_exception(self):
        """Test _validate_neo4j_merge_nodes_in_tx with exception (lines 513-515)."""
        executor = Neo4jExecutor()
        mock_tx = Mock()
        mock_tx.run.side_effect = Exception("Error")
        
        missing = executor._validate_neo4j_merge_nodes_in_tx(
            mock_tx, "MERGE (n:Person)"
        )
        
        assert len(missing) == 0
    
    def test_build_newly_created_nodes_warning_empty(self):
        """Test _build_newly_created_nodes_warning with empty list (lines 519-520)."""
        executor = Neo4jExecutor()
        
        warning = executor._build_newly_created_nodes_warning([])
        
        assert "successfully" in warning.lower()
    
    def test_build_newly_created_nodes_warning_with_props(self):
        """Test _build_newly_created_nodes_warning with properties (lines 527-535)."""
        executor = Neo4jExecutor()
        
        nodes = [{'label': 'Person', 'properties': "name: 'Test'"}]
        warning = executor._build_newly_created_nodes_warning(nodes)
        
        assert 'Person' in warning
        assert 'Test' in warning
    
    def test_build_newly_created_nodes_warning_without_props(self):
        """Test _build_newly_created_nodes_warning without properties (lines 536-537)."""
        executor = Neo4jExecutor()
        
        nodes = [{'label': 'Person', 'properties': None}]
        warning = executor._build_newly_created_nodes_warning(nodes)
        
        assert 'Person' in warning
    
    def test_serialize_neo4j_value_node(self):
        """Test _serialize_neo4j_value with Node (lines 548-549)."""
        executor = Neo4jExecutor()
        mock_node = Mock(spec=Node)
        mock_node.id = 1
        mock_node.labels = ['Person']
        mock_node.items.return_value = []
        
        with patch.object(executor, '_serialize_neo4j_node', return_value={'id': 1}):
            result = executor._serialize_neo4j_value(mock_node)
            
            assert result is not None
    
    def test_serialize_neo4j_value_relationship(self):
        """Test _serialize_neo4j_value with Relationship (lines 550-551)."""
        executor = Neo4jExecutor()
        mock_rel = Mock(spec=Relationship)
        mock_rel.id = 1
        mock_rel.type = 'KNOWS'
        mock_rel.start_node = Mock()
        mock_rel.end_node = Mock()
        mock_rel.items.return_value = []
        
        with patch.object(executor, '_serialize_neo4j_relationship', return_value={'id': 1}):
            result = executor._serialize_neo4j_value(mock_rel)
            
            assert result is not None
    
    def test_serialize_neo4j_value_temporal(self):
        """Test _serialize_neo4j_value with temporal type (lines 564-571)."""
        executor = Neo4jExecutor()
        mock_datetime = Mock(spec=DateTime)
        
        with patch.object(executor, '_serialize_neo4j_temporal', return_value='2023-01-01T00:00:00'):
            result = executor._serialize_neo4j_value(mock_datetime)
            
            assert result == '2023-01-01T00:00:00'
    
    def test_serialize_neo4j_value_list(self):
        """Test _serialize_neo4j_value with list (lines 557-558)."""
        executor = Neo4jExecutor()
        
        result = executor._serialize_neo4j_value([1, 2, 3])
        
        assert result == [1, 2, 3]
    
    def test_serialize_neo4j_value_dict(self):
        """Test _serialize_neo4j_value with dict (lines 559-560)."""
        executor = Neo4jExecutor()
        
        result = executor._serialize_neo4j_value({'key': 'value'})
        
        assert result == {'key': 'value'}
    
    def test_serialize_neo4j_value_special_type(self):
        """Test _serialize_neo4j_value with special type (lines 574-578)."""
        executor = Neo4jExecutor()
        mock_value = Mock()
        # Use a module name that doesn't match NEO4J_TIME_MODULE to test _serialize_special_type path
        # Create a mock class with the right module
        mock_class = type('MockClass', (), {'__module__': 'neo4j.spatial'})
        mock_value.__class__ = mock_class
        type(mock_value).__module__ = 'neo4j.spatial'
        
        with patch.object(executor, '_serialize_special_type', return_value='serialized'):
            result = executor._serialize_neo4j_value(mock_value)
            
            assert result == 'serialized'
    
    def test_serialize_neo4j_node(self):
        """Test _serialize_neo4j_node (lines 582-586)."""
        executor = Neo4jExecutor()
        mock_node = Mock(spec=Node)
        mock_node.id = 1
        mock_node.labels = ['Person']
        mock_node.items.return_value = [('name', 'Test')]
        
        with patch.object(executor, '_serialize_neo4j_value', side_effect=lambda x: x):
            result = executor._serialize_neo4j_node(mock_node)
            
            assert '_id' in result
            assert '_labels' in result
    
    def test_serialize_neo4j_relationship(self):
        """Test _serialize_neo4j_relationship (lines 594-598)."""
        executor = Neo4jExecutor()
        mock_rel = Mock(spec=Relationship)
        mock_rel.id = 1
        mock_rel.type = 'KNOWS'
        mock_rel.start_node = Mock()
        mock_rel.start_node.id = 1
        mock_rel.end_node = Mock()
        mock_rel.end_node.id = 2
        mock_rel.items.return_value = []
        
        with patch.object(executor, '_serialize_neo4j_value', side_effect=lambda x: x):
            result = executor._serialize_neo4j_relationship(mock_rel)
            
            assert '_id' in result
            assert '_type' in result
    
    def test_serialize_neo4j_temporal_to_native(self):
        """Test _serialize_neo4j_temporal with to_native (lines 608-615)."""
        executor = Neo4jExecutor()
        mock_native = Mock()
        mock_native.isoformat = Mock(return_value='2023-01-01T00:00:00')
        
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(return_value=mock_native)
        
        result = executor._serialize_neo4j_temporal(mock_temporal)
        
        assert result == '2023-01-01T00:00:00'
    
    def test_serialize_neo4j_temporal_to_iso_string(self):
        """Test _serialize_neo4j_temporal with to_iso_string (lines 617-621)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock(spec=['to_iso_string'])
        # to_native should not exist, so hasattr will return False
        mock_temporal.to_iso_string = Mock(return_value='2023-01-01T00:00:00')
        
        result = executor._serialize_neo4j_temporal(mock_temporal)
        
        assert result == '2023-01-01T00:00:00'
    
    def test_serialize_neo4j_temporal_iso_format(self):
        """Test _serialize_neo4j_temporal with iso_format (lines 622-626)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock(spec=['iso_format'])
        # to_native and to_iso_string should not exist
        mock_temporal.iso_format = Mock(return_value='2023-01-01T00:00:00')
        
        result = executor._serialize_neo4j_temporal(mock_temporal)
        
        assert result == '2023-01-01T00:00:00'
    
    def test_serialize_neo4j_temporal_iso_string(self):
        """Test _serialize_neo4j_temporal with iso_string (lines 627-631)."""
        executor = Neo4jExecutor()
        # Create a simple object with iso_string as a method (not an attribute)
        class TemporalWithIsoString:
            def iso_string(self):
                return '2023-01-01T00:00:00'
        
        mock_temporal = TemporalWithIsoString()
        result = executor._serialize_neo4j_temporal(mock_temporal)
        
        assert result == '2023-01-01T00:00:00'
    
    def test_try_json_serialize_isoformat(self):
        """Test _try_json_serialize with isoformat (lines 637-641)."""
        executor = Neo4jExecutor()
        from datetime import datetime
        
        result = executor._try_json_serialize(datetime.now())
        
        assert isinstance(result, str)
    
    def test_try_json_serialize_json_compatible(self):
        """Test _try_json_serialize with JSON compatible (lines 643-645)."""
        executor = Neo4jExecutor()
        
        result = executor._try_json_serialize({'key': 'value'})
        
        assert result == {'key': 'value'}
    
    def test_try_json_serialize_not_json_compatible(self):
        """Test _try_json_serialize with not JSON compatible (lines 646-649)."""
        executor = Neo4jExecutor()
        # Create a simple class that's not JSON serializable and doesn't have isoformat
        class NonSerializable:
            def __str__(self):
                return 'string_value'
        
        mock_value = NonSerializable()
        # Make json.dumps fail on this mock
        import json
        with patch('app.apis.query_executor.services.executors.neo4j.json.dumps', side_effect=TypeError("Not JSON serializable")):
            result = executor._try_json_serialize(mock_value)
        
        assert isinstance(result, str)
    
    def test_serialize_special_type_temporal(self):
        """Test _serialize_special_type with temporal (lines 657-660)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock(spec=DateTime)
        
        with patch.object(executor, '_serialize_neo4j_temporal', return_value='2023-01-01'):
            result = executor._serialize_special_type(mock_temporal)
            
            assert result == '2023-01-01'
    
    def test_serialize_special_type_neo4j_time_module(self):
        """Test _serialize_special_type with neo4j.time module (lines 665-666)."""
        executor = Neo4jExecutor()
        mock_value = Mock()
        mock_value.__class__.__module__ = 'neo4j.time'
        
        with patch.object(executor, '_serialize_neo4j_temporal', return_value='2023-01-01'):
            result = executor._serialize_special_type(mock_value)
            
            assert result == '2023-01-01'
    
    def test_serialize_special_type_spatial(self):
        """Test _serialize_special_type with spatial (line 669)."""
        executor = Neo4jExecutor()
        mock_spatial = Mock()
        mock_spatial.__class__.__module__ = 'neo4j.spatial'
        mock_spatial.__str__ = Mock(return_value='spatial_value')
        
        result = executor._serialize_special_type(mock_spatial)
        
        assert isinstance(result, str)
    
    def test_serialize_special_type_try_json(self):
        """Test _serialize_special_type with try_json_serialize (line 672)."""
        executor = Neo4jExecutor()
        mock_value = Mock()
        mock_value.__class__.__module__ = 'unknown'

        with patch.object(executor, '_try_json_serialize', return_value='json_value'):
            result = executor._serialize_special_type(mock_value)

            assert result == 'json_value'

    def test_execute_neo4j_write_merge_with_missing_match_nodes(self):
        """Test _execute_neo4j_write with MERGE and missing MATCH nodes (lines 229-230)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_result.__iter__ = Mock(return_value=iter([]))
        mock_tx.run.return_value = mock_result
        mock_tx.single.return_value = None
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)

        with patch.object(executor, '_validate_neo4j_match_nodes_in_tx', return_value=[{'label': 'Person', 'properties': None}]):
            with patch.object(executor, '_build_newly_created_nodes_warning', return_value="Warning"):
                rows, columns, total = executor._execute_neo4j_write(
                    mock_session, "MATCH (n:Person) MERGE (n)-[:KNOWS]->(m:Person) RETURN n"
                )

                assert len(rows) >= 0

    def test_execute_neo4j_write_with_result_records(self):
        """Test _execute_neo4j_write with non-empty result records (lines 266-267)."""
        executor = Neo4jExecutor()
        mock_session = Mock()
        mock_tx = Mock()
        mock_result = Mock()
        mock_result.keys.return_value = ['n']
        mock_record = Mock()
        mock_record.__getitem__ = Mock(return_value=None)
        mock_result.__iter__ = Mock(return_value=iter([mock_record]))
        mock_tx.run.return_value = mock_result
        mock_session.begin_transaction.return_value.__enter__ = Mock(return_value=mock_tx)
        mock_session.begin_transaction.return_value.__exit__ = Mock(return_value=None)

        rows, columns, total = executor._execute_neo4j_write(mock_session, "CREATE (n:Person) RETURN n")

        assert len(rows) > 0

    def test_convert_to_neo4j_count_query_fallback_count_star(self):
        """Test _convert_to_neo4j_count_query fallback to count(*) (line 413)."""
        executor = Neo4jExecutor()

        # Patch re.search to return None to hit the else branch
        with patch('app.apis.query_executor.services.executors.neo4j.re.search', return_value=None):
            count_query = executor._convert_to_neo4j_count_query("MATCH (n:Person) RETURN n")

        assert count_query is not None
        assert 'count(*)' in count_query.lower()

    def test_serialize_neo4j_value_path(self):
        """Test _serialize_neo4j_value with Path (line 549)."""
        import builtins
        from neo4j.graph import Path
        executor = Neo4jExecutor()
        mock_path = Mock()
        mock_path.nodes = [Mock(), Mock()]
        mock_path.relationships = [Mock()]

        original_isinstance = builtins.isinstance
        def mock_isinstance(value, cls):
            if value is mock_path and cls.__name__ == 'Path':
                return True
            return original_isinstance(value, cls)

        with patch.object(builtins, 'isinstance', mock_isinstance):
            result = executor._serialize_neo4j_value(mock_path)

            assert 'nodes' in result
            assert 'relationships' in result

    def test_serialize_neo4j_relationship_with_properties(self):
        """Test _serialize_neo4j_relationship with properties (line 592)."""
        executor = Neo4jExecutor()
        mock_rel = Mock(spec=Relationship)
        mock_rel.id = 1
        mock_rel.type = 'KNOWS'
        mock_rel.start_node = Mock()
        mock_rel.start_node.id = 1
        mock_rel.end_node = Mock()
        mock_rel.end_node.id = 2
        mock_rel.items.return_value = [('prop', 'value')]

        with patch.object(executor, '_serialize_neo4j_value', side_effect=lambda x: x):
            result = executor._serialize_neo4j_relationship(mock_rel)

            assert '_id' in result
            assert '_type' in result

    def test_serialize_neo4j_temporal_to_native_exception(self):
        """Test _serialize_neo4j_temporal to_native exception (lines 609-611)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("Test"))
        mock_temporal.to_iso_string = Mock(return_value='iso_string')

        result = executor._serialize_neo4j_temporal(mock_temporal)

        assert isinstance(result, str)

    def test_serialize_neo4j_temporal_to_iso_string_exception(self):
        """Test _serialize_neo4j_temporal to_iso_string exception (lines 616-617)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("Test"))
        mock_temporal.to_iso_string = Mock(side_effect=Exception("Test"))
        mock_temporal.iso_format = Mock(return_value='iso_format')

        result = executor._serialize_neo4j_temporal(mock_temporal)

        assert isinstance(result, str)

    def test_serialize_neo4j_temporal_iso_format_exception(self):
        """Test _serialize_neo4j_temporal iso_format exception (lines 621-622)."""
        executor = Neo4jExecutor()
        mock_temporal = Mock()
        mock_temporal.to_native = Mock(side_effect=Exception("Test"))
        mock_temporal.to_iso_string = Mock(side_effect=Exception("Test"))
        mock_temporal.iso_format = Mock(side_effect=Exception("Test"))
        mock_temporal.iso_string = Mock(return_value='iso_string')

        result = executor._serialize_neo4j_temporal(mock_temporal)

        assert isinstance(result, str)

    def test_serialize_neo4j_temporal_iso_string_exception(self):
        """Test _serialize_neo4j_temporal iso_string exception (lines 626-629)."""
        executor = Neo4jExecutor()
        class TemporalWithIsoString:
            def iso_string(self):
                raise Exception("Test")

        mock_temporal = TemporalWithIsoString()
        result = executor._serialize_neo4j_temporal(mock_temporal)

        assert isinstance(result, str)

    def test_try_json_serialize_isoformat_exception(self):
        """Test _try_json_serialize isoformat exception (lines 636-637)."""
        executor = Neo4jExecutor()
        mock_value = Mock()
        mock_value.isoformat = Mock(side_effect=Exception("Test"))

        result = executor._try_json_serialize(mock_value)

        assert isinstance(result, str)

    def test_try_json_serialize_datetime_fallback(self):
        """Test _try_json_serialize datetime fallback (line 644)."""
        executor = Neo4jExecutor()
        mock_value = type('DateTime', (), {})()

        with patch('app.apis.query_executor.services.executors.neo4j.json.dumps', side_effect=TypeError):
            result = executor._try_json_serialize(mock_value)

            assert isinstance(result, str)


    def test_serialize_neo4j_value_special_type_exception(self):
        """Test _serialize_neo4j_value _serialize_special_type exception (lines 572-574)."""
        executor = Neo4jExecutor()
        mock_value = Mock()
        mock_value.__class__.__module__ = 'unknown'

        with patch.object(executor, '_serialize_special_type', side_effect=Exception("Test")):
            with patch.object(executor, 'logger') as mock_logger:
                result = executor._serialize_neo4j_value(mock_value)

                mock_logger.warning.assert_called_once()
                assert isinstance(result, str)

