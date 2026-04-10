"""
Integration tests for connection models with database operations.

Tests how models interact with database, relationships, and encryption.
"""

import pytest
from app.apis.connection.models import SavedConnection, ConnectionHistory, QueryHistory
from app.apis.connection.schemas import DatabaseType, ConnectionStatus
from sqlalchemy.orm import Session


@pytest.mark.integration
@pytest.mark.database
class TestModelsIntegration:
    """Integration tests for connection models."""
    
    def test_connection_history_relationship(self, db_session: Session):
        """Test relationship between SavedConnection and ConnectionHistory."""
        # Arrange: Create connection
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        # Act: Add history entries
        history1 = ConnectionHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS
        )
        history2 = ConnectionHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.FAILED,
            error_message="Connection timeout"
        )
        db_session.add_all([history1, history2])
        db_session.commit()
        
        # Assert: Relationship works
        db_session.refresh(connection)
        assert len(connection.connection_histories) == 2
        assert connection.connection_histories[0].status == ConnectionStatus.SUCCESS
        assert connection.connection_histories[1].status == ConnectionStatus.FAILED
    
    def test_query_history_relationship(self, db_session: Session):
        """Test relationship between SavedConnection and QueryHistory."""
        # Arrange: Create connection
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        # Act: Add query history entries
        query1 = QueryHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            success=True
        )
        query2 = QueryHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            query_text="UPDATE users SET name = 'Test'",
            query_type="UPDATE",
            success=True
        )
        db_session.add_all([query1, query2])
        db_session.commit()
        
        # Assert: Relationship works
        db_session.refresh(connection)
        assert len(connection.query_histories) == 2
        assert connection.query_histories[0].query_type == "SELECT"
        assert connection.query_histories[1].query_type == "UPDATE"
    
    def test_encryption_decryption_round_trip(self, db_session: Session):
        """Test that encryption and decryption work correctly."""
        # Arrange: Connection with credentials
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="secret-host",
            port=5432,
            username="secret-user",
            password="secret-pass",
            database="secret-db"
        )
        
        # Act: Save and retrieve
        db_session.add(connection)
        db_session.commit()
        db_session.refresh(connection)
        
        # Assert: Values are encrypted in storage but decrypted on access
        assert connection.host_encrypted != "secret-host"  # Should be encrypted
        assert connection.host == "secret-host"  # Should decrypt correctly
        assert connection.username == "secret-user"
        assert connection.password == "secret-pass"
        assert connection.database == "secret-db"
    
    def test_cascade_delete_connection_histories(self, db_session: Session):
        """Test that connection histories are deleted when connection is deleted."""
        # Arrange: Connection with histories
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        history = ConnectionHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432,
            status=ConnectionStatus.SUCCESS
        )
        db_session.add(history)
        db_session.commit()
        
        history_id = history.id
        
        # Act: Delete connection
        db_session.delete(connection)
        db_session.commit()
        
        # Assert: History is also deleted
        deleted_history = db_session.query(ConnectionHistory).filter_by(id=history_id).first()
        assert deleted_history is None
    
    def test_cascade_delete_query_histories(self, db_session: Session):
        """Test that query histories are deleted when connection is deleted."""
        # Arrange: Connection with query histories
        connection = SavedConnection(
            name="Test DB",
            database_type=DatabaseType.SQLITE,
            host="localhost",
            port=5432
        )
        db_session.add(connection)
        db_session.commit()
        
        query = QueryHistory(
            connection_id=connection.id,
            database_type=DatabaseType.SQLITE,
            query_text="SELECT * FROM users",
            query_type="SELECT",
            success=True
        )
        db_session.add(query)
        db_session.commit()
        
        query_id = query.id
        
        # Act: Delete connection
        db_session.delete(connection)
        db_session.commit()
        
        # Assert: Query history is also deleted
        deleted_query = db_session.query(QueryHistory).filter_by(id=query_id).first()
        assert deleted_query is None
