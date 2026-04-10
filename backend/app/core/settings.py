"""
Application Configuration

This module contains all configuration settings for the application,
including environment variables, database settings, and security configurations.
Uses Pydantic Settings for type-safe configuration management.
"""

from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import List, Optional, Union

from app.core.constants import (
    ERROR_DEBUG_MUST_BE_FALSE_PRODUCTION,
    ERROR_CORS_ORIGIN_REQUIRED,
    ERROR_SECRET_KEY_TOO_SHORT,
    ERROR_REDIS_DB_RANGE,
    ERROR_REDIS_PORT_RANGE,
    ERROR_REDIS_TTL_INVALID,
)


class Settings(BaseSettings):
    """
    Application settings with environment variable support.
    
    All settings can be overridden using environment variables with the same name.
    """
    
    # Application Settings
    APP_NAME: str = Field(default="Database Connection Validator API", description="Application name")
    VERSION: str = Field(default="1.0.0", description="Application version")
    ENVIRONMENT: str = Field(default="development", description="Environment (development, staging, production)")
    DEBUG: bool = Field(default=True, description="Debug mode")
    
    # Server Settings
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8000, description="Server port")
    
    # Security Settings
    SECRET_KEY: str = Field(default="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7", description="Secret key for JWT")
    ALLOWED_HOSTS: Optional[Union[str, List[str]]] = Field(default=None, description="Allowed hosts for TrustedHostMiddleware")
    ALLOWED_ORIGINS: Union[str, List[str]] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001", "http://localhost:3002", "http://127.0.0.1:3002", "http://localhost:3003", "http://127.0.0.1:3003", "http://localhost:3004", "http://127.0.0.1:3004"],
        description="Allowed CORS origins"
    )
    
    # JWT Settings
    ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Access token expiration in minutes")
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, description="Refresh token expiration in days")
    AI_TOKEN_EXPIRE_DAYS: int = Field(default=7, description="AI token expiration in days (reduced from 30 for security)")
    
    # Database Settings (SQLAlchemy)
    DATABASE_URL: str = Field(default="sqlite:///./users.db", description="Database connection URL")
    AUTH_DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/queryverse",
        description="Dedicated database URL for user authentication storage"
    )
    
    # Database Connection Pool Settings
    DB_POOL_SIZE: int = Field(default=500, description="Database connection pool size")
    DB_MAX_OVERFLOW: int = Field(default=10, description="Maximum overflow connections")
    DB_POOL_TIMEOUT: int = Field(default=30, description="Pool timeout in seconds")
    DB_POOL_RECYCLE: int = Field(default=3600, description="Connection recycle time in seconds")
    DB_CONNECT_TIMEOUT: int = Field(default=30, description="Database connection timeout in seconds")
    
    # Database Connection Settings (for database testing feature)
    DEFAULT_CONNECTION_TIMEOUT: int = Field(default=5, description="Default connection timeout in seconds")
    MAX_CONNECTION_RETRIES: int = Field(default=1, description="Maximum connection retry attempts")
    
    # Default Test Database Credentials (PostgreSQL)
    TEST_DB_NAME: str = Field(default="", description="Default test database name")
    TEST_DB_USER: str = Field(default="", description="Default test database user")
    TEST_DB_PASSWORD: str = Field(default="", description="Default test database password")
    TEST_DB_HOST: str = Field(default="", description="Default test database host")
    TEST_DB_PORT: str = Field(default="", description="Default test database port")
    
    # Default Database Connection Parameters
    # PostgreSQL Defaults (Neon Database)
    POSTGRES_DBNAME: str = Field(default="", description="Default PostgreSQL database name")
    POSTGRES_USER: str = Field(default="", description="Default PostgreSQL username")
    POSTGRES_PASSWORD: str = Field(default="", description="Default PostgreSQL password")
    POSTGRES_HOST: str = Field(default="", description="Default PostgreSQL host")
    POSTGRES_PORT: str = Field(default="", description="Default PostgreSQL port")
    
    # MySQL Defaults
    MYSQL_DB_HOST: str = Field(default="", description="Default MySQL host")
    MYSQL_DB_PORT: str = Field(default="", description="Default MySQL port")
    MYSQL_DB_USER: str = Field(default="", description="Default MySQL username")
    MYSQL_DB_PASSWORD: str = Field(default="", description="Default MySQL password")
    MYSQL_DATABASE: str = Field(default="", description="Default MySQL database name")
    
    # Elasticsearch Defaults
    ELASTICSEARCH_HOST: str = Field(default="", description="Default Elasticsearch host")
    ELASTICSEARCH_PORT: str = Field(default="", description="Default Elasticsearch port")
    ELASTICSEARCH_USERNAME: str = Field(default="", description="Default Elasticsearch username")
    ELASTICSEARCH_PASSWORD: str = Field(default="", description="Default Elasticsearch password")
    
    # Neo4j Defaults
    NEO4J_HOST: str = Field(default="", description="Default Neo4j host")
    NEO4J_USER: str = Field(default="", description="Default Neo4j username")
    NEO4J_PASSWORD: str = Field(default="", description="Default Neo4j password")
    NEO4J_DB_NAME: str = Field(default="", description="Default Neo4j database name")
    
    # Logging Settings
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format string"
    )
    
    # Rate Limiting (for future implementation)
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Rate limit requests per minute")
    RATE_LIMIT_WINDOW: int = Field(default=60, description="Rate limit window in seconds")
    
    # Common LLM Settings
    DEFAULT_MAX_RETRIES: int = Field(default=3, description="Maximum retry attempts for LLM calls")
    RETRY_BACKOFF_BASE: int = Field(default=2, description="Backoff base for exponential retry")
    INITIAL_RETRY_DELAY: int = Field(default=1, description="Initial retry delay in seconds")
    AI_REQUEST_TIMEOUT: int = Field(default=30, description="Timeout for AI API requests in seconds")

    # Redis Cache Settings
    REDIS_ENABLED: bool = Field(
        default=True, description="Enable Redis caching for database schemas (set to false for local development)"
    )
    REDIS_HOST: str = Field(
        default="localhost",
        description="Redis server host (localhost for local, FQDN for remote)",
    )
    REDIS_PORT: int = Field(default=6379, description="Redis server port (default: 6379)")
    REDIS_USERNAME: Optional[str] = Field(
        default=None,
        description="Redis username for ACL-enabled instances (optional)",
    )
    REDIS_PASSWORD: Optional[str] = Field(
        default=None,
        description="Redis password (None for local Redis, required for cloud Redis)",
    )
    REDIS_DB: int = Field(default=0, description="Redis database number (0-15)")
    REDIS_TTL: int = Field(
        default=600,
        description="Redis cache TTL in seconds (default: 10 minutes)",
    )
    REDIS_SSL: bool = Field(
        default=False,
        description="Use SSL/TLS for Redis connection (True for cloud Redis)",
    )
    REDIS_SOCKET_TIMEOUT: int = Field(default=5, description="Redis socket timeout in seconds")
    REDIS_SOCKET_CONNECT_TIMEOUT: int = Field(
        default=5, description="Redis connection timeout in seconds"
    )
    REDIS_MAX_CONNECTIONS: int = Field(default=50, description="Maximum Redis connection pool size")
    REDIS_RETRY_ON_TIMEOUT: bool = Field(
        default=True, description="Retry Redis operations on timeout"
    )
    REDIS_DECODE_RESPONSES: bool = Field(
        default=True, description="Decode Redis responses as strings (True) or bytes (False)"
    )
    
    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """
        Validate environment setting.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (str): Environment value to validate
            
        Returns:
            str: Validated environment value
            
        Raises:
            ValueError: If environment is not one of the allowed values
        """
        allowed_envs = ["development", "staging", "production"]
        if v not in allowed_envs:
            raise ValueError(f"Environment must be one of: {allowed_envs}")
        return v
    
    @field_validator("DEBUG")
    @classmethod
    def validate_debug(cls, v: bool, info) -> bool:
        """
        Ensure DEBUG is False in production.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (bool): DEBUG value to validate
            info (ValidationInfo): Validation info object from Pydantic
            
        Returns:
            bool: Validated DEBUG value
            
        Raises:
            ValueError: If DEBUG is True in production environment
        """
        if info.data.get("ENVIRONMENT") == "production" and v:
            raise ValueError(ERROR_DEBUG_MUST_BE_FALSE_PRODUCTION)
        return v
    
    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, v):
        """
        Parse ALLOWED_HOSTS from comma-separated string or list.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (Optional[Union[str, List[str]]]): Value to parse (can be None, empty string, string, or list)
            
        Returns:
            Optional[List[str]]: List of host strings or None
        """
        if v is None or v == "":
            return None
        if isinstance(v, str):
            return [host.strip() for host in v.split(",") if host.strip()]
        return v
    
    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        """
        Parse ALLOWED_ORIGINS from comma-separated string or list.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (Union[str, List[str]]): Value to parse (can be string or list)
            
        Returns:
            List[str]: List of origin strings
        """
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def validate_origins(cls, v: List[str]) -> List[str]:
        """
        Validate CORS origins.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (List[str]): List of CORS origin strings
            
        Returns:
            List[str]: Validated list of origins
            
        Raises:
            ValueError: If no origins are provided
        """
        if not v:
            raise ValueError(ERROR_CORS_ORIGIN_REQUIRED)
        return v
    
    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        """
        Validate secret key strength and ensure it's not the default value.
        
        Args:
            cls (Type[Settings]): The Settings class
            v (str): Secret key to validate
            info (ValidationInfo): Validation info object from Pydantic
            
        Returns:
            str: Validated secret key
            
        Raises:
            ValueError: If secret key is too short or is the default value in production
        """
        environment = info.data.get("ENVIRONMENT", "development")

        # Enforce minimum length universally
        if len(v) < 32:
            raise ValueError(ERROR_SECRET_KEY_TOO_SHORT)

        # Disallow the insecure default key in all environments (fail fast)
        default_key = "your-secret-key-change-in-production-min-32-chars-long"
        if v == default_key:
            raise ValueError(
                "SECRET_KEY is using the default placeholder value. "
                "Generate a secure key with: "
                "python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )

        # Require higher entropy in production
        if environment == "production":
            unique_chars = len(set(v))
            if unique_chars < 20:
                raise ValueError(
                    f"SECRET_KEY has insufficient entropy for production. "
                    f"Found {unique_chars} unique characters, need at least 20. "
                    f"Generate a secure key with: "
                    f"python -c 'import secrets; print(secrets.token_urlsafe(32))'"
                )

        return v

    @field_validator("REDIS_PASSWORD", mode="before")
    @classmethod
    def parse_redis_password(cls, v):
        """
        Parse Redis password - convert empty string to None.

        This enables smart logic:
        - None/empty = local Redis (no auth)
        - Non-empty = remote Redis (with auth)

        Args:
            cls (Type[Settings]): The Settings class
            v (Optional[str]): Redis password value

        Returns:
            Optional[str]: Parsed password or None
        """
        if v == "" or v is None:
            return None
        return v

    @field_validator("REDIS_DB")
    @classmethod
    def validate_redis_db(cls, v: int) -> int:
        """
        Validate Redis database number.

        Args:
            cls (Type[Settings]): The Settings class
            v (int): Redis DB number

        Returns:
            int: Validated DB number

        Raises:
            ValueError: If DB number is not between 0-15
        """
        if not 0 <= v <= 15:
            raise ValueError(ERROR_REDIS_DB_RANGE)
        return v

    @field_validator("REDIS_PORT")
    @classmethod
    def validate_redis_port(cls, v: int) -> int:
        """
        Validate Redis port number.

        Args:
            cls (Type[Settings]): The Settings class
            v (int): Redis port

        Returns:
            int: Validated port number

        Raises:
            ValueError: If port is not in valid range
        """
        if not 1 <= v <= 65535:
            raise ValueError(ERROR_REDIS_PORT_RANGE)
        return v

    @field_validator("REDIS_TTL")
    @classmethod
    def validate_redis_ttl(cls, v: int) -> int:
        """
        Validate Redis TTL value.

        Args:
            cls (Type[Settings]): The Settings class
            v (int): TTL in seconds

        Returns:
            int: Validated TTL

        Raises:
            ValueError: If TTL is not positive
        """
        if v <= 0:
            raise ValueError(ERROR_REDIS_TTL_INVALID)
        return v
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore"  # Ignore extra fields in .env that aren't in Settings
    }


# Create global settings instance
settings = Settings()


def get_settings() -> Settings:
    """
    Get application settings instance.
    
    Returns:
        Settings: Application settings instance
    """
    return settings
