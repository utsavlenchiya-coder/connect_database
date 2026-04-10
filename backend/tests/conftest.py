"""
Pytest configuration and shared fixtures.

This module provides shared fixtures for all tests in the test suite.
"""

import os
import tempfile
import pytest
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.database import SessionLocal, Base, engine
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType


@pytest.fixture
def client():
    """
    httpx AsyncClient fixture for testing ASGI app.

    Provides a test client instance for making HTTP requests to the FastAPI application.
    """
    import httpx
    from app.main import app

    # Use httpx.AsyncClient with ASGI transport
    transport = httpx.ASGITransport(app=app)
    client = httpx.AsyncClient(transport=transport, base_url="http://testserver")
    return client


@pytest.fixture
def mock_connection_manager():
    """
    Mock ConnectionManager fixture.
    
    Provides a mock ConnectionManager instance for testing endpoints and services.
    """
    mock_manager = Mock()
    mock_manager.test_connection = AsyncMock()
    mock_manager.get_tables = Mock()
    mock_manager.get_schema = AsyncMock()
    mock_manager._services = {}
    return mock_manager


@pytest.fixture
def temp_sqlite_file(tmp_path):
    """
    Temporary SQLite file fixture.
    
    Creates a temporary SQLite database file for testing.
    The file is automatically cleaned up after the test.
    
    Returns:
        str: Path to the temporary SQLite database file
    """
    # Create a temporary SQLite file
    db_file = tmp_path / "test.db"
    # Create an empty file (SQLite will create the database when first accessed)
    db_file.touch()
    return str(db_file)


@pytest.fixture
def db_session():
    """
    Database session fixture.
    
    Provides a database session for testing database operations.
    The session is automatically rolled back after each test.
    
    Yields:
        Session: SQLAlchemy database session
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create a new session
    session = SessionLocal()
    
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture
def sample_connection_data():
    """
    Sample connection data fixture for PostgreSQL.
    
    Provides sample connection data as a dictionary for testing.
    Can be used for JSON serialization or creating DatabaseConnectionRequest objects.
    
    Returns:
        dict: Sample PostgreSQL connection data dictionary
    """
    return {
        "database_type": "postgresql",
        "host": "localhost",
        "port": 5432,
        "username": "testuser",
        "password": "testpass",
        "database": "testdb",
        "ssl": False,
        "timeout": 5
    }


@pytest.fixture
def sample_sqlite_connection_data(temp_sqlite_file):
    """
    Sample SQLite connection data fixture.
    
    Provides sample SQLite connection data as a dictionary for testing.
    Can be used for JSON serialization or creating DatabaseConnectionRequest objects.
    
    Args:
        temp_sqlite_file: Temporary SQLite file fixture
        
    Returns:
        dict: Sample SQLite connection data dictionary
    """
    return {
        "database_type": "sqlite",
        "host": temp_sqlite_file,
        "port": 0,
        "username": "",
        "password": "",
        "database": "",
        "timeout": 5
    }


@pytest.fixture
def sample_query_data():
    """
    Sample query data fixture.
    
    Provides sample query data for testing query execution.
    
    Returns:
        dict: Sample query data dictionary
    """
    return {
        "query": "SELECT * FROM users LIMIT 10",
        "database_type": "postgresql",
        "connection_id": None
    }


@pytest.fixture
def mock_gemini_client():
    """
    Mock Gemini NLP client fixture.
    
    Provides a mock Gemini client instance for testing NLP services.
    
    Returns:
        Mock: Mock Gemini client with common NLP methods
    """
    mock_client = Mock()
    mock_client.validate_query = AsyncMock(return_value={"valid": True})
    mock_client.explain_query = AsyncMock(return_value="This query selects data")
    mock_client.generate_sql = AsyncMock(return_value="SELECT * FROM users")
    return mock_client


@pytest.fixture
def mock_groq_client():
    """
    Mock Groq NLP client fixture.
    
    Provides a mock Groq client instance for testing NLP services.
    
    Returns:
        Mock: Mock Groq client with common NLP methods
    """
    mock_client = Mock()
    mock_client.validate_query = AsyncMock(return_value={"valid": True})
    mock_client.explain_query = AsyncMock(return_value="This query selects data")
    mock_client.generate_sql = AsyncMock(return_value="SELECT * FROM users")
    return mock_client


@pytest.fixture
def mock_nlp_service():
    """
    Mock NLP service fixture (generic).
    
    Provides a generic mock NLP service for testing.
    Can be used as an alias for mock_gemini_client or mock_groq_client.
    
    Returns:
        Mock: Mock NLP service with common methods
    """
    mock_service = Mock()
    mock_service.validate_query = AsyncMock(return_value={"valid": True})
    mock_service.explain_query = AsyncMock(return_value="This query selects data")
    mock_service.generate_sql = AsyncMock(return_value="SELECT * FROM users")
    return mock_service


@pytest.fixture
def mock_sqlite_service():
    """
    Mock SQLite service fixture.
    
    Provides a mock SQLite service instance for testing.
    
    Returns:
        Mock: Mock SQLite service with common methods
    """
    mock_service = Mock()
    mock_service.get_table_schema = Mock(return_value={"columns": []})
    mock_service.get_all_table_schemas = AsyncMock(return_value={})
    mock_service.test_connection = Mock()
    mock_service.get_tables = Mock(return_value=[])
    return mock_service


@pytest.fixture
def auth_token():
    """
    Generate a valid JWT access token for testing.
    
    Returns:
        str: Valid JWT access token
    """
    from app.core import security
    from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseType
    from datetime import timedelta
    
    # Create sample connection data
    conn_data = DatabaseConnectionRequest(
        database_type=DatabaseType.POSTGRESQL,
        host="localhost",
        port=5432,
        username="testuser",
        password="testpass",
        database="testdb"
    )
    
    # Serialize and encrypt
    creds_json = conn_data.model_dump_json()
    encrypted_creds = security.encrypt_data(creds_json)
    
    # Create token
    access_token = security.create_access_token(
        data={"sub": "db_user", "creds": encrypted_creds},
        expires_delta=timedelta(minutes=30),
        token_type="access",
        audience="database-api"
    )
    
    return access_token


@pytest.fixture
def auth_headers(auth_token):
    """
    Generate authorization headers with JWT token.
    
    Args:
        auth_token: JWT access token fixture
        
    Returns:
        dict: Headers dictionary with Authorization bearer token
    """
    return {"Authorization": f"Bearer {auth_token}"}


@pytest.fixture
def authenticated_client(auth_headers):
    """
    httpx AsyncClient with authentication headers for testing ASGI app.

    Args:
        auth_headers: Authorization headers fixture

    Returns:
        httpx.AsyncClient: Test client with pre-configured auth headers
    """
    import httpx
    from app.main import app

    # Use httpx.AsyncClient with ASGI transport
    transport = httpx.ASGITransport(app=app)
    client = httpx.AsyncClient(transport=transport, base_url="http://testserver")
    # Store headers for easy access
    client.headers.update(auth_headers)
    return client


@pytest.fixture
def mock_request():
    """
    Mock Starlette Request object for rate limiter.

    Provides a proper Starlette Request instance that satisfies the slowapi rate limiter requirements.

    Returns:
        Request: Starlette Request object
    """
    from starlette.requests import Request
    from starlette.datastructures import Headers

    # Create a minimal ASGI scope for the Request
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/test",
        "query_string": b"",
        "headers": [(b"host", b"testserver")],
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 8000),
        "scheme": "http",
        "root_path": "",
    }

    # Create a Request object
    request = Request(scope)
    return request


@pytest.fixture(autouse=True)
def mock_token_revocation():
    """
    Mock token revocation to return False (not revoked) for all tests.

    This prevents 401 errors in tests due to Redis not being available.
    """
    with patch('app.core.security.is_token_revoked', return_value=False):
        yield


@pytest.fixture(autouse=True)
def disable_rate_limiting():
    """
    Disable rate limiting for all tests.
    
    Sets the limiter instance mapped to the app to be disabled.
    """
    if hasattr(app.state, "limiter"):
        app.state.limiter.enabled = False
    yield
    if hasattr(app.state, "limiter"):
        app.state.limiter.enabled = True
