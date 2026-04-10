# Endpoints Package

**Purpose:** FastAPI route handlers for all connection-related API endpoints.

This package contains all HTTP endpoint implementations organized by functionality. Each endpoint file handles a specific domain (testing, tables, schema, data, execution, configuration).

---

## 📁 Structure

```
endpoints/
├── __init__.py          # Exports all routers
├── testing.py           # Connection testing endpoints
├── tables.py            # Table listing and metadata endpoints
├── schema.py            # Schema extraction endpoints
├── data.py              # Table data retrieval endpoints
├── execution.py         # Query execution endpoints
├── defaults.py          # Default configuration endpoints
└── shared.py            # Shared utility functions for endpoints
```

---

## 🎯 Module Responsibilities

### `testing.py`
**Purpose:** Database connection testing and validation.

**Endpoints:**
- `POST /test` - Test a database connection (unified endpoint for all database types)

**Key Features:**
- Handles both file-based (SQLite) and network-based (PostgreSQL, MySQL, etc.) connections
- Supports file uploads for SQLite databases
- Returns connection status, response time, and error details

**Example Request:**
```python
POST /api/v1/connection/test
Content-Type: multipart/form-data

request: {
    "database_type": "postgresql",
    "host": "localhost",
    "port": 5432,
    "username": "user",
    "password": "pass",
    "database": "mydb"
}
```

---

### `tables.py`
**Purpose:** Table listing and metadata retrieval.

**Endpoints:**
- `GET /tables` - List all tables in a database
- `GET /tables/{table_name}` - Get metadata for a specific table

**Key Features:**
- Returns table names, row counts, and basic metadata
- Supports pagination for large databases
- Database-agnostic (works with all supported database types)

---

### `schema.py`
**Purpose:** Database schema extraction and analysis.

**Endpoints:**
- `GET /schema` - Get complete database schema
- `GET /schema/tables` - Get schema for all tables
- `GET /schema/tables/{table_name}` - Get schema for a specific table

**Key Features:**
- Extracts column names, types, constraints, and relationships
- Returns structured JSON schema
- Supports batch schema fetching for performance

---

### `data.py`
**Purpose:** Table data retrieval with pagination.

**Endpoints:**
- `GET /tables/{table_name}/data` - Get paginated table data
- `POST /tables/{table_name}/data` - Get filtered table data

**Key Features:**
- Pagination support (page, page_size)
- Optional filtering and sorting
- Returns data in structured format

---

### `execution.py`
**Purpose:** SQL query execution.

**Endpoints:**
- `POST /execute` - Execute a SQL query
- `POST /execute/batch` - Execute multiple queries

**Key Features:**
- Validates queries before execution
- Returns query results and execution time
- Logs all queries for audit purposes
- Supports read-only and write operations (with proper validation)

---

### `defaults.py`
**Purpose:** Default configuration and connection parameters.

**Endpoints:**
- `GET /defaults` - Get default connection parameters for a database type
- `GET /defaults/{database_type}` - Get defaults for specific database type

**Key Features:**
- Returns default ports, SSL requirements, and connection settings
- Helps frontend forms pre-populate with correct defaults

---

### `shared.py`
**Purpose:** Shared utility functions used across multiple endpoints.

**Key Functions:**
- `parse_connection_request()` - Parse JSON string to `DatabaseConnectionRequest`
- `handle_sqlite_file_upload()` - Process SQLite file uploads

**When to Use:**
- Import these functions when you need shared request parsing logic
- Prevents code duplication across endpoints

**Example:**
```python
from app.apis.connection.endpoints.shared import parse_connection_request

@router.post("/my-endpoint")
async def my_endpoint(request: str = Form(...)):
    conn_request = parse_connection_request(request)
    # Use conn_request...
```

---

## 🏗️ Architecture Pattern

### Request Flow

```
HTTP Request
    ↓
FastAPI Router (endpoints/*.py)
    ↓
Request Validation (Pydantic schemas)
    ↓
Shared Utilities (shared.py) - if needed
    ↓
Service Layer (services/*.py)
    ↓
Driver Layer (drivers/*.py)
    ↓
Database
    ↓
Response (Pydantic schemas)
    ↓
HTTP Response
```

### Dependency Injection

All endpoints use FastAPI's dependency injection system:

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.apis.connection.dependencies import require_read_database

@router.get("/tables")
async def get_tables(
    db: Session = Depends(require_read_database)
):
    # db is automatically injected
    pass
```

---

## 📝 Endpoint Conventions

### 1. **Response Models**
All endpoints should use `DetailedResponse` or specific response models:

```python
from app.core.schemas import DetailedResponse

@router.post("/test", response_model=DetailedResponse)
async def test_connection(...):
    return DetailedResponse(
        success=True,
        message="Connection successful",
        data={...}
    )
```

### 2. **Error Handling**
Use HTTP exceptions for errors:

```python
from fastapi import HTTPException, status

if not connection:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Connection not found"
    )
```

### 3. **Logging**
Always log important operations:

```python
import logging

logger = logging.getLogger(__name__)

@router.post("/test")
async def test_connection(...):
    logger.info(f"Testing connection to {request.host}")
    # ...
```

### 4. **Async/Await**
All endpoints should be async:

```python
# ✅ Good
async def test_connection(...):
    result = await connection_manager.test_connection(request)
    return result

# ❌ Bad
def test_connection(...):  # Blocks event loop
    result = connection_manager.test_connection(request)
    return result
```

---

## 🔗 Router Registration

All routers are registered in `routes.py`:

```python
# routes.py
from app.apis.connection.endpoints import testing_router, tables_router

router = APIRouter()
router.include_router(testing_router, tags=["Connection Testing"])
router.include_router(tables_router, tags=["Tables"])
```

**Router Tags:**
- Tags are used for API documentation grouping
- Each router should have a descriptive tag

---

## ✅ Best Practices

### 1. **Keep Endpoints Thin**
Endpoints should only handle HTTP concerns (request/response, status codes). Business logic belongs in services.

```python
# ✅ Good - Thin endpoint
@router.post("/test")
async def test_connection(request: DatabaseConnectionRequest):
    return await connection_manager.test_connection(request)

# ❌ Bad - Business logic in endpoint
@router.post("/test")
async def test_connection(request: DatabaseConnectionRequest):
    # Don't do database operations here
    # Don't do complex validation here
    # Don't do business logic here
    pass
```

### 2. **Use Type Hints**
Always use type hints for better IDE support and documentation:

```python
from app.apis.connection.schemas import DatabaseConnectionRequest

@router.post("/test")
async def test_connection(
    request: DatabaseConnectionRequest  # ✅ Type hint
) -> DetailedResponse:  # ✅ Return type hint
    pass
```

### 3. **Document Endpoints**
Use docstrings for endpoint documentation (appears in Swagger):

```python
@router.post("/test")
async def test_connection(request: DatabaseConnectionRequest):
    """
    Test a database connection.
    
    This endpoint validates connection parameters and attempts to connect
    to the specified database. Returns connection status and metadata.
    
    Args:
        request: Database connection parameters
        
    Returns:
        DetailedResponse with connection status and information
    """
    pass
```

### 4. **Handle File Uploads Properly**
For SQLite file uploads, always clean up temporary files:

```python
temp_file_path = None
try:
    temp_file_path = await handle_sqlite_file_upload(file)
    # Use temp_file_path...
finally:
    if temp_file_path:
        await cleanup_temp_file(temp_file_path)
```

---

## 🧪 Testing Endpoints

When testing endpoints:

1. **Use TestClient** from FastAPI:
```python
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
response = client.post("/api/v1/connection/test", json={...})
```

2. **Mock Dependencies**:
```python
from unittest.mock import patch

with patch('app.apis.connection.services.connection_manager') as mock:
    mock.test_connection.return_value = {...}
    response = client.post("/api/v1/connection/test", json={...})
```

---

## 🔗 Related Files

- **Schemas** (`../schemas/`) - Request/response models
- **Services** (`../services/`) - Business logic layer
- **Dependencies** (`../dependencies.py`) - Dependency injection functions
- **Routes** (`../routes.py`) - Router aggregation

---

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [FastAPI Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [FastAPI Request Files](https://fastapi.tiangolo.com/tutorial/request-files/)

---

**Last Updated:** December 2, 2025

