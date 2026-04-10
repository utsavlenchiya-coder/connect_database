# Database Utilities Package

This package provides modular utilities for database operations, replacing the monolithic `utils.py` file (1,235 lines) with focused, maintainable modules.

## Architecture

The utilities are organized by **Single Responsibility Principle (SRP)**:

```
utils/
├── __init__.py              # Backward-compatible exports
├── configuration.py         # Database configuration service (replaces default_params.py)
├── connection_strings.py   # Connection string building
├── validation.py            # SQL validation and safety checks
├── errors.py                # Database error parsing
├── file_handling.py         # SQLite file operations
├── formatting.py            # Query result formatting
├── detection.py             # Database type detection
├── security.py              # Sensitive data masking
└── async_helpers.py         # Async table fetching utilities
```

## Module Responsibilities

### `configuration.py`
- **Purpose**: Unified database configuration service
- **Replaces**: `default_params.py` + `get_database_defaults()` from `utils.py`
- **Features**:
  - Environment variable defaults
  - Static capabilities (ports, features, cloud providers)
  - Type-safe Pydantic models
  - Registry pattern for easy extension

### `connection_strings.py`
- **Purpose**: Build database connection strings
- **Functions**: `build_connection_string()`, credential encoding

### `validation.py`
- **Purpose**: SQL query validation and safety checks
- **Functions**: `validate_sql_query()`, `detect_query_type()`, `sanitize_table_name()`, `extract_tables_from_sql()`, `estimate_query_cost()`

### `errors.py`
- **Purpose**: Parse database-specific errors into user-friendly messages
- **Functions**: `parse_database_error()`

### `file_handling.py`
- **Purpose**: SQLite file upload, validation, and temporary file management
- **Functions**: `validate_sqlite_file()`, `create_temp_sqlite_file()`, `cleanup_temp_file()`, etc.

### `formatting.py`
- **Purpose**: Format query results for API responses
- **Functions**: `format_query_results()`

### `detection.py`
- **Purpose**: Database type detection and connection parameter validation
- **Functions**: `detect_database_from_host()`, `validate_connection_params()`, `get_default_port()`

### `security.py`
- **Purpose**: Security utilities for masking sensitive data
- **Functions**: `mask_sensitive_data()`

### `async_helpers.py`
- **Purpose**: Async utilities for table fetching and request deduplication
- **Functions**: `create_fetch_tables_task()`, `get_existing_task()`

## Usage

### Backward Compatibility

All existing imports continue to work:

```python
from app.apis.connection import utils as conn_utils

# All functions work as before
conn_utils.build_connection_string(request)
conn_utils.validate_sql_query(sql, "postgresql")
conn_utils.create_temp_sqlite_file(content, ".db")
```

### New Recommended Approach

For new code, import from specific modules:

```python
from app.apis.connection.utils.connection_strings import build_connection_string
from app.apis.connection.utils.validation import validate_sql_query
from app.apis.connection.utils.configuration import DatabaseConfigurationService

# Use the new configuration service
config = DatabaseConfigurationService.get_profile(DatabaseType.POSTGRESQL)
```

## Migration from `default_params.py`

**Old approach (deprecated - file removed):**
```python
# This file has been removed and replaced with utils.configuration
from app.apis.connection.utils import get_default_connection_params

params = get_default_connection_params(DatabaseType.POSTGRESQL)
```

**New approach:**
```python
from app.apis.connection.utils.configuration import DatabaseConfigurationService

profile = DatabaseConfigurationService.get_profile(DatabaseType.POSTGRESQL)
# Access defaults: profile.defaults
# Access capabilities: profile.capabilities
```

## Benefits

1. **Maintainability**: Each module has a single, clear responsibility
2. **Testability**: Modules can be tested independently
3. **Extensibility**: Easy to add new database types or utilities
4. **Type Safety**: Pydantic models ensure type correctness
5. **Backward Compatibility**: Existing code continues to work

## Future Improvements

- [ ] Remove private function exports (`_*`) once tests are updated
- [ ] Add more comprehensive type hints
- [ ] Consider extracting `async_helpers.py` into a separate `async/` subpackage
- [ ] Add module-level docstrings with usage examples

