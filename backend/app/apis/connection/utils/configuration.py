"""
Database Configuration Service

This module unifies database configuration logic, replacing the fragmented approach
previously found in `default_params.py` (environment variables) and `utils.py` (static defaults).

It provides a single source of truth for:
1. Default connection parameters (from environment variables)
2. Static capabilities (ports, supported features, cloud providers)
3. Connection string templates
4. Runtime configuration

Architecture:
- Uses Pydantic models for type safety (DatabaseConfigProfile)
- Implements a Registry pattern for database capabilities
- Decouples configuration from utility logic (SRP)
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel

from app.core.settings import settings
from app.apis.connection.schemas import DatabaseType
from app.core.constants import FEATURE_ACID_COMPLIANCE

class DatabaseCapabilities(BaseModel):
    """Static capabilities and features for a database type."""
    default_port: int
    requires_ssl: Optional[bool] = None
    connection_string_template: str
    features: List[str]
    cloud_providers: List[str]

class DatabaseConnectionParams(BaseModel):
    """Runtime connection parameters (credentials, host, etc.)."""
    host: str = ""
    port: int = 0
    username: str = ""
    password: str = ""
    database: str = ""
    ssl: Optional[bool] = None
    timeout: int = 30
    certificate_path: Optional[str] = None

class DatabaseConfigProfile(BaseModel):
    """Complete configuration profile for a database type."""
    database_type: DatabaseType
    capabilities: DatabaseCapabilities
    defaults: DatabaseConnectionParams

class DatabaseConfigurationService:
    """
    Service to retrieve unified configuration for database types.
    Combines static capabilities with runtime environment defaults.
    """

    # Static capabilities registry
    _CAPABILITIES = {
        DatabaseType.POSTGRESQL: DatabaseCapabilities(
            default_port=5432,
            requires_ssl=True,
            connection_string_template="postgresql://username:***@host:5432/database",
            features=["SSL support", "Transaction support", FEATURE_ACID_COMPLIANCE],
            cloud_providers=["Neon", "Supabase", "AWS RDS", "Google Cloud SQL", "Azure Database"]
        ),
        DatabaseType.MYSQL: DatabaseCapabilities(
            default_port=3306,
            requires_ssl=False,
            connection_string_template="mysql://username:***@host:3306/database",
            features=["SSL support", "Replication", FEATURE_ACID_COMPLIANCE],
            cloud_providers=["PlanetScale", "AWS RDS", "Google Cloud SQL", "Azure Database"]
        ),
        DatabaseType.SQLITE: DatabaseCapabilities(
            default_port=0,
            requires_ssl=False,
            connection_string_template="sqlite:///path/to/database.db",
            features=["File-based", "Serverless", "Zero configuration"],
            cloud_providers=["Local file system"]
        ),
        DatabaseType.NEO4J: DatabaseCapabilities(
            default_port=7687,
            requires_ssl=False,
            connection_string_template="bolt://username:***@host:7687",
            features=["Graph database", "Cypher query language", FEATURE_ACID_COMPLIANCE],
            cloud_providers=["Neo4j Aura", "AWS", "Google Cloud", "Azure"]
        ),
        DatabaseType.ELASTICSEARCH: DatabaseCapabilities(
            default_port=9200,
            requires_ssl=False,
            connection_string_template="http://username:***@host:9200",
            features=["Full-text search", "Analytics", "RESTful API"],
            cloud_providers=["Elastic Cloud", "AWS OpenSearch", "Azure Search"]
        )
    }

    @classmethod
    def get_profile(cls, database_type: DatabaseType) -> DatabaseConfigProfile:
        """
        Get the complete configuration profile for a database type.
        
        Args:
            database_type (DatabaseType): The database type to retrieve.
            
        Returns:
            DatabaseConfigProfile: Unified profile containing defaults and capabilities.
        """
        capabilities = cls._CAPABILITIES.get(database_type)
        if not capabilities:
            # Fallback for unknown types (though Enum prevents this mostly)
            capabilities = DatabaseCapabilities(
                default_port=0,
                connection_string_template="",
                features=[],
                cloud_providers=[]
            )

        defaults = cls._get_environment_defaults(database_type)
        
        return DatabaseConfigProfile(
            database_type=database_type,
            capabilities=capabilities,
            defaults=defaults
        )

    @staticmethod
    def _get_environment_defaults(database_type: DatabaseType) -> DatabaseConnectionParams:
        """
        Retrieve default connection parameters from environment variables.
        Falls back to hardcoded defaults when environment variables are empty.
        
        Args:
            database_type (DatabaseType): The database type.
            
        Returns:
            DatabaseConnectionParams: Populated connection parameters.
        """
        if database_type == DatabaseType.POSTGRESQL:
            # PostgreSQL default values (matching PostgreSQLService defaults)
            DEFAULT_POSTGRES_HOST = ""
            DEFAULT_POSTGRES_PORT = 5432
            DEFAULT_POSTGRES_USER = ""
            DEFAULT_POSTGRES_PASSWORD = ""
            DEFAULT_POSTGRES_DBNAME = ""
            
            return DatabaseConnectionParams(
                host=settings.POSTGRES_HOST or DEFAULT_POSTGRES_HOST,
                port=int(settings.POSTGRES_PORT) if settings.POSTGRES_PORT else DEFAULT_POSTGRES_PORT,
                username=settings.POSTGRES_USER or DEFAULT_POSTGRES_USER,
                password=settings.POSTGRES_PASSWORD or DEFAULT_POSTGRES_PASSWORD,
                database=settings.POSTGRES_DBNAME or DEFAULT_POSTGRES_DBNAME,
                ssl=True
            )
        
        elif database_type == DatabaseType.MYSQL:
            return DatabaseConnectionParams(
                host=settings.MYSQL_DB_HOST,
                port=int(settings.MYSQL_DB_PORT) if settings.MYSQL_DB_PORT else 3306,
                username=settings.MYSQL_DB_USER,
                password=settings.MYSQL_DB_PASSWORD,
                database=settings.MYSQL_DATABASE
            )
            
        elif database_type == DatabaseType.ELASTICSEARCH:
            return DatabaseConnectionParams(
                host=settings.ELASTICSEARCH_HOST,
                port=int(settings.ELASTICSEARCH_PORT) if settings.ELASTICSEARCH_PORT else 9200,
                username=settings.ELASTICSEARCH_USERNAME,
                password=settings.ELASTICSEARCH_PASSWORD,
                ssl=True
            )
            
        elif database_type == DatabaseType.NEO4J:
            return DatabaseConnectionParams(
                host=settings.NEO4J_HOST,
                port=7687,
                username=settings.NEO4J_USER,
                password=settings.NEO4J_PASSWORD,
                database=settings.NEO4J_DB_NAME
            )
            
        return DatabaseConnectionParams()

    @classmethod
    def get_all_profiles(cls) -> Dict[str, Any]:
        """Get profiles for all supported database types."""
        return {
            "supported_types": [t.value for t in DatabaseType],
            "count": len(DatabaseType),
            "details": {
                t.value: cls.get_profile(t).model_dump()
                for t in DatabaseType
            }
        }

def get_database_config_service() -> DatabaseConfigurationService:
    """Dependency provider for DatabaseConfigurationService."""
    return DatabaseConfigurationService()


# ============ Backward Compatibility Functions ============
# These functions are maintained for backward compatibility with default_params.py
# New code should use DatabaseConfigurationService.get_profile() instead


def get_default_connection_params(database_type):
    """
    Get default connection parameters for a specific database type.
    
    DEPRECATED: This function is maintained for backward compatibility.
    New code should use DatabaseConfigurationService.get_profile() instead.
    
    Args:
        database_type: DatabaseType enum or string.
    
    Returns:
        Dict[str, Any]: Dictionary containing default connection parameters.
    """
    # Handle both enum and string inputs
    if isinstance(database_type, str):
        try:
            db_type = DatabaseType(database_type.lower())
        except ValueError:
            # Invalid database type, return empty defaults
            return {
                'host': '',
                'port': 0,
                'username': '',
                'password': '',
                'database': '',
                'ssl': None,
                'timeout': 30
            }
    else:
        db_type = database_type
    
    profile = DatabaseConfigurationService.get_profile(db_type)
    defaults = profile.defaults
    
    return {
        'host': defaults.host,
        'port': defaults.port,
        'username': defaults.username,
        'password': defaults.password,
        'database': defaults.database,
        'ssl': defaults.ssl,
        'timeout': defaults.timeout,
        'certificate_path': defaults.certificate_path if hasattr(defaults, 'certificate_path') else None
    }


def get_default_connection_params_for_frontend(database_type: str):
    """
    Get default connection parameters for frontend consumption.
    
    DEPRECATED: This function is maintained for backward compatibility.
    New code should use DatabaseConfigurationService.get_profile() instead.
    
    Args:
        database_type (str): The type of database as string.
    
    Returns:
        Dict[str, Any]: Dictionary containing default connection parameters for frontend.
    """
    try:
        db_type = DatabaseType(database_type.lower())
        return get_default_connection_params(db_type)
    except ValueError:
        # Invalid database type, return empty defaults
        return {
            'host': '',
            'port': 0,
            'username': '',
            'password': '',
            'database': '',
            'ssl': None,
            'timeout': 10
        }

