# Services Package

**Purpose:** Business logic layer that orchestrates database operations and coordinates between drivers and endpoints.

This package contains services that implement business rules, coordinate multiple drivers, and provide high-level operations that endpoints can use.

---

## 📁 Structure

```
services/
├── __init__.py                      # Exports all services
├── connection_manager.py            # Main service - coordinates all database operations
├── interfaces.py                    # Service interfaces (if any)
├── rule_based_query_generator.py     # Query generation service
└── sqlite/                          # SQLite-specific services (specialized)
    ├── operations.py                 # SQLite CRUD operations
    ├── validator.py                  # SQLite query validation
    ├── response_builder.py           # SQLite response formatting
    └── async_wrapper.py              # Async wrapper for SQLite operations
```

---

## 📋 Module Responsibilities

### `connection_manager.py`
**Purpose:** Central coordinator for all database connection operations.

**Key Responsibilities:**
- Factory for database drivers (Strategy Pattern)
- Routes requests to appropriate database service
- Manages service instances
- Provides unified interface for all database types

**Key Class:**
- `ConnectionManager` - Main service class
- `connection_manager` - Singleton instance (use this in endpoints)

**Key Methods:**
- `test_connection()` - Test any database connection
- `get_service()` - Get driver for specific database type

**Example Usage:**
```python
from app.apis.connection.services.connection_manager import connection_manager

# Test any database connection
response = await connection_manager.test_connection(request)

# The manager automatically selects the correct driver
# (PostgreSQL, MySQL, SQLite, etc.) based on request.database_type
```

**Architecture:**
```python
ConnectionManager
    ├── _services: Dict[DatabaseType, BaseDatabaseService]
    │   ├── DatabaseType.POSTGRESQL → PostgreSQLService
    │   ├── DatabaseType.MYSQL → MySQLService
    │   ├── DatabaseType.SQLITE → SQLiteService
    │   └── ...
    │
    └── test_connection(request)
        ├── Validates database type
        ├── Selects appropriate driver
        └── Delegates to driver.test_connection()
```

---

### `rule_based_query_generator.py`
**Purpose:** Generates SQL queries based on natural language rules.

**Key Features:**
- Pattern-based query generation
- YAML configuration for query patterns
- Fallback patterns if config is missing

**When to Use:**
- When generating queries from user input
- When implementing natural language to SQL features

**Note:** This service is used by the query generation API, not directly by connection endpoints.

---

### `sqlite/` Subfolder
**Purpose:** Specialized services for SQLite operations.

**Why Separate?**
SQLite has unique requirements:
- File-based (not network)
- Synchronous operations need async wrapper
- Special validation rules
- Different response formatting needs

**Key Services:**

#### `operations.py` - `SQLiteOperationsService`
**Purpose:** CRUD operations for SQLite databases.

**Key Methods:**
- `execute_select_query()` - Execute SELECT queries
- `execute_insert_query()` - Execute INSERT queries
- `execute_update_query()` - Execute UPDATE queries
- `execute_delete_query()` - Execute DELETE queries

#### `validator.py` - `SQLiteQueryValidator`
**Purpose:** Validates SQL queries against SQLite schema.

**Key Features:**
- Checks if tables exist
- Validates column names
- Detects SQL injection attempts
- Provides helpful error messages

#### `response_builder.py` - `SQLiteResponseBuilder`
**Purpose:** Formats SQLite query results into standardized responses.

**Key Features:**
- Consistent response structure
- Error formatting
- Data type conversion

#### `async_wrapper.py` - `AsyncSQLiteOperations`
**Purpose:** Wraps synchronous SQLite operations in async functions.

**Why Needed:**
- SQLite operations are synchronous (file I/O)
- FastAPI endpoints are async
- Prevents blocking the event loop

**Usage:**
```python
from app.apis.connection.services.sqlite import AsyncSQLiteOperations

async_ops = AsyncSQLiteOperations(operations_service)
result = await async_ops.execute_select_query(...)
```

**Note:** This is a specialized pattern. Other databases don't need this because they use async drivers.

---

### `interfaces.py`
**Purpose:** Service interfaces (if using interface-based design).

**Current Status:** May be empty or contain interface definitions for future use.

---

## 🏗️ Architecture Pattern

### Service Layer Pattern

```
Endpoints (HTTP Layer)
    ↓
Services (Business Logic Layer)
    ↓
Drivers (Database-Specific Layer)
    ↓
Database
```

### Example Request Flow

```
1. HTTP Request → POST /api/v1/connection/test
2. Endpoint (endpoints/testing.py)
   ↓
3. Service (services/connection_manager.py)
   ├── Validates request
   ├── Selects appropriate driver
   └── Delegates to driver
   ↓
4. Driver (drivers/postgresql.py)
   ├── Creates connection
   ├── Tests connection
   └── Returns result
   ↓
5. Service formats response
   ↓
6. Endpoint returns HTTP response
```

---

## 🎯 Service Design Principles

### 1. **Single Responsibility**
Each service should have one clear purpose:
- `ConnectionManager` - Coordinates database connections
- `SQLiteOperationsService` - SQLite CRUD operations
- `RuleBasedQueryGenerator` - Query generation

### 2. **Dependency Injection**
Services should accept dependencies through constructors:

```python
class SQLiteOperationsService:
    def __init__(self, query_generator: RuleBasedQueryGenerator):
        self.query_generator = query_generator
```

### 3. **Stateless Services**
Services should be stateless (no instance variables that change):

```python
# ✅ Good - Stateless
class ConnectionManager:
    def test_connection(self, request):
        # Uses request parameter, doesn't store state
        pass

# ❌ Bad - Stateful
class ConnectionManager:
    def __init__(self):
        self.last_request = None  # Stores state
```

### 4. **Error Handling**
Services should handle errors and return structured responses:

```python
def test_connection(self, request):
    try:
        # Attempt connection
        return success_response
    except DatabaseConnectionException as e:
        # Handle known errors
        return error_response(str(e))
    except Exception as e:
        # Handle unexpected errors
        logger.error(f"Unexpected error: {e}")
        return error_response("Internal error")
```

---

## ✅ Best Practices

### 1. **Use ConnectionManager for All Database Operations**
Don't call drivers directly from endpoints:

```python
# ✅ Good - Use service layer
from app.apis.connection.services.connection_manager import connection_manager

response = await connection_manager.test_connection(request)

# ❌ Bad - Bypass service layer
from app.apis.connection.drivers.postgresql import PostgreSQLService

service = PostgreSQLService()
response = service.test_connection(request)  # Bypasses ConnectionManager
```

### 2. **Keep Services Thin**
Services should coordinate, not implement business logic:

```python
# ✅ Good - Delegates to driver
def test_connection(self, request):
    service = self._services[request.database_type]
    return service.test_connection(request)

# ❌ Bad - Business logic in service
def test_connection(self, request):
    # Don't put database connection code here
    # That belongs in the driver
    pass
```

### 3. **Log Important Operations**
Always log service operations for debugging:

```python
import logging

logger = logging.getLogger(__name__)

def test_connection(self, request):
    logger.info(f"Testing {request.database_type} connection")
    # ...
    logger.info(f"Connection test completed: {response.status}")
```

### 4. **Type Hints**
Use type hints for better IDE support:

```python
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse
)

def test_connection(
    self,
    request: DatabaseConnectionRequest
) -> DatabaseConnectionResponse:
    pass
```

---

## 🔗 Service Dependencies

### Dependency Graph

```
ConnectionManager
    └── Depends on: All drivers (PostgreSQLService, MySQLService, etc.)

SQLiteOperationsService
    └── Depends on: RuleBasedQueryGenerator

SQLiteResponseBuilder
    └── Depends on: SQLiteQueryValidator

AsyncSQLiteOperations
    └── Depends on: SQLiteOperationsService
```

### FastAPI Dependency Injection

Services are provided through `dependencies.py`:

```python
# dependencies.py
def get_connection_manager() -> ConnectionManager:
    return connection_manager  # Singleton instance

# In endpoints
@router.post("/test")
async def test_connection(
    manager: ConnectionManager = Depends(get_connection_manager)
):
    return await manager.test_connection(request)
```

---

## 🧪 Testing Services

### Unit Testing

Mock dependencies when testing services:

```python
from unittest.mock import Mock, patch

def test_connection_manager():
    # Mock driver
    mock_driver = Mock()
    mock_driver.test_connection.return_value = DatabaseConnectionResponse(...)
    
    # Create manager with mocked driver
    manager = ConnectionManager()
    manager._services[DatabaseType.POSTGRESQL] = mock_driver
    
    # Test
    request = DatabaseConnectionRequest(...)
    response = manager.test_connection(request)
    
    assert response.success is True
```

---

## 🔗 Related Files

- **Drivers** (`../drivers/`) - Database-specific implementations
- **Endpoints** (`../endpoints/`) - Use services through dependency injection
- **Dependencies** (`../dependencies.py`) - Dependency injection functions
- **Schemas** (`../schemas/`) - Request/response models

---

## 📚 Additional Resources

- [Service Layer Pattern](https://martinfowler.com/eaaCatalog/serviceLayer.html)
- [Dependency Injection](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [Python Logging](https://docs.python.org/3/library/logging.html)

---

## ⚠️ Note on SQLite Services

The `sqlite/` subfolder is a **specialized pattern** for SQLite. Other databases don't have similar subfolders because:

1. **SQLite is file-based** - Requires special handling
2. **SQLite is synchronous** - Needs async wrapper
3. **SQLite has unique validation** - Different from network databases

**Future Consideration:**
If other databases need similar specialized services, consider:
- Creating similar subfolders for consistency, OR
- Flattening SQLite services into single file

See `CONNECTION_ARCHITECTURE_ANALYSIS.md` for detailed discussion.

---

**Last Updated:** December 2, 2025

