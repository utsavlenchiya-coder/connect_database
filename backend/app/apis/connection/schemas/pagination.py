"""
Pagination Models

This module contains models for pagination parameters and paginated responses.
"""

from typing import Dict, Any, List

from app.apis.connection.schemas.connection import DatabaseConnectionRequest
from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Pagination parameters for table data requests.
    
    Provides pagination support for table data retrieval endpoints. Calculates
    offset from page number and limit for database queries.
    
    Attributes:
        page (int): Page number (1-based). Must be at least 1.
        limit (int): Number of items per page. Must be between 1 and 1000.
    
    Note:
        The offset property is computed automatically from page and limit.
    """

    page: int = Field(
        default=1,
        ge=1,
        description="Page number (1-based)",
        example=1
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of records to return (1-100)",
        example=10
    )

    @property
    def offset(self) -> int:
        """Calculate offset from page number for database queries.
        
        Computes the number of records to skip based on the current page
        number and limit per page. Used for SQL OFFSET clauses.
        
        Returns:
            int: Calculated offset value. For page 1 with limit 10, returns 0.
                For page 2 with limit 10, returns 10, etc.
        """
        return (self.page - 1) * self.limit

    model_config = {
        "json_schema_extra": {
            "example": {
                "page": 1,
                "limit": 10
            }
        }
    }


class TableDataRequest(BaseModel):
    """Request model for fetching table data with pagination.
    
    Combines database connection parameters with table name and pagination
    settings for table data retrieval endpoints.
    
    Attributes:
        request (DatabaseConnectionRequest): Database connection parameters
            including host, port, credentials, and database name.
        table_name (str): Name of the table to fetch data from. Must be a
            non-empty string.
        pagination (PaginationParams): Pagination parameters including page
            number and limit. Defaults to page 1 with limit 10.
    """

    request: DatabaseConnectionRequest = Field(
        ...,
        description="Database connection parameters"
    )
    table_name: str = Field(
        ...,
        min_length=1,
        description="Name of the table to fetch data from",
        example="users"
    )
    pagination: PaginationParams = Field(
        default_factory=PaginationParams,
        description="Pagination parameters"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "request": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "example_user",
                    # Note: Password field is intentionally omitted from example for security reasons.
                    # The password field exists in the schema (default="") but should be provided 
                    # in actual API requests from secure sources (environment variables or secrets management).
                    "database": "mydatabase"
                },
                "table_name": "users",
                "pagination": {
                    "offset": 0,
                    "limit": 10
                }
            }
        }
    }


class PaginatedTableData(BaseModel):
    """Response model for paginated table data.
    
    Provides paginated table data along with pagination metadata for building
    pagination UI components. Includes information about current page, total
    pages, and navigation flags.
    
    Attributes:
        data (List[Dict[str, Any]]): Array of table rows, where each row is
            a dictionary mapping column names to values.
        total_rows (int): Total number of rows in the table (across all pages).
            Must be non-negative.
        page (int): Current page number (1-based). Must be at least 1.
        limit (int): Number of records per page. Must be at least 1.
        total_pages (int): Total number of pages calculated from total_rows
            and limit. Must be non-negative.
        has_next (bool): Whether there is a next page available (page < total_pages).
        has_previous (bool): Whether there is a previous page available (page > 1).
    """

    data: List[Dict[str, Any]] = Field(
        ...,
        description="Array of table rows"
    )
    total_rows: int = Field(
        ...,
        ge=0,
        description="Total number of rows in the table"
    )
    page: int = Field(
        ...,
        ge=1,
        description="Current page number"
    )
    limit: int = Field(
        ...,
        ge=1,
        description="Records per page"
    )
    total_pages: int = Field(
        ...,
        ge=0,
        description="Total number of pages"
    )
    has_next: bool = Field(
        ...,
        description="Whether there is a next page"
    )
    has_previous: bool = Field(
        ...,
        description="Whether there is a previous page"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "data": [
                    {"id": 1, "name": "John", "email": "john@example.com"},
                    {"id": 2, "name": "Jane", "email": "jane@example.com"}
                ],
                "total_rows": 100,
                "page": 1,
                "limit": 10,
                "total_pages": 10,
                "has_next": True,
                "has_previous": False
            }
        }
    }
