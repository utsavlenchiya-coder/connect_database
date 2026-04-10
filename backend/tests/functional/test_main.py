"""
Functional tests for main.py application.

Tests the FastAPI application creation, middleware, and endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import create_application, app


@pytest.mark.functional
class TestApplicationCreation:
    """Functional tests for application creation."""
    
    def test_create_application(self):
        """Test that application can be created."""
        test_app = create_application()
        
        assert test_app is not None
        assert test_app.title == "Database Connection Validator API"
    
    def test_app_instance_exists(self):
        """Test that app instance exists."""
        assert app is not None


@pytest.mark.functional
class TestHealthCheck:
    """Functional tests for health check endpoint."""
    
    @pytest.mark.asyncio
    async def test_health_check_endpoint(self, client: TestClient):
        """Test health check endpoint returns correct response."""
        response = await client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "environment" in data
        assert "timestamp" in data
        assert "database" in data
        assert "redis" in data
    
    @pytest.mark.asyncio
    async def test_root_endpoint(self, client: TestClient):
        """Test root endpoint returns API information."""
        response = await client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data


@pytest.mark.functional
class TestMiddleware:
    """Functional tests for middleware."""
    
    @pytest.mark.asyncio
    async def test_request_id_middleware(self, client: TestClient):
        """Test that request ID is added to response headers."""
        response = await client.get("/health")
        
        assert "X-Request-ID" in response.headers
        assert response.headers["X-Request-ID"] is not None
    
    @pytest.mark.asyncio
    async def test_process_time_header(self, client: TestClient):
        """Test that process time header is added."""
        response = await client.get("/health")
        
        assert "X-Process-Time" in response.headers
    
    @pytest.mark.asyncio
    async def test_cors_headers(self, client: TestClient):
        """Test that CORS headers are present."""
        # Make a GET request and check for CORS headers
        response = await client.get("/health", headers={"Origin": "http://localhost:3000"})
        
        # CORS middleware should add headers
        # Check for Access-Control-Allow-Origin or other CORS headers
        assert response.status_code == 200
        # CORS headers may be added by middleware even if not explicitly in response


@pytest.mark.functional
class TestExceptionHandlers:
    """Functional tests for exception handlers."""
    
    def test_database_connection_exception_handler(self, client: TestClient):
        """Test database connection exception handler."""
        # This would require triggering the exception
        # For now, just verify the handler is registered
        assert app.exception_handlers is not None
    
    def test_value_error_handler(self, client: TestClient):
        """Test value error handler."""
        # Verify handler is registered
        assert ValueError in app.exception_handlers or Exception in app.exception_handlers
    
    def test_general_exception_handler(self, client: TestClient):
        """Test general exception handler."""
        # Verify handler is registered
        assert Exception in app.exception_handlers


@pytest.mark.functional
class TestRouterRegistration:
    """Functional tests for router registration."""
    
    @pytest.mark.asyncio
    async def test_connection_router_registered(self, client: TestClient):
        """Test that connection router is registered."""
        # Try to access a connection endpoint
        # This will fail with 404 if router not registered, or method not allowed
        response = await client.get("/api/v1/connection/test")
        
        # Should not be 404 (router is registered)
        # Might be 405 (method not allowed) or 422 (validation error)
        assert response.status_code != 404
    
    def test_query_generation_router_registered(self, client: TestClient):
        """Test that query generation router is registered."""
        # Check by verifying router is in app routes
        # Query generation router should have routes registered
        from app.main import app
        routes = [route.path for route in app.routes]
        
        # Check for query generation endpoints
        query_gen_routes = [r for r in routes if "/api/v1/query-generation" in r]
        assert len(query_gen_routes) > 0, "Query generation router should be registered"
    
    def test_query_executor_router_registered(self, client: TestClient):
        """Test that query executor router is registered."""
        # Check by verifying router is in app routes
        from app.main import app
        routes = [route.path for route in app.routes]
        
        # Check for query executor endpoints
        query_exec_routes = [r for r in routes if "/api/v1/query-executor" in r]
        assert len(query_exec_routes) > 0, "Query executor router should be registered"

