"""
Main FastAPI Application Entry Point

This module serves as the entry point for the Database Connection Validator API.
It configures the FastAPI application with all necessary middleware, routes,
and error handlers for production deployment.

Features:
- CORS middleware for frontend integration
- Comprehensive error handling
- Request/response logging
- Health check endpoints
- API documentation
"""

# Standard library imports
import logging
import time
import uuid
from contextlib import asynccontextmanager

# Third-party imports
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

# Local application imports
from app.core.constants import (
    CLIENT_UNKNOWN,
    DEFAULT_CORS_ORIGINS,
    ERROR_INTERNAL_SERVER_ERROR,
    ERROR_INVALID_INPUT,
    ERROR_UNEXPECTED,
    HEADER_PROCESS_TIME,
    HEALTH_STATUS_HEALTHY,
    HTTP_BAD_REQUEST,
    HTTP_INTERNAL_SERVER_ERROR,
    HTTP_METHODS_ALLOWED,
)
from app.core.exceptions import DatabaseConnectionException
from app.core.logger import setup_logging
from app.core.schemas import APIResponse
from app.core.settings import settings
from app.auth_database import init_auth_db
from app.database import Base, engine

# Import all new module routers
from app.apis.connection.routes import router as connection_router
from app.apis.query_executor.routes import router as query_executor_router
from app.apis.query_generation.routes import router as query_generation_router
from app.apis.auth.routes import router as auth_router
from app.apis.auth import models as auth_models  # noqa: F401

# Import all SQLAlchemy models (required for Base.metadata.create_all)
# Import AFTER routes to prevent circular import issues

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Reduce watchfiles logging verbosity (only show warnings/errors)
logging.getLogger("watchfiles.main").setLevel(logging.WARNING)

# Rate Limiting Setup
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Initialize rate limiter with Redis backend
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}" if settings.REDIS_ENABLED else None,
    enabled=settings.REDIS_ENABLED,
    default_limits=["100/minute"]  # Global default limit
)
logger.info(f"Rate limiting initialized (Redis enabled: {settings.REDIS_ENABLED})")



@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events.
    
    Yields:
        None: Control back to FastAPI after setup
    """
    # Startup
    logger.info("Starting Database Connection Validator API...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    
    # Initialize database tables
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created")

    try:
        init_auth_db()
        logger.info("✅ Authentication database tables created")
    except Exception as exc:
        logger.error(f"Authentication database initialization failed: {exc}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Database Connection Validator API...")
    
    # Close all database connection pools
    try:
        from app.core.connection_pool import get_connection_pool_manager
        pool_manager = get_connection_pool_manager()
        pool_manager.close_all_pools()
        logger.info("✅ All database connection pools closed")
    except Exception as e:
        logger.error(f"Error closing connection pools: {e}")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description="""
        A robust API for validating database connections and managing data.
        
        ## Features
        - **Database Connections**: PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch validation
        - **AI-Powered Queries**: Natural language to SQL conversion
        - **Security**: Secure authentication and data handling
        - **Production Ready**: Structured logging, health checks, monitoring
        - **Rate Limiting**: API abuse prevention with configurable limits
        """,
        version=settings.VERSION,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # Add rate limiter to app state
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


    # Add security middleware
    if settings.ALLOWED_HOSTS:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS
        )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS or DEFAULT_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=HTTP_METHODS_ALLOWED,
        allow_headers=[
            "Content-Type",
            "Authorization",
            "Accept",
            "X-Request-ID",
            "X-AI-Token"
        ],
        expose_headers=[
            "X-Request-ID",
            "X-Process-Time"
        ],
    )

    # Add request logging middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        """Add unique request ID to all requests for tracking."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        """Log all incoming requests and responses."""
        start_time = time.time()
        request_id = getattr(request.state, 'request_id', None)
        
        # Log request
        logger.info(
            f"Request: {request.method} {request.url.path} - "
            f"Client: {request.client.host if request.client else CLIENT_UNKNOWN}"
        )
        
        # Process request
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        logger.info(
            f"Response: {response.status_code} - "
            f"Process time: {process_time:.4f}s"
        )
        
        # Add process time header
        response.headers[HEADER_PROCESS_TIME] = str(process_time)
        
        return response
    
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        """
        Add security headers to all responses.
        
        Headers added:
        - X-Content-Type-Options: Prevents MIME-type sniffing
        - X-Frame-Options: Prevents clickjacking attacks
        - X-XSS-Protection: Legacy XSS protection for older browsers
        - Strict-Transport-Security: Forces HTTPS (production only)
        - Referrer-Policy: Controls referrer information leakage
        - Permissions-Policy: Disables unnecessary browser features
        """
        response = await call_next(request)
        
        # Prevent MIME-type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # Prevent clickjacking attacks
        response.headers["X-Frame-Options"] = "DENY"
        
        # Legacy XSS protection (for older browsers)
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Force HTTPS in production (requires valid SSL certificate)
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Control referrer information leakage
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Disable unnecessary browser features (geolocation, microphone, camera)
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        return response

    # Include Module Routers (3-Module Architecture)
    # MODULE 1: Connection - Database connectivity and management
    app.include_router(connection_router, prefix="/api/v1/connection", tags=["Connection"])
    
    # MODULE 2: Query Generation - AI-powered SQL generation
    app.include_router(query_generation_router, prefix="/api/v1/query-generation", tags=["Query Generation"])
    
    # MODULE 3: Query Executor - SQL query execution
    app.include_router(query_executor_router, prefix="/api/v1/query-executor", tags=["Query Executor"])

    # MODULE 4: Auth - User authentication
    app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])

    # Add exception handlers
    @app.exception_handler(DatabaseConnectionException)
    async def database_connection_exception_handler(request: Request, exc: DatabaseConnectionException):
        """Handle database connection exceptions."""
        request_id = getattr(request.state, 'request_id', None)
        logger.error(f"Database connection error: {exc.message} [Request ID: {request_id}]")
        
        response = APIResponse(
            success=False,
            message=exc.message,
            error_code=exc.error_code,
            data=None,
            request_id=request_id
        )
        return JSONResponse(
            status_code=400,
            content=jsonable_encoder(response)
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle validation errors."""
        request_id = getattr(request.state, 'request_id', None)
        logger.error(f"Validation error: {str(exc)} [Request ID: {request_id}]")
        
        response = APIResponse(
            success=False,
            message=ERROR_INVALID_INPUT,
            error_code="VALIDATION_ERROR",
            data={"error": str(exc)},
            request_id=request_id
        )
        return JSONResponse(
            status_code=HTTP_BAD_REQUEST,
            content=jsonable_encoder(response)
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected errors."""
        request_id = getattr(request.state, 'request_id', None)
        logger.error(f"Unexpected error: {str(exc)} [Request ID: {request_id}]", exc_info=True)
        
        response = APIResponse(
            success=False,
            message=ERROR_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_SERVER_ERROR",
            data={"error": ERROR_UNEXPECTED} if settings.DEBUG else None,
            request_id=request_id
        )
        return JSONResponse(
            status_code=HTTP_INTERNAL_SERVER_ERROR,
            content=jsonable_encoder(response)
        )

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint for monitoring."""
        health_status = {
            "status": HEALTH_STATUS_HEALTHY,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT,
            "timestamp": time.time(),
            "database": "unknown",
            "redis": "disabled"
        }
        
        # Check database connectivity
        try:
            with engine.connect() as connection:
                from sqlalchemy import text
                connection.execute(text("SELECT 1"))
            health_status["database"] = "connected"
        except Exception as e:
            logger.error(f"Health check failed: Database connection error: {e}")
            health_status["status"] = "unhealthy"
            health_status["database"] = "disconnected"
        
        # Check Redis connectivity if enabled
        if settings.REDIS_ENABLED:
            try:
                import redis.asyncio as redis
                
                redis_params = {
                    "host": settings.REDIS_HOST,
                    "port": settings.REDIS_PORT,
                    "db": settings.REDIS_DB,
                    "socket_timeout": 2.0  # Quick timeout for health check
                }
                
                if settings.REDIS_PASSWORD:
                    redis_params["password"] = settings.REDIS_PASSWORD
                
                if settings.REDIS_SSL:
                    redis_params["ssl"] = True
                    
                redis_client = redis.Redis(**redis_params)
                if await redis_client.ping():
                    health_status["redis"] = "connected"
                else:
                    health_status["redis"] = "disconnected"
                    health_status["status"] = "unhealthy"  # Or degraded
                
                await redis_client.close()
            except Exception as e:
                logger.error(f"Health check failed: Redis connection error: {e}")
                health_status["redis"] = f"disconnected"
                health_status["status"] = "unhealthy"  # Or degraded
            
        return health_status

    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint with API information."""
        return {
            "message": settings.APP_NAME,
            "version": settings.VERSION,
            "docs_url": "/docs" if settings.DEBUG else "Documentation disabled in production",
            "health_check": "/health"
        }

    return app


# Create the application instance
app = create_application()


if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting server...")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        reload_dirs=["app"],  # Only watch backend app directory
        reload_excludes=[
            # Frontend and external directories
            "frontend/*",
            "node_modules/*",
            "venv/*",
            ".venv/*",
            # File types
            "*.log",
            "*.db",
            "*.sqlite",
            "*.sqlite3",
            "*.pyc",
            "*.pyo",
            "*.pyd",
            "*.py~",
            "*.swp",
            "*.swo",
            "*~",
            # Cache and temporary directories
            "**/__pycache__/**",
            "**/__pycache__",
            "**/.pytest_cache/**",
            "**/.mypy_cache/**",
            "**/.coverage",
            "**/htmlcov/**",
            "**/.cache/**",
            "**/tmp/**",
            "**/temp/**",
            # IDE and editor files
            "**/.vscode/**",
            "**/.idea/**",
            "**/*.swp",
            "**/*.swo",
            "**/.DS_Store",
            # Build and dist directories
            "**/build/**",
            "**/dist/**",
            "**/egg-info/**",
        ],
    )

