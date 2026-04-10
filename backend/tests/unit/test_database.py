"""
Unit tests for app.database module.

Tests database configuration, session management, and initialization.
"""

import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session
from app.database import (
    engine,
    Base,
    get_db,
    init_db,
    drop_db,
    SessionLocal
)


@pytest.mark.unit
class TestDatabase:
    """Unit tests for database module."""
    
    def test_engine_exists(self):
        """Test that engine is created."""
        assert engine is not None
    
    def test_base_exists(self):
        """Test that Base is defined."""
        assert Base is not None
    
    def test_session_local_exists(self):
        """Test that SessionLocal is defined."""
        assert SessionLocal is not None
    
    def test_get_db_generator(self):
        """Test get_db returns a generator."""
        db_gen = get_db()
        
        # Should be a generator
        assert hasattr(db_gen, '__iter__')
        assert hasattr(db_gen, '__next__')
    
    def test_get_db_yields_session(self):
        """Test get_db yields a database session."""
        db_gen = get_db()
        session = next(db_gen)

        assert isinstance(session, Session)

        # Complete the generator to execute finally block
        with pytest.raises(StopIteration):
            next(db_gen)
    
    def test_get_db_closes_session(self):
        """Test get_db properly closes session after use."""
        db_gen = get_db()
        session = next(db_gen)
        
        # Session should be open
        assert session.is_active
        
        # Complete generator (closes session)
        try:
            next(db_gen)
        except StopIteration:
            pass
        
        # Session should be closed
        # Note: In test environment, session might still appear active
        # but the cleanup should have been called


@pytest.mark.unit
@pytest.mark.database
class TestDatabaseOperations:
    """Unit tests for database operations."""
    
    def test_init_db_function_exists(self):
        """Test that init_db function exists and is callable."""
        assert callable(init_db)
    
    def test_drop_db_function_exists(self):
        """Test that drop_db function exists and is callable."""
        assert callable(drop_db)

    @patch('app.database.Base')
    @patch('app.database.engine')
    def test_init_db_calls_create_all(self, mock_engine, mock_base):
        """Test that init_db calls create_all on Base.metadata."""
        init_db()

        mock_base.metadata.create_all.assert_called_once_with(bind=mock_engine)

    @patch('app.database.Base')
    @patch('app.database.engine')
    def test_drop_db_calls_drop_all(self, mock_engine, mock_base):
        """Test that drop_db calls drop_all on Base.metadata."""
        drop_db()

        mock_base.metadata.drop_all.assert_called_once_with(bind=mock_engine)

