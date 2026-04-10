"""
SQLite Database Service

This module provides SQLite-specific database connection functionality
with support for file-based database connections and comprehensive error handling.
"""

import logging
import os
import re
import sqlite3
import time
from typing import Dict, Any, Optional, Tuple

from app.apis.connection.drivers.driver_base import BaseDatabaseService
from app.apis.connection.registry import register_driver
from app.apis.connection.schemas import (
    DatabaseConnectionRequest,
    DatabaseConnectionResponse,
    DatabaseType,
)
from app.core.constants import (
    ERROR_DATABASE_FILE_READ_ERROR,
    ERROR_INVALID_SQLITE_FILE,
    ERROR_FILE_DOES_NOT_EXIST,
    ERROR_PATH_NOT_A_FILE,
    ERROR_FILE_IS_EMPTY,
    ERROR_SQLITE_ERROR,
    ERROR_VALIDATION_ERROR,
    ERROR_DATABASE_FILE_PATH_EMPTY,
    ERROR_DATABASE_FILE_NOT_FOUND,
    ERROR_DATABASE_FILE_NOT_READABLE,
    ERROR_CANNOT_READ_DATABASE_FILE,
    ERROR_DATABASE_LOCKED,
    ERROR_DATABASE_CORRUPTED,
    ERROR_UNEXPECTED_ERROR,
    ERROR_DATABASE_FILE_NOT_FOUND_DETAILED,
    ERROR_DISK_IO_ERROR,
    ERROR_SQLITE_CONNECTION_FAILED,
    ERROR_INVALID_DATABASE_FILE,
    ERROR_FAILED_TO_FETCH_TABLES,
    ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS,
    ERROR_FAILED_TO_FETCH_TABLE_DATA,
    ERROR_FAILED_TO_FETCH_TABLE_SCHEMA,
    ERROR_UNKNOWN_DATABASE_ERROR,
    SUCCESS_CONNECTED_SQLITE,
    ERROR_CLOSING_SQLITE_CONNECTION,
    ERROR_FETCHING_TABLES_SQLITE,
    ERROR_FETCHING_DATA_SQLITE_TABLE,
    ERROR_FETCHING_SCHEMA_SQLITE_TABLE,
    WARNING_FAILED_DETECT_AUTOINCREMENT
)
from app.core.exceptions import DatabaseConnectionException


@register_driver(DatabaseType.SQLITE)
class SQLiteService(BaseDatabaseService):
    """
    SQLite database connection service.
    
    Provides comprehensive SQLite connection testing with support for:
    - File-based SQLite databases
    - In-memory databases
    - Database file validation
    - Connection testing and basic query execution
    - Detailed error reporting
    """

    def __init__(self, default_timeout: int = 5):
        """Initialize SQLite service.
        
        Args:
            default_timeout (int): Default connection timeout in seconds.
                Used when no timeout is specified in connection requests.
                Defaults to 5 seconds.
        """
        super().__init__(default_timeout)
        self.logger = logging.getLogger(__name__)

    def test_connection(self, request: DatabaseConnectionRequest) -> DatabaseConnectionResponse:
        """Test SQLite connection with comprehensive error handling.
        
        Validates the SQLite database file, attempts to connect, and executes
        a simple query to verify the connection works. Handles various SQLite
        errors and provides detailed error messages.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters. The 'host' field should contain the database file path.
            
        Returns:
            DatabaseConnectionResponse: Connection test result containing:
                - success (bool): Whether connection was successful
                - status (ConnectionStatus): Connection status
                - message (str): Human-readable message
                - connection_info (Optional[DatabaseConnectionInfo]): Connection details
                - response_time_ms (Optional[float]): Connection response time
            
        Raises:
            DatabaseConnectionException: If connection fails or database file
                is invalid.
        """
        start_time = time.time()

        try:
            # Validate request
            self._validate_sqlite_request(request)
            self._log_connection_attempt(request)

            # Test connection
            conn = None
            try:
                # For SQLite, the 'host' field contains the database file path
                db_path = request.host

                self.logger.debug(f"Connecting to SQLite database: {db_path}")

                # Attempt connection
                conn = sqlite3.connect(
                    db_path,
                    timeout=request.timeout or self.default_timeout
                )

                # Test connection with simple query
                cursor = conn.cursor()
                cursor.execute("SELECT sqlite_version(), name FROM pragma_database_list LIMIT 1")
                result = cursor.fetchone()
                cursor.close()

                # Log successful connection details
                if result:
                    version, database_name = result
                    self.logger.debug(f"Connected to SQLite {version} on database {database_name}")

                response_time_ms = self._measure_connection_time(start_time)
                message = self._create_success_message(db_path, result)

                self._log_connection_result(True, message, response_time_ms)

                return self._create_success_response(request, message, response_time_ms, False)

            finally:
                # Always close connection
                if conn:
                    try:
                        conn.close()
                    except Exception as e:
                        self.logger.warning(ERROR_CLOSING_SQLITE_CONNECTION.format(error=e))

        except sqlite3.Error as e:
            response_time_ms = self._measure_connection_time(start_time)
            error_info = self._parse_sqlite_error(e, request.host)

            self._log_connection_result(False, error_info["message"], response_time_ms)

            return self._create_error_response(
                error_info["message"],
                error_info["error_code"],
                response_time_ms,
                error_info["details"]
            )

        except Exception as e:
            response_time_ms = self._measure_connection_time(start_time)
            message = ERROR_UNEXPECTED_ERROR.format(error=str(e))

            self._log_connection_result(False, message, response_time_ms)

            return self._create_error_response(
                message,
                "UNEXPECTED_ERROR",
                response_time_ms,
                {"error_type": type(e).__name__, "error_message": str(e)}
            )

    def create_connection_string(self, request: DatabaseConnectionRequest) -> str:
        """Create SQLite connection string.
        
        Generates a SQLite connection string in the format sqlite:///path/to/db.
        For SQLite, the 'host' field contains the database file path.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters. The 'host' field should contain the database file path.
            
        Returns:
            str: SQLite connection string in the format "sqlite:///{file_path}".
        """
        return f"sqlite:///{request.host}"

    def is_serverless_database(self, host: str) -> bool:
        """Check if the SQLite instance is serverless/cloud-based.
        
        For SQLite, this always returns False as SQLite is a file-based
        database that runs locally, not a serverless/cloud service.
        
        Args:
            host (str): Database file path (unused for SQLite, but required
                for interface compatibility).
            
        Returns:
            bool: Always False for SQLite, as it's always file-based.
        """
        return False

    def _validate_sqlite_request(self, request: DatabaseConnectionRequest) -> None:
        """Validate SQLite-specific connection request parameters.
        
        Validates that the database file path exists, is a file (not directory),
        is readable, and has a valid SQLite file header. Performs comprehensive
        file validation before attempting connection.
        
        Args:
            request (DatabaseConnectionRequest): Connection request to validate.
                The 'host' field should contain the database file path.
            
        Returns:
            None: This function validates the request and raises exceptions on failure.
            
        Raises:
            DatabaseConnectionException: If validation fails, with specific
                error codes:
                - INVALID_DATABASE_PATH: If path is empty
                - DATABASE_FILE_NOT_FOUND: If file doesn't exist
                - INVALID_DATABASE_FILE: If path is not a file
                - DATABASE_FILE_NOT_READABLE: If file lacks read permissions
                - DATABASE_FILE_READ_ERROR: If file cannot be read
        """
        # For SQLite, 'host' contains the database file path
        db_path = request.host

        if not db_path.strip():
            raise DatabaseConnectionException(
                ERROR_DATABASE_FILE_PATH_EMPTY,
                "INVALID_DATABASE_PATH",
                {"field": "host", "value": db_path}
            )

        # Check if file exists
        if not os.path.exists(db_path):
            raise DatabaseConnectionException(
                ERROR_DATABASE_FILE_NOT_FOUND.format(path=db_path),
                "DATABASE_FILE_NOT_FOUND",
                {"field": "host", "value": db_path}
            )

        # Check if it's a file (not directory)
        if not os.path.isfile(db_path):
            raise DatabaseConnectionException(
                ERROR_PATH_NOT_A_FILE,
                "INVALID_DATABASE_FILE",
                {"field": "host", "value": db_path}
            )

        # Check file permissions
        if not os.access(db_path, os.R_OK):
            raise DatabaseConnectionException(
                ERROR_DATABASE_FILE_NOT_READABLE.format(path=db_path),
                "DATABASE_FILE_NOT_READABLE",
                {"field": "host", "value": db_path}
            )

        # Check if it's a valid SQLite file by trying to read the header
        try:
            with open(db_path, 'rb') as f:
                header = f.read(16)
                if not header.startswith(b'SQLite format 3\x00'):
                    raise DatabaseConnectionException(
                        f"{ERROR_INVALID_SQLITE_FILE}: {db_path}",
                        ERROR_INVALID_SQLITE_FILE,
                        {"field": "host", "value": db_path}
                    )
        except IOError as e:
            raise DatabaseConnectionException(
                ERROR_CANNOT_READ_DATABASE_FILE.format(path=db_path),
                ERROR_DATABASE_FILE_READ_ERROR,
                {"field": "host", "value": db_path, "error": str(e)}
            )

    def _parse_sqlite_error(self, error: sqlite3.Error, db_path: str) -> Dict[str, Any]:
        """Parse SQLite error and provide meaningful error information.
        
        Analyzes SQLite error messages and categorizes them into specific
        error types with helpful suggestions for resolution.
        
        Args:
            error (sqlite3.Error): SQLite error exception object.
            db_path (str): Database file path where the error occurred.
            
        Returns:
            Dict[str, Any]: Dictionary containing parsed error information:
                - message (str): Human-readable error message
                - error_code (str): Machine-readable error code
                - details (Dict): Additional error details including:
                    - error_type (str): Type of error
                    - database_path (str): Path to the database file
                    - original_error (str): Original error message
        """
        error_str = str(error).lower()

        # Database locked
        if 'database is locked' in error_str:
            return {
                "message": ERROR_DATABASE_LOCKED,
                "error_code": "DATABASE_LOCKED",
                "details": {
                    "error_type": "database_locked",
                    "database_path": db_path,
                    "original_error": str(error)
                }
            }

        # Database corrupted
        if 'database disk image is malformed' in error_str:
            return {
                "message": ERROR_DATABASE_CORRUPTED,
                "error_code": "DATABASE_CORRUPTED",
                "details": {
                    "error_type": "database_corrupted",
                    "database_path": db_path,
                    "original_error": str(error)
                }
            }

        # Permission denied
        if 'permission denied' in error_str or 'access denied' in error_str:
            return {
                "message": "Permission denied - Check file permissions for the database file",
                "error_code": "PERMISSION_DENIED",
                "details": {
                    "error_type": "permission_denied",
                    "database_path": db_path,
                    "original_error": str(error)
                }
            }

        # File not found
        if 'no such file' in error_str or 'file not found' in error_str:
            return {
                "message": ERROR_DATABASE_FILE_NOT_FOUND_DETAILED,
                "error_code": "FILE_NOT_FOUND",
                "details": {
                    "error_type": "file_not_found",
                    "database_path": db_path,
                    "original_error": str(error)
                }
            }

        # Disk full
        if 'disk i/o error' in error_str or 'disk full' in error_str:
            return {
                "message": ERROR_DISK_IO_ERROR,
                "error_code": "DISK_IO_ERROR",
                "details": {
                    "error_type": "disk_io_error",
                    "database_path": db_path,
                    "original_error": str(error)
                }
            }

        # Generic SQLite error
        return {
            "message": ERROR_SQLITE_CONNECTION_FAILED.format(error=str(error)),
            "error_code": "SQLITE_ERROR",
            "details": {
                "error_type": "sqlite_error",
                "database_path": db_path,
                "original_error": str(error)
            }
        }

    def _create_success_message(self, db_path: str, connection_result: Optional[tuple]) -> str:
        """Create a success message based on connection details.
        
        Generates a human-readable success message for SQLite connection
        attempts, including the database file path.
        
        Args:
            db_path (str): Database file path that was successfully connected to.
            connection_result (Optional[tuple]): Result from test query, typically
                containing SQLite version and database name. Unused but kept for
                interface compatibility.
            
        Returns:
            str: Success message formatted with the database file path.
        """
        return SUCCESS_CONNECTED_SQLITE.format(db_path=db_path)

    def validate_database_file(self, file_path: str) -> Dict[str, Any]:
        """Validate a SQLite database file.
        
        Performs comprehensive validation of a SQLite database file including:
        - File existence check
        - File type verification (not a directory)
        - File size check (not empty)
        - SQLite header validation
        - Connection test and basic metadata retrieval
        
        Args:
            file_path (str): Path to the database file to validate.
            
        Returns:
            Dict[str, Any]: Dictionary containing validation results:
                - valid (bool): True if file is valid, False otherwise
                - error (str, optional): Error message if validation failed
                - error_code (str, optional): Error code if validation failed
                - version (str, optional): SQLite version if valid
                - database_name (str, optional): Database name if valid
                - table_count (int, optional): Number of tables if valid
                - file_size (int, optional): File size in bytes if valid
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return {
                    "valid": False,
                    "error": ERROR_FILE_DOES_NOT_EXIST,
                    "error_code": "FILE_NOT_FOUND"
                }

            # Check if it's a file
            if not os.path.isfile(file_path):
                return {
                    "valid": False,
                    "error": ERROR_PATH_NOT_A_FILE,
                    "error_code": "NOT_A_FILE"
                }

            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return {
                    "valid": False,
                    "error": ERROR_FILE_IS_EMPTY,
                    "error_code": "EMPTY_FILE"
                }

            # Check if it's a valid SQLite file
            with open(file_path, 'rb') as f:
                header = f.read(16)
                if not header.startswith(b'SQLite format 3\x00'):
                    return {
                        "valid": False,
                        "error": ERROR_INVALID_SQLITE_FILE,
                        "error_code": "INVALID_SQLITE_FILE"
                    }

            # Try to connect and get basic info
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()

            # Get version and database info
            cursor.execute("SELECT sqlite_version()")
            version = cursor.fetchone()[0]

            cursor.execute("SELECT name FROM pragma_database_list LIMIT 1")
            db_name = cursor.fetchone()
            db_name = db_name[0] if db_name else "main"

            # Get table count
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
            table_count = cursor.fetchone()[0]

            cursor.close()
            conn.close()

            return {
                "valid": True,
                "version": version,
                "database_name": db_name,
                "table_count": table_count,
                "file_size": file_size
            }

        except sqlite3.Error as e:
            return {
                "valid": False,
                "error": f"{ERROR_SQLITE_ERROR}: {str(e)}",
                "error_code": "SQLITE_ERROR"
            }
        except Exception as e:
            return {
                "valid": False,
                "error": f"{ERROR_VALIDATION_ERROR}: {str(e)}",
                "error_code": "VALIDATION_ERROR"
            }

    def get_tables(self, request: DatabaseConnectionRequest) -> list:
        """Get list of tables from SQLite database.
        
        Retrieves all user tables from the SQLite database, excluding system
        tables (sqlite_*). For each table, includes metadata such as row count
        and estimated size.
        
        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters. The 'host' field should contain the database file path.
            
        Returns:
            list: List of table dictionaries, each containing:
                - name (str): Table name
                - type (str): Table type (typically "table")
                - estimated_rows (int): Number of rows in the table
                - size (str): Estimated table size
                - icon (str): Icon identifier for UI display
            
        Raises:
            DatabaseConnectionException: If connection fails, database file is
                invalid, or query execution fails.
        """
        try:
            # For SQLite, the host field contains the file path
            db_path = request.host

            # Validate file path
            validation_result = self.validate_database_file(db_path)
            if not validation_result.get("valid", False):
                raise DatabaseConnectionException(
                    message=ERROR_INVALID_DATABASE_FILE.format(
                        error=validation_result.get('error', ERROR_UNKNOWN_DATABASE_ERROR)),
                    error_code="INVALID_DATABASE_FILE",
                    details=validation_result
                )

            # Connect to database
            conn = sqlite3.connect(db_path)

            try:
                cursor = conn.cursor()

                # Query to get all tables with row counts
                query = """
                SELECT 
                    name,
                    type,
                    (SELECT COUNT(*) FROM sqlite_master sm2 WHERE sm2.name = sm.name AND sm2.type = 'table') as is_table
                FROM sqlite_master sm
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
                ORDER BY name;
                """

                cursor.execute(query)
                results = cursor.fetchall()

                # Format results and get row counts
                tables = []
                for row in results:
                    table_name, table_type, _ = row

                    # Get row count for this table
                    try:
                        cursor.execute(f"SELECT COUNT(*) FROM `{table_name}`")
                        row_count = cursor.fetchone()[0]
                    except Exception:
                        row_count = 0

                    # Get table size (approximate)
                    try:
                        cursor.execute(f"PRAGMA table_info(`{table_name}`)")
                        columns = cursor.fetchall()
                        estimated_size = len(columns) * 100  # Rough estimate
                    except Exception:
                        estimated_size = 0

                    tables.append({
                        "name": table_name,
                        "type": table_type,
                        "estimated_rows": row_count,
                        "size": f"{estimated_size} bytes" if estimated_size > 0 else "0 bytes",
                        "icon": "table"  # Default icon
                    })

                cursor.close()
                return tables

            finally:
                conn.close()

        except Exception as e:
            self.logger.error(ERROR_FETCHING_TABLES_SQLITE.format(error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLES.format(error=str(e)),
                error_code="TABLE_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e)}
            )

    def get_table_data(self, request: DatabaseConnectionRequest, table_name: str, limit: int = 10, offset: int = 0) -> \
    Tuple[list, int]:
        """Get actual data from a specific SQLite table with pagination support.

        Retrieves paginated data from a SQLite table, including column information
        and total row count. Converts all values to strings for JSON serialization,
        handling None values as empty strings.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters. The 'host' field should contain the database file path.
            table_name (str): Name of the table to fetch data from.
            limit (int): Maximum number of rows to return. Defaults to 10.
            offset (int): Number of rows to skip for pagination. Defaults to 0.

        Returns:
            Tuple[list, int]: Tuple containing:
                - list: List of row dictionaries, each mapping column names to values
                - int: Total number of rows in the table

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails.
        """
        try:
            db_path = request.host
            validation_result = self.validate_database_file(db_path)
            if not validation_result.get("valid", False):
                raise DatabaseConnectionException(
                    message=ERROR_INVALID_DATABASE_FILE.format(
                        error=validation_result.get('error', ERROR_UNKNOWN_DATABASE_ERROR)),
                    error_code="INVALID_DATABASE_FILE",
                    details=validation_result
                )
            conn = sqlite3.connect(db_path)

            try:
                cursor = conn.cursor()

                # First, get column information
                column_query = f"PRAGMA table_info(`{table_name}`);"
                cursor.execute(column_query)
                columns = cursor.fetchall()

                if not columns:
                    raise DatabaseConnectionException(
                        message=ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS.format(table_name=table_name),
                        error_code="TABLE_NOT_FOUND",
                        details={"table_name": table_name}
                    )

                # Get column names
                column_names = [col[1] for col in columns]  # col[1] is the column name

                # Get total count first
                count_query = f"SELECT COUNT(*) FROM `{table_name}`;"
                cursor.execute(count_query)
                total_count = cursor.fetchone()[0]

                # Fetch data with pagination
                data_query = f"SELECT * FROM `{table_name}` LIMIT ? OFFSET ?;"
                cursor.execute(data_query, (limit, offset))
                rows = cursor.fetchall()

                # Convert rows to dictionaries
                table_data = []
                for row in rows:
                    row_dict = {}
                    for i, value in enumerate(row):
                        column_name = column_names[i]
                        # Convert None to empty string for JSON serialization
                        row_dict[column_name] = str(value) if value is not None else ""
                    table_data.append(row_dict)

                cursor.close()
                return table_data, total_count

            finally:
                conn.close()

        except Exception as e:
            self.logger.error(ERROR_FETCHING_DATA_SQLITE_TABLE.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_DATA.format(table_name=table_name, error=str(e)),
                error_code="TABLE_DATA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "table_name": table_name}
            )

    def get_table_schema(self, request: DatabaseConnectionRequest, table_name: str) -> list:
        """Get table schema information including column details for SQLite.

        Retrieves comprehensive schema information for a SQLite table including
        column names, data types, nullability, default values, primary keys,
        foreign keys, and auto-increment detection.

        Args:
            request (DatabaseConnectionRequest): Database connection request
                parameters. The 'host' field should contain the database file path.
            table_name (str): Name of the table to fetch schema from.

        Returns:
            list: List of column schema dictionaries, each containing:
                - column_name (str): Name of the column
                - data_type (str): SQLite data type
                - is_nullable (bool): Whether column allows NULL values
                - column_default (str): Default value or "AUTOINCREMENT" for
                    auto-increment columns
                - ordinal_position (int): Column position (1-based)
                - column_key (str): "PK" for primary key, "FK" for foreign key,
                    empty string otherwise

        Raises:
            DatabaseConnectionException: If connection fails, table doesn't exist,
                or query execution fails.
        """
        try:
            db_path = request.host
            validation_result = self.validate_database_file(db_path)
            if not validation_result.get("valid", False):
                raise DatabaseConnectionException(
                    message=ERROR_INVALID_DATABASE_FILE.format(
                        error=validation_result.get('error', ERROR_UNKNOWN_DATABASE_ERROR)),
                    error_code="INVALID_DATABASE_FILE",
                    details=validation_result
                )
            conn = sqlite3.connect(db_path)

            try:
                cursor = conn.cursor()

                # Get table schema using PRAGMA table_info
                cursor.execute(f"PRAGMA table_info(`{table_name}`);")
                columns = cursor.fetchall()

                if not columns:
                    raise DatabaseConnectionException(
                        message=ERROR_TABLE_NOT_FOUND_OR_NO_COLUMNS.format(table_name=table_name),
                        error_code="TABLE_NOT_FOUND",
                        details={"table_name": table_name}
                    )

                # Get foreign key information (table, from, to, etc.)
                cursor.execute(f"PRAGMA foreign_key_list(`{table_name}`);")
                foreign_keys = cursor.fetchall()

                # Map FK columns to their metadata so we can surface relationships
                # fk tuple format: (id, seq, table, from, to, on_update, on_delete, match)
                fk_metadata = {
                    fk[3]: {
                        "referenced_table": fk[2],
                        "referenced_column": fk[4]
                    }
                    for fk in foreign_keys
                }

                # Check for AUTOINCREMENT keyword in CREATE TABLE DDL
                autoincrement_columns = self._detect_autoincrement_columns(
                    cursor, table_name
                )

                # Convert to list of dictionaries
                schema_data = []
                for col in columns:
                    # col format: (cid, name, type, notnull, dflt_value, pk)
                    col_name = col[1]
                    col_type = col[2]
                    is_pk = col[5] == 1
                    dflt_value = col[4]

                    # Detect auto-increment behavior
                    column_default = ""
                    if dflt_value is not None:
                        column_default = str(dflt_value)
                    elif self._is_autoincrement(
                            col_name, col_type, is_pk, autoincrement_columns
                    ):
                        # Mark as auto-increment so INSERT validator skips it
                        column_default = "AUTOINCREMENT"

                    column_info = {
                        "column_name": col_name,
                        "data_type": col_type,
                        "is_nullable": col[3] == 0,
                        # 0 means nullable in SQLite (notnull=0), 1 means NOT NULL (notnull=1)
                        "column_default": column_default,
                        "ordinal_position": col[0] + 1,  # cid is 0-based, we want 1-based
                        "column_key": "PK" if is_pk else ("FK" if col_name in fk_metadata else "")
                    }

                    # Add FK relationship metadata when present so safety analysis
                    # can correctly identify parent/child tables.
                    if col_name in fk_metadata:
                        column_info["referenced_table"] = fk_metadata[col_name]["referenced_table"]
                        column_info["referenced_column"] = fk_metadata[col_name]["referenced_column"]

                    schema_data.append(column_info)

                cursor.close()
                return schema_data

            finally:
                conn.close()

        except Exception as e:
            self.logger.error(ERROR_FETCHING_SCHEMA_SQLITE_TABLE.format(table_name=table_name, error=str(e)))
            raise DatabaseConnectionException(
                message=ERROR_FAILED_TO_FETCH_TABLE_SCHEMA.format(table_name=table_name, error=str(e)),
                error_code="TABLE_SCHEMA_FETCH_ERROR",
                details={"error_type": type(e).__name__, "error_message": str(e), "table_name": table_name}
            )

    def _is_autoincrement(
            self, col_name: str, col_type: str, is_pk: bool,
            autoincrement_columns: set
    ) -> bool:
        """Detect if a column is auto-increment in SQLite.
        
        SQLite has two auto-increment behaviors:
        1. INTEGER PRIMARY KEY - implicit ROWID alias (auto-increments)
        2. INTEGER PRIMARY KEY AUTOINCREMENT - explicit keyword
        
        Args:
            col_name (str): Column name to check.
            col_type (str): Column data type. Must be exactly "INTEGER"
                (case-insensitive) for implicit auto-increment.
            is_pk (bool): Whether the column is a primary key.
            autoincrement_columns (set): Set of column names that have the
                explicit AUTOINCREMENT keyword in the CREATE TABLE statement.
            
        Returns:
            bool: True if column auto-increments (either explicitly or implicitly),
                False otherwise.
        """
        # Explicit AUTOINCREMENT keyword in CREATE TABLE
        if col_name in autoincrement_columns:
            return True

        # INTEGER PRIMARY KEY - implicit ROWID auto-increment
        # Must be exactly "INTEGER" (case-insensitive), not INT, BIGINT, etc.
        if is_pk and col_type.upper() == "INTEGER":
            return True

        return False

    def _detect_autoincrement_columns(
            self, cursor, table_name: str
    ) -> set:
        """Detect columns with explicit AUTOINCREMENT keyword.
        
        Queries sqlite_master to get the CREATE TABLE DDL statement and uses
        regex pattern matching to find columns with the explicit AUTOINCREMENT
        keyword. This complements the implicit auto-increment detection for
        INTEGER PRIMARY KEY columns.
        
        Args:
            cursor (Any): SQLite database cursor for executing queries.
            table_name (str): Name of the table to check for AUTOINCREMENT
                columns.
            
        Returns:
            set: Set of column names (lowercase) that have the AUTOINCREMENT
                keyword in their definition. Returns empty set if no AUTOINCREMENT
                columns found or if DDL cannot be retrieved.
        """
        try:
            cursor.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' "
                "AND name=?;",
                (table_name,)
            )
            result = cursor.fetchone()

            if not result or not result[0]:
                return set()

            create_sql = result[0].upper()
            autoincrement_cols = set()

            # Simple pattern: column_name ... AUTOINCREMENT
            # This handles most cases, not perfect for complex DDL
            pattern = r'(\w+)\s+[^,\)]*\bAUTOINCREMENT\b'
            matches = re.findall(pattern, create_sql, re.IGNORECASE)

            for match in matches:
                autoincrement_cols.add(match.lower())

            return autoincrement_cols

        except Exception as e:
            self.logger.warning(
                WARNING_FAILED_DETECT_AUTOINCREMENT.format(error=e)
            )
            return set()
