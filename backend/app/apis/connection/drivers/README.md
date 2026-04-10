# Drivers Package

**Purpose:** Database-specific connection implementations using the Strategy Pattern.

This package contains concrete implementations for each supported database type. All drivers inherit from `BaseDatabaseService`, ensuring consistent interfaces across different databases.

---

## 📁 Structure

```
drivers/
├── __init__.py              # Exports all drivers and base class
├── driver_base.py           # Abstract base class (Strategy Pattern)
├── postgresql.py             # PostgreSQL implementation
├── mysql.py                  # MySQL implementation
├── sqlite.py                 # SQLite implementation
├── neo4j.py                  # Neo4j graph database implementation
├── elasticsearch.py         # Elasticsearch implementation
└── schema_batch_fetcher.py  # Batch schema fetching utility
```

---

## 🎯 Core Concept: Strategy Pattern

All database drivers implement the same interface (`BaseDatabaseService`), allowing the system to switch between databases at runtime without code changes.

```
BaseDatabaseService (Abstract)
    ├── PostgreSQLService
    ├── MySQLService
    ├── SQLiteService
    ├── Neo4jService
    └── ElasticsearchService
```

---

## 📋 Module Responsibilities

### `driver_base.py`
**Purpose:** Abstract base class defining the contract for all database drivers.

**Key Methods (All Must Be Implemented):**
- `test_connection()` - Test database connection
- `create_connection_string()` - Build database connection string
- `is_serverless_database()` - Check if database is cloud/serverless

**Key Features:**
- Enforces consistent interface across all databases
- Provides common validation logic
- Handles connection timing and error formatting

**Example:**
```python
from app.apis.connection.drivers.driver_base import BaseDatabaseService

class MyNewDatabaseService(BaseDatabaseService):
    def test_connection(self, request):
        # Must implement this method
        pass
    
    def create_connection_string(self, request):
        # Must implement this method
        pass
    
    def is_serverless_database(self, host):
        # Must implement this method
        pass
```

---

### `postgresql.py`
**Purpose:** PostgreSQL database connection and operations.

**Key Features:**
- Supports traditional PostgreSQL and cloud providers (Neon, Supabase, AWS RDS)
- SSL/TLS connection handling
- Comprehensive error parsing (authentication, connection, SSL errors)
- Table and schema extraction
- Query execution

**Dependencies:**
- `psycopg2` - PostgreSQL adapter

**Example Usage:**
```python
from app.apis.connection.drivers.postgresql import PostgreSQLService

service = PostgreSQLService()
response = service.test_connection(request)
```

---

### `mysql.py`
**Purpose:** MySQL/MariaDB database connection and operations.

**Key Features:**
- MySQL and MariaDB support
- SSL connection support
- Error handling for MySQL-specific errors
- Table and schema extraction

**Dependencies:**
- `pymysql` or `mysql-connector-python` - MySQL adapter

---

### `sqlite.py`
**Purpose:** SQLite file-based database connection and operations.

**Key Features:**
- File-based database handling
- Temporary file management
- Table and schema extraction
- Query execution

**Special Considerations:**
- SQLite doesn't use network connections (host = file path)
- No username/password required
- Port is always 0

---

### `neo4j.py`
**Purpose:** Neo4j graph database connection and operations.

**Key Features:**
- Graph database support
- Cypher query execution
- Node and relationship extraction

**Dependencies:**
- `neo4j` - Neo4j Python driver

---

### `elasticsearch.py`
**Purpose:** Elasticsearch connection and operations.

**Key Features:**
- REST API-based connection
- Index and document operations
- Search query execution

**Dependencies:**
- `elasticsearch` - Elasticsearch Python client

---

### `schema_batch_fetcher.py`
**Purpose:** Utility for efficiently fetching schemas from multiple tables.

**Key Features:**
- Batch processing for performance
- Parallel schema extraction
- Error handling for individual table failures

**When to Use:**
- When fetching schemas for many tables
- When performance is critical

---

## 🔧 How to Add a New Database Driver

See the comprehensive guide: [HOW_TO_ADD_NEW_DATABASE.md](../HOW_TO_ADD_NEW_DATABASE.md)

**Quick Steps:**
1. Create new file: `drivers/your_database.py`
2. Inherit from `BaseDatabaseService`
3. Implement required methods
4. Register in `ConnectionManager` (see `services/connection_manager.py`)

---

## 🏗️ Architecture Pattern

### Driver Selection Flow

```
ConnectionManager
    ↓
Selects appropriate driver based on DatabaseType
    ↓
BaseDatabaseService (interface)
    ↓
Concrete Driver (PostgreSQLService, MySQLService, etc.)
    ↓
Database-specific operations
```

### Example Flow

```python
# In ConnectionManager
request = DatabaseConnectionRequest(database_type=DatabaseType.POSTGRESQL)

# Manager selects PostgreSQL driver
service = self._services[DatabaseType.POSTGRESQL]  # Returns PostgreSQLService

# All drivers have same interface
response = service.test_connection(request)  # Works for any database type
```

---

## ✅ Implementation Requirements

### Required Methods

Every driver **must** implement these methods from `BaseDatabaseService`:

#### 1. `test_connection(request: DatabaseConnectionRequest) -> DatabaseConnectionResponse`
**Purpose:** Test if a database connection is successful.

**Requirements:**
- Validate connection parameters
- Attempt connection
- Measure response time
- Return standardized response
- Handle all connection errors gracefully

**Example:**
```python
def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
    start_time = time.time()
    try:
        # Attempt connection
        conn = self._connect(request)
        conn.close()
        
        response_time = (time.time() - start_time) * 1000  # Convert to ms
        
        return DatabaseConnectionResponse(
            success=True,
            status=ConnectionStatus.SUCCESS,
            response_time_ms=int(response_time),
            connection_info=self._create_connection_info(request, ssl_enabled=True)
        )
    except Exception as e:
        # Handle errors
        return DatabaseConnectionResponse(
            success=False,
            status=ConnectionStatus.FAILED,
            error_message=str(e)
        )
```

#### 2. `create_connection_string(request: DatabaseConnectionRequest) -> str`
**Purpose:** Build a connection string for the database.

**Requirements:**
- Format database-specific connection string
- Include all required parameters
- Handle optional parameters (SSL, timeout, etc.)

**Example:**
```python
def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
    return f"postgresql://{request.username}:{request.password}@{request.host}:{request.port}/{request.database}"
```

#### 3. `is_serverless_database(host: str) -> bool`
**Purpose:** Detect if database is a cloud/serverless service.

**Requirements:**
- Check host patterns for known cloud providers
- Return True for cloud databases, False for self-hosted

**Example:**
```python
def is_serverless_database(self, host: str) -> bool:
    cloud_patterns = [
        r'.*\.neon\.tech',
        r'.*\.supabase\.co',
        r'.*\.rds\.amazonaws\.com'
    ]
    return any(re.match(pattern, host) for pattern in cloud_patterns)
```

### Optional Methods

Drivers may implement additional methods for extended functionality:
- `get_tables()` - List all tables
- `get_table_schema()` - Get schema for a table
- `execute_query()` - Execute SQL queries
- `get_table_data()` - Fetch table data

---

## 🎯 Best Practices

### 1. **Error Handling**
Always provide user-friendly error messages:

```python
try:
    conn = psycopg2.connect(...)
except psycopg2.OperationalError as e:
    # Parse database-specific error
    if "authentication failed" in str(e):
        raise DatabaseConnectionException("Invalid username or password")
    elif "connection refused" in str(e):
        raise DatabaseConnectionException("Database server is not reachable")
    else:
        raise DatabaseConnectionException(f"Connection failed: {str(e)}")
```

### 2. **Connection Cleanup**
Always close connections in finally blocks:

```python
conn = None
try:
    conn = psycopg2.connect(...)
    # Use connection...
finally:
    if conn:
        conn.close()
```

### 3. **Logging**
Log important operations for debugging:

```python
import logging

logger = logging.getLogger(__name__)

def test_connection(self, request):
    logger.info(f"Testing {self.__class__.__name__} connection to {request.host}")
    # ...
```

### 4. **Type Hints**
Always use type hints for better IDE support:

```python
from app.apis.connection.schemas import DatabaseConnectionRequest, DatabaseConnectionResponse

def test_connection(
    self, 
    request: DatabaseConnectionRequest
) -> DatabaseConnectionResponse:
    pass
```

### 5. **Documentation**
Document all methods with docstrings:

```python
def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
    """
    Test database connection.
    
    Args:
        request: Connection parameters
        
    Returns:
        Connection test result with status and timing
        
    Raises:
        DatabaseConnectionException: If connection fails
    """
    pass
```

---

## 🔗 Related Files

- **Base Class** (`driver_base.py`) - Abstract interface
- **Services** (`../services/connection_manager.py`) - Driver factory and coordinator
- **Schemas** (`../schemas/`) - Request/response models
- **Endpoints** (`../endpoints/`) - Use drivers through ConnectionManager

---

## 📚 Additional Resources

- [Strategy Pattern](https://refactoring.guru/design-patterns/strategy)
- [Python Abstract Base Classes](https://docs.python.org/3/library/abc.html)
- [Database Connection Best Practices](https://docs.sqlalchemy.org/en/14/core/pooling.html)

---

**Last Updated:** December 2, 2025

