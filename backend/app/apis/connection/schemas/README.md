# Schemas Package

**Purpose:** Data validation and request/response models using Pydantic.

This package provides all Pydantic models for database connection requests, responses, and related data structures. All models are validated automatically by FastAPI before reaching business logic.

---

## 📁 Structure

```
schemas/
├── __init__.py          # Re-exports all models for backward compatibility
├── common.py            # Shared enums and generic response models
├── connection.py        # Connection request/response models
├── pagination.py        # Pagination models for table data
└── validation.py        # Validation error models
```

---

## 📋 Module Responsibilities

### `common.py`
**Purpose:** Shared enums and generic response models used across the entire connection API.

**Key Models:**
- `DatabaseType` - Enum of supported database types (PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch)
- `ConnectionStatus` - Enum of connection states (success, failed, connecting, idle)
- `ApiResponse` - Generic API response wrapper
- `HealthCheckResponse` - Health check endpoint response

**When to Use:**
- Import enums when you need to reference database types or connection statuses
- Use `ApiResponse` for consistent API response structure

**Example:**
```python
from app.apis.connection.schemas.common import DatabaseType, ConnectionStatus

if request.database_type == DatabaseType.POSTGRESQL:
    # Handle PostgreSQL
    pass
```

---

### `connection.py`
**Purpose:** All models related to database connection requests, responses, and connection information.

**Key Models:**
- `DatabaseConnectionRequest` - Validates connection parameters (host, port, username, password, etc.)
- `DatabaseConnectionResponse` - Standardized connection test response
- `DatabaseConnectionInfo` - Connection metadata (host, port, SSL status, etc.)
- `ConnectionTestRequest` - Simplified connection test request
- `SQLiteConnectionRequest` - SQLite-specific connection request (file-based)

**When to Use:**
- Use `DatabaseConnectionRequest` when accepting connection parameters from API endpoints
- Use `DatabaseConnectionResponse` when returning connection test results
- Use `SQLiteConnectionRequest` for file-based SQLite connections

**Example:**
```python
from app.apis.connection.schemas.connection import DatabaseConnectionRequest

@router.post("/test")
async def test_connection(request: DatabaseConnectionRequest):
    # Pydantic automatically validates the request
    # Invalid data will return 422 error before reaching this code
    pass
```

---

### `pagination.py`
**Purpose:** Pagination models for table data retrieval endpoints.

**Key Models:**
- `PaginationParams` - Request parameters for pagination (page, page_size)
- `TableDataRequest` - Request model for fetching table data with pagination
- `PaginatedTableData` - Response model with paginated table data

**When to Use:**
- Use when implementing endpoints that return large datasets (e.g., table rows)
- Ensures consistent pagination across all data endpoints

**Example:**
```python
from app.apis.connection.schemas.pagination import PaginationParams

@router.get("/tables/{table_name}/data")
async def get_table_data(
    table_name: str,
    pagination: PaginationParams = Depends()
):
    # pagination.page and pagination.page_size are validated
    pass
```

---

### `validation.py`
**Purpose:** Validation error models for detailed error responses.

**Key Models:**
- `ValidationError` - Container for validation errors
- `ValidationErrorDetail` - Individual validation error with field name and message

**When to Use:**
- Use when you need to return detailed validation errors to clients
- Provides structured error information for form validation

**Example:**
```python
from app.apis.connection.schemas.validation import ValidationError, ValidationErrorDetail

errors = ValidationError(
    errors=[
        ValidationErrorDetail(field="host", message="Host cannot be empty")
    ]
)
```

---

## 🔄 Import Patterns

### Recommended: Import from Package Root
```python
# ✅ Recommended - Clean and explicit
from app.apis.connection.schemas import (
    DatabaseType,
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    PaginationParams
)
```

### Also Valid: Import from Specific Module
```python
# ✅ Also works - More explicit about source
from app.apis.connection.schemas.common import DatabaseType
from app.apis.connection.schemas.connection import DatabaseConnectionRequest
```

### Backward Compatibility
The `__init__.py` file re-exports all models, so both import styles work. The package-level import is preferred for consistency.

---

## ✅ Validation Rules

All Pydantic models automatically validate:
- **Type checking** - Ensures correct data types (str, int, bool, etc.)
- **Required fields** - Fields marked with `...` must be provided
- **Field constraints** - Min/max length, value ranges, regex patterns
- **Custom validators** - Business logic validation (e.g., port ranges, required fields based on database type)

**Example Validation:**
```python
# This will automatically fail validation:
request = DatabaseConnectionRequest(
    database_type="postgresql",
    host="",  # ❌ Empty string - validation error
    port=99999,  # ❌ Port > 65535 - validation error
    username=None  # ❌ Required for PostgreSQL - validation error
)
```

---

## 🎯 Best Practices

1. **Always Use Schemas for API Inputs**
   - Never accept raw dictionaries or `dict` types
   - Let Pydantic handle validation automatically

2. **Reuse Existing Models**
   - Don't create duplicate models - check if one exists first
   - Extend existing models using Pydantic's `model_validate()` if needed

3. **Add Field Descriptions**
   - All fields should have `description` and `example` parameters
   - These appear in auto-generated API documentation (Swagger/ReDoc)

4. **Use Enums for Fixed Values**
   - Database types, status values, etc. should be enums
   - Prevents typos and provides IDE autocomplete

---

## 🔗 Related Files

- **Endpoints** (`../endpoints/`) - Use these schemas as request/response models
- **Services** (`../services/`) - Receive validated schemas from endpoints
- **Drivers** (`../drivers/`) - May use schemas for type hints

---

## 📚 Additional Resources

- [Pydantic Documentation](https://docs.pydantic.dev/)
- [FastAPI Request Models](https://fastapi.tiangolo.com/tutorial/body/)
- [FastAPI Response Models](https://fastapi.tiangolo.com/tutorial/response-model/)

---

**Last Updated:** December 2, 2025

