"""
Functional tests for database models workflow.

Tests the complete workflow of saving connections, logging history,
and tracking queries using the models as users would interact with them.
"""

import pytest
from app.apis.connection.models import SavedConnection, ConnectionHistory, QueryHistory
from app.apis.connection.schemas import DatabaseType, ConnectionStatus
from app.apis.query_executor.models import ExecutorQueryHistory
from sqlalchemy.orm import Session


@pytest.mark.functional
@pytest.mark.database
class TestModelsWorkflow:
    """Functional tests for models workflow."""
    
    def test_user_can_save_and_retrieve_connection(self, db_session: Session):
        """
        Test workflow: User saves a connection and retrieves it.
        
        This functional test defines the user workflow:
        1. User provides connection details
        2. System encrypts and saves connection
        3. User can retrieve connection with decrypted credentials
        """
        # Arrange: User connection details
        connection = SavedConnection(
            name="Test Database",
            description="Test connection",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            username="testuser",
            password="testpass",
            database="testdb",
            ssl=False,
            timeout=5
        )
        
        # Act: Save connection
        db_session.add(connection)
        db_session.commit()
        db_session.refresh(connection)
        
        # Assert: User can retrieve connection
        retrieved = db_session.query(SavedConnection).filter_by(id=connection.id).first()
        
        assert retrieved is not None
        assert retrieved.name == "Test Database"
        assert retrieved.database_type == DatabaseType.SQLITE
        assert retrieved.host == "localhost"
        assert retrieved.username == "testuser"
        assert retrieved.password == "testpass"
        assert retrieved.database == "testdb"
    
    def test_user_can_log_connection_attempt(self, db_session: Session):
        """
        Test workflow: System logs connection attempts.
        
        This functional test defines the logging workflow:
        1. User attempts connection
        2. System logs attempt with status
        3. User can view connection history
        """
        # Arrange: Saved connection
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        # Act: Log connection attempt
        history = ConnectionHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS,
            response_time_ms=150
        )
        db_session.add(history)
        db_session.commit()
        
        # Assert: History is logged
        retrieved = db_session.query(ConnectionHistory).filter_by(id=history.id).first()
        
        assert retrieved is not None
        assert retrieved.status == ConnectionStatus.SUCCESS
        assert retrieved.response_time_ms == 150
        assert retrieved.connection_id == connection.id
    
    def test_user_can_log_query_execution(self, db_session: Session):
        """
        Test workflow: System logs query executions.
        
        This functional test defines the query logging workflow:
        1. User executes query
        2. System logs query with results
        3. User can view query history
        """
        # Arrange: Saved connection
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        # Act: Log query execution
        query_history = QueryHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=45,
            success=True
        )
        db_session.add(query_history)
        db_session.commit()
        
        # Assert: Query is logged
        retrieved = db_session.query(QueryHistory).filter_by(id=query_history.id).first()
        
        assert retrieved is not None
        assert retrieved.query_text == "SELECT * FROM users"
        assert retrieved.query_type == "SELECT"
        assert retrieved.row_count == 10
        assert retrieved.success is True
    
    def test_user_can_log_executor_query_history(self, db_session: Session):
        """
        Test workflow: System logs executor query history.
        
        This functional test defines the executor logging workflow:
        1. Executor executes query
        2. System logs execution with status
        3. User can view executor history
        """
        # Act: Log executor query
        executor_history = ExecutorQueryHistory(
            database_type="sqlite",
            query_text="SELECT * FROM users LIMIT 10",
            query_type="SELECT",
            row_count=10,
            execution_time_ms=25,
            success=True
        )
        db_session.add(executor_history)
        db_session.commit()
        
        # Assert: Executor query is logged
        retrieved = db_session.query(ExecutorQueryHistory).filter_by(id=executor_history.id).first()
        
        assert retrieved is not None
        assert retrieved.query_type == "SELECT"
        assert retrieved.row_count == 10
        assert retrieved.success is True
    
    def test_user_can_convert_models_to_dict(self, db_session: Session):
        """
        Test workflow: User can convert models to dictionaries for API responses.
        
        This functional test defines the serialization workflow:
        1. Model is created
        2. User requests dictionary representation
        3. System returns properly formatted dict
        """
        # Arrange: Connection model
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            username="user",
            password="pass",
            database="db"
        )
        db_session.add(connection)
        db_session.commit()
        
        # Act: Convert to dict
        connection_dict = connection.to_dict(include_credentials=False)
        connection_dict_with_creds = connection.to_dict(include_credentials=True)
        
        # Assert: Dict is properly formatted
        assert isinstance(connection_dict, dict)
        assert connection_dict["name"] == "Test DB"
        assert "host" in connection_dict
        assert "password" not in connection_dict  # Should not include password without flag
        
        assert isinstance(connection_dict_with_creds, dict)
        assert "password" in connection_dict_with_creds  # Should include with flag
