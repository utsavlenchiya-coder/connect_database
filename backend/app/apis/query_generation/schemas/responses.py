"""
Response Models for Query Generation API

This module contains all Pydantic response models used in the query generation API endpoints.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from app.apis.query_generation.schemas.enums import NLPProvider, QueryType, ValidationStatus
from app.apis.query_generation.schemas.requests import ModelConfig
from app.core.constants import (
    EXAMPLE_TIMESTAMP_ISO,
    DESC_NLP_PROVIDER_USED,
    DESC_SQL_EXAMPLE_ALL_USERS,
    DESC_SQL_EXAMPLE_COMPLEX,
    ERROR_UNABLE_TO_UNDERSTAND_INPUT,
    ERROR_FAILED_TO_GENERATE_SQL,
    DESC_DATABASE_TYPE,
    DESC_DATABASE_SCHEMA,
    ERROR_SQL_QUERY_CANNOT_BE_EMPTY,
    ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE,
    ERROR_API_KEY_CANNOT_BE_EMPTY,
    ERROR_SCHEMA_MUST_BE_DICT,
    ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY,
    ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY,
    ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY
)
from pydantic import BaseModel, Field, field_validator

# Alias for timestamp example
DESC_TIMESTAMP_EXAMPLE = EXAMPLE_TIMESTAMP_ISO


class NLPQueryResponse(BaseModel):
    """
    Response model for NLP query processing results.
    
    Provides comprehensive information about query processing results.
    """

    success: bool = Field(
        ...,
        description="Whether the query processing was successful"
    )
    query_type: QueryType = Field(
        ...,
        description="Type of query that was processed"
    )
    result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Query processing result"
    )
    sql_query: Optional[str] = Field(
        default=None,
        description="Generated SQL query (for SQL generation)"
    )
    explanation: Optional[str] = Field(
        default=None,
        description="Query explanation (for explanation requests)"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result (for validation requests)"
    )
    analysis_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Analysis result (for analysis requests)"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    processing_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadata about the processing"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if processing failed"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Error code if processing failed"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the processing"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "query_type": "sql_generation",
                "sql_query": DESC_SQL_EXAMPLE_COMPLEX,
                "provider": "gemini",
                "processing_metadata": {
                    "attempts": 1,
                    "used_few_shot": True,
                    "context_size": 1024
                },
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryValidationRequest(BaseModel):
    """
    Request model for SQL query validation.
    """

    sql_query: str = Field(
        ...,
        min_length=1,
        description="SQL query to validate",
        example="SELECT * FROM users WHERE id = 1;"
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for validation"
    )

    @field_validator("sql_query")
    @classmethod
    def validate_sql_query(cls, v):
        """Validate SQL query format.
        
        Args:
            cls (Type[QueryValidationRequest]): The QueryValidationRequest class
            v (str): SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "sql_query": "SELECT * FROM users WHERE id = 1;",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryValidationResponse(BaseModel):
    """
    Response model for SQL query validation results.
    """

    success: bool = Field(
        ...,
        description="Whether the validation was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the query is valid"
    )
    status: ValidationStatus = Field(
        ...,
        description="Validation status"
    )
    issues: List[str] = Field(
        default_factory=list,
        description="List of validation issues"
    )
    suggestions: List[str] = Field(
        default_factory=list,
        description="List of improvement suggestions"
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for the validation"
    )
    validation_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed validation results"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the validation"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "status": "valid",
                "issues": [],
                "suggestions": ["Consider adding LIMIT clause to prevent large result sets"],
                "confidence": 0.95,
                "validation_details": {
                    "syntax_valid": True,
                    "security_valid": True,
                    "schema_compliant": True
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryExplanationRequest(BaseModel):
    """
    Request model for SQL query explanation.
    """

    sql_query: str = Field(
        ...,
        min_length=1,
        description="SQL query to explain",
        example=DESC_SQL_EXAMPLE_COMPLEX
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for explanation"
    )

    @field_validator("sql_query")
    @classmethod
    def validate_sql_query(cls, v):
        """Validate SQL query format.
        
        Args:
            cls (Type[QueryExplanationRequest]): The QueryExplanationRequest class
            v (str): SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "sql_query": DESC_SQL_EXAMPLE_COMPLEX,
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        },
                        "orders": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "user_id": {"data_type": "integer", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryExplanationResponse(BaseModel):
    """
    Response model for SQL query explanation results.
    """

    success: bool = Field(
        ...,
        description="Whether the explanation was successful"
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the query"
    )
    query_components: Dict[str, Any] = Field(
        default_factory=dict,
        description="Analysis of query components"
    )
    complexity_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Query complexity score"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the explanation"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "explanation": "This query retrieves all users who have placed more than 5 orders. It joins the users and orders tables, groups by user ID, and filters for users with more than 5 orders using the HAVING clause.",
                "query_components": {
                    "tables": ["users", "orders"],
                    "operations": ["SELECT", "FROM", "JOIN", "GROUP BY", "HAVING"],
                    "aggregations": ["COUNT"]
                },
                "complexity_score": 0.7,
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class SchemaAnalysisRequest(BaseModel):
    """
    Request model for database schema analysis.
    """

    schema: Dict[str, Any] = Field(
        ...,
        description="Database schema information to analyze"
    )
    database_type: str = Field(
        default="postgresql",
        description="Type of database"
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for analysis"
    )

    @field_validator("schema")
    @classmethod
    def validate_schema(cls, v):
        """Validate schema structure.
        
        Args:
            cls (Type[SchemaAnalysisRequest]): The SchemaAnalysisRequest class
            v (Dict): Schema dictionary to validate
            
        Returns:
            Dict: Validated schema dictionary
            
        Raises:
            ValueError: If schema is not a dict or missing 'tables' key
        """
        if not isinstance(v, dict):
            raise ValueError(ERROR_SCHEMA_MUST_BE_DICT)

        if "tables" not in v:
            raise ValueError(ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY)

        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        },
                        "orders": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "user_id": {"data_type": "integer", "is_nullable": False}
                            }
                        }
                    }
                },
                "database_type": "postgresql",
                "provider": "openai"
            }
        }
    }


class SchemaAnalysisResponse(BaseModel):
    """
    Response model for database schema analysis results.
    """

    success: bool = Field(
        ...,
        description="Whether the analysis was successful"
    )
    analysis_result: Dict[str, Any] = Field(
        ...,
        description="Schema analysis results"
    )
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Identified table relationships"
    )
    data_types: List[str] = Field(
        default_factory=list,
        description="Analysis of data types"
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Analysis of constraints"
    )
    performance_notes: List[str] = Field(
        default_factory=list,
        description="Performance considerations"
    )
    business_logic: List[str] = Field(
        default_factory=list,
        description="Business logic insights"
    )
    common_patterns: List[str] = Field(
        default_factory=list,
        description="Common query patterns"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the analysis"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "analysis_result": {
                    "total_tables": 2,
                    "total_columns": 4,
                    "data_type_distribution": {"integer": 3, "varchar": 1}
                },
                "relationships": [
                    {
                        "from_table": "orders",
                        "from_column": "user_id",
                        "to_table": "users",
                        "to_column": "id",
                        "relationship_type": "foreign_key"
                    }
                ],
                "data_types": ["integer", "varchar"],
                "constraints": ["primary_key", "foreign_key"],
                "performance_notes": ["Consider indexing user_id in orders table"],
                "business_logic": ["Users can have multiple orders"],
                "common_patterns": ["JOIN users and orders tables"],
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryRefinementRequest(BaseModel):
    """
    Request model for SQL query refinement.
    """

    original_sql: str = Field(
        ...,
        min_length=1,
        description="Original SQL query to refine",
        example=DESC_SQL_EXAMPLE_ALL_USERS
    )
    refinement_request: str = Field(
        ...,
        min_length=1,
        description="Request for refinement",
        example="Add a WHERE clause to filter active users only"
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for refinement"
    )

    @field_validator("original_sql")
    @classmethod
    def validate_original_sql(cls, v):
        """Validate original SQL query format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Original SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    @field_validator("refinement_request")
    @classmethod
    def validate_refinement_request(cls, v):
        """Validate refinement request format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Refinement request string to validate
            
        Returns:
            str: Stripped refinement request string if valid
            
        Raises:
            ValueError: If refinement request is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refinement_request": "Add a WHERE clause to filter active users only",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False},
                                "active": {"data_type": "boolean", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryRefinementResponse(BaseModel):
    """
    Response model for SQL query refinement results.
    """

    success: bool = Field(
        ...,
        description="Whether the refinement was successful"
    )
    original_sql: str = Field(
        ...,
        description="Original SQL query"
    )
    refined_sql: str = Field(
        ...,
        description="Refined SQL query"
    )
    refinement_notes: List[str] = Field(
        default_factory=list,
        description="Notes about the refinement"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result for the refined query"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the refinement"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refined_sql": "SELECT * FROM users WHERE active = true;",
                "refinement_notes": ["Added WHERE clause to filter active users"],
                "validation_result": {
                    "valid": True,
                    "issues": [],
                    "suggestions": []
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai)."
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class QueryValidationResponse(BaseModel):
    """
    Response model for SQL query validation results.
    """

    success: bool = Field(
        ...,
        description="Whether the validation was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the query is valid"
    )
    status: ValidationStatus = Field(
        ...,
        description="Validation status"
    )
    issues: List[str] = Field(
        default_factory=list,
        description="List of validation issues"
    )
    suggestions: List[str] = Field(
        default_factory=list,
        description="List of improvement suggestions"
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for the validation"
    )
    validation_details: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed validation results"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the validation"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "status": "valid",
                "issues": [],
                "suggestions": ["Consider adding LIMIT clause to prevent large result sets"],
                "confidence": 0.95,
                "validation_details": {
                    "syntax_valid": True,
                    "security_valid": True,
                    "schema_compliant": True
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryExplanationRequest(BaseModel):
    """
    Request model for SQL query explanation.
    """

    sql_query: str = Field(
        ...,
        min_length=1,
        description="SQL query to explain",
        example=DESC_SQL_EXAMPLE_COMPLEX
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for explanation"
    )

    @field_validator("sql_query")
    @classmethod
    def validate_sql_query(cls, v):
        """Validate SQL query format.
        
        Args:
            cls (Type[QueryExplanationRequest]): The QueryExplanationRequest class
            v (str): SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "sql_query": DESC_SQL_EXAMPLE_COMPLEX,
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        },
                        "orders": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "user_id": {"data_type": "integer", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryExplanationResponse(BaseModel):
    """
    Response model for SQL query explanation results.
    """

    success: bool = Field(
        ...,
        description="Whether the explanation was successful"
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the query"
    )
    query_components: Dict[str, Any] = Field(
        default_factory=dict,
        description="Analysis of query components"
    )
    complexity_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Query complexity score"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the explanation"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "explanation": "This query retrieves all users who have placed more than 5 orders. It joins the users and orders tables, groups by user ID, and filters for users with more than 5 orders using the HAVING clause.",
                "query_components": {
                    "tables": ["users", "orders"],
                    "operations": ["SELECT", "FROM", "JOIN", "GROUP BY", "HAVING"],
                    "aggregations": ["COUNT"]
                },
                "complexity_score": 0.7,
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class SchemaAnalysisRequest(BaseModel):
    """
    Request model for database schema analysis.
    """

    schema: Dict[str, Any] = Field(
        ...,
        description="Database schema information to analyze"
    )
    database_type: str = Field(
        default="postgresql",
        description="Type of database"
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for analysis"
    )

    @field_validator("schema")
    @classmethod
    def validate_schema(cls, v):
        """Validate schema structure.
        
        Args:
            cls (Type[SchemaAnalysisRequest]): The SchemaAnalysisRequest class
            v (Dict): Schema dictionary to validate
            
        Returns:
            Dict: Validated schema dictionary
            
        Raises:
            ValueError: If schema is not a dict or missing 'tables' key
        """
        if not isinstance(v, dict):
            raise ValueError(ERROR_SCHEMA_MUST_BE_DICT)

        if "tables" not in v:
            raise ValueError(ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY)

        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        },
                        "orders": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "user_id": {"data_type": "integer", "is_nullable": False}
                            }
                        }
                    }
                },
                "database_type": "postgresql",
                "provider": "openai"
            }
        }
    }


class SchemaAnalysisResponse(BaseModel):
    """
    Response model for database schema analysis results.
    """

    success: bool = Field(
        ...,
        description="Whether the analysis was successful"
    )
    analysis_result: Dict[str, Any] = Field(
        ...,
        description="Schema analysis results"
    )
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Identified table relationships"
    )
    data_types: List[str] = Field(
        default_factory=list,
        description="Analysis of data types"
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Analysis of constraints"
    )
    performance_notes: List[str] = Field(
        default_factory=list,
        description="Performance considerations"
    )
    business_logic: List[str] = Field(
        default_factory=list,
        description="Business logic insights"
    )
    common_patterns: List[str] = Field(
        default_factory=list,
        description="Common query patterns"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the analysis"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "analysis_result": {
                    "total_tables": 2,
                    "total_columns": 4,
                    "data_type_distribution": {"integer": 3, "varchar": 1}
                },
                "relationships": [
                    {
                        "from_table": "orders",
                        "from_column": "user_id",
                        "to_table": "users",
                        "to_column": "id",
                        "relationship_type": "foreign_key"
                    }
                ],
                "data_types": ["integer", "varchar"],
                "constraints": ["primary_key", "foreign_key"],
                "performance_notes": ["Consider indexing user_id in orders table"],
                "business_logic": ["Users can have multiple orders"],
                "common_patterns": ["JOIN users and orders tables"],
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryRefinementRequest(BaseModel):
    """
    Request model for SQL query refinement.
    """

    original_sql: str = Field(
        ...,
        min_length=1,
        description="Original SQL query to refine",
        example=DESC_SQL_EXAMPLE_ALL_USERS
    )
    refinement_request: str = Field(
        ...,
        min_length=1,
        description="Request for refinement",
        example="Add a WHERE clause to filter active users only"
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for refinement"
    )

    @field_validator("original_sql")
    @classmethod
    def validate_original_sql(cls, v):
        """Validate original SQL query format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Original SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    @field_validator("refinement_request")
    @classmethod
    def validate_refinement_request(cls, v):
        """Validate refinement request format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Refinement request string to validate
            
        Returns:
            str: Stripped refinement request string if valid
            
        Raises:
            ValueError: If refinement request is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refinement_request": "Add a WHERE clause to filter active users only",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False},
                                "active": {"data_type": "boolean", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryRefinementResponse(BaseModel):
    """
    Response model for SQL query refinement results.
    """

    success: bool = Field(
        ...,
        description="Whether the refinement was successful"
    )
    original_sql: str = Field(
        ...,
        description="Original SQL query"
    )
    refined_sql: str = Field(
        ...,
        description="Refined SQL query"
    )
    refinement_notes: List[str] = Field(
        default_factory=list,
        description="Notes about the refinement"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result for the refined query"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the refinement"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refined_sql": "SELECT * FROM users WHERE active = true;",
                "refinement_notes": ["Added WHERE clause to filter active users"],
                "validation_result": {
                    "valid": True,
                    "issues": [],
                    "suggestions": []
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to AI_PROVIDER from .env (legacy, use model_config instead)"
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class QueryExplanationResponse(BaseModel):
    """
    Response model for SQL query explanation results.
    """

    success: bool = Field(
        ...,
        description="Whether the explanation was successful"
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of the query"
    )
    query_components: Dict[str, Any] = Field(
        default_factory=dict,
        description="Analysis of query components"
    )
    complexity_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Query complexity score"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the explanation"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "explanation": "This query retrieves all users who have placed more than 5 orders. It joins the users and orders tables, groups by user ID, and filters for users with more than 5 orders using the HAVING clause.",
                "query_components": {
                    "tables": ["users", "orders"],
                    "operations": ["SELECT", "FROM", "JOIN", "GROUP BY", "HAVING"],
                    "aggregations": ["COUNT"]
                },
                "complexity_score": 0.7,
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class SchemaAnalysisRequest(BaseModel):
    """
    Request model for database schema analysis.
    """

    schema: Dict[str, Any] = Field(
        ...,
        description="Database schema information to analyze"
    )
    database_type: str = Field(
        default="postgresql",
        description="Type of database"
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for analysis"
    )

    @field_validator("schema")
    @classmethod
    def validate_schema(cls, v):
        """Validate schema structure.
        
        Args:
            cls (Type[SchemaAnalysisRequest]): The SchemaAnalysisRequest class
            v (Dict): Schema dictionary to validate
            
        Returns:
            Dict: Validated schema dictionary
            
        Raises:
            ValueError: If schema is not a dict or missing 'tables' key
        """
        if not isinstance(v, dict):
            raise ValueError(ERROR_SCHEMA_MUST_BE_DICT)

        if "tables" not in v:
            raise ValueError(ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY)

        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False}
                            }
                        },
                        "orders": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "user_id": {"data_type": "integer", "is_nullable": False}
                            }
                        }
                    }
                },
                "database_type": "postgresql",
                "provider": "openai"
            }
        }
    }


class SchemaAnalysisResponse(BaseModel):
    """
    Response model for database schema analysis results.
    """

    success: bool = Field(
        ...,
        description="Whether the analysis was successful"
    )
    analysis_result: Dict[str, Any] = Field(
        ...,
        description="Schema analysis results"
    )
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Identified table relationships"
    )
    data_types: List[str] = Field(
        default_factory=list,
        description="Analysis of data types"
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Analysis of constraints"
    )
    performance_notes: List[str] = Field(
        default_factory=list,
        description="Performance considerations"
    )
    business_logic: List[str] = Field(
        default_factory=list,
        description="Business logic insights"
    )
    common_patterns: List[str] = Field(
        default_factory=list,
        description="Common query patterns"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the analysis"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "analysis_result": {
                    "total_tables": 2,
                    "total_columns": 4,
                    "data_type_distribution": {"integer": 3, "varchar": 1}
                },
                "relationships": [
                    {
                        "from_table": "orders",
                        "from_column": "user_id",
                        "to_table": "users",
                        "to_column": "id",
                        "relationship_type": "foreign_key"
                    }
                ],
                "data_types": ["integer", "varchar"],
                "constraints": ["primary_key", "foreign_key"],
                "performance_notes": ["Consider indexing user_id in orders table"],
                "business_logic": ["Users can have multiple orders"],
                "common_patterns": ["JOIN users and orders tables"],
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryRefinementRequest(BaseModel):
    """
    Request model for SQL query refinement.
    """

    original_sql: str = Field(
        ...,
        min_length=1,
        description="Original SQL query to refine",
        example=DESC_SQL_EXAMPLE_ALL_USERS
    )
    refinement_request: str = Field(
        ...,
        min_length=1,
        description="Request for refinement",
        example="Add a WHERE clause to filter active users only"
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for refinement"
    )

    @field_validator("original_sql")
    @classmethod
    def validate_original_sql(cls, v):
        """Validate original SQL query format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Original SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    @field_validator("refinement_request")
    @classmethod
    def validate_refinement_request(cls, v):
        """Validate refinement request format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Refinement request string to validate
            
        Returns:
            str: Stripped refinement request string if valid
            
        Raises:
            ValueError: If refinement request is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refinement_request": "Add a WHERE clause to filter active users only",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False},
                                "active": {"data_type": "boolean", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryRefinementResponse(BaseModel):
    """
    Response model for SQL query refinement results.
    """

    success: bool = Field(
        ...,
        description="Whether the refinement was successful"
    )
    original_sql: str = Field(
        ...,
        description="Original SQL query"
    )
    refined_sql: str = Field(
        ...,
        description="Refined SQL query"
    )
    refinement_notes: List[str] = Field(
        default_factory=list,
        description="Notes about the refinement"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result for the refined query"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the refinement"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refined_sql": "SELECT * FROM users WHERE active = true;",
                "refinement_notes": ["Added WHERE clause to filter active users"],
                "validation_result": {
                    "valid": True,
                    "issues": [],
                    "suggestions": []
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to AI_PROVIDER from .env (legacy, use model_config instead)"
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class SchemaAnalysisResponse(BaseModel):
    """
    Response model for database schema analysis results.
    """

    success: bool = Field(
        ...,
        description="Whether the analysis was successful"
    )
    analysis_result: Dict[str, Any] = Field(
        ...,
        description="Schema analysis results"
    )
    relationships: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Identified table relationships"
    )
    data_types: List[str] = Field(
        default_factory=list,
        description="Analysis of data types"
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Analysis of constraints"
    )
    performance_notes: List[str] = Field(
        default_factory=list,
        description="Performance considerations"
    )
    business_logic: List[str] = Field(
        default_factory=list,
        description="Business logic insights"
    )
    common_patterns: List[str] = Field(
        default_factory=list,
        description="Common query patterns"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the analysis"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "analysis_result": {
                    "total_tables": 2,
                    "total_columns": 4,
                    "data_type_distribution": {"integer": 3, "varchar": 1}
                },
                "relationships": [
                    {
                        "from_table": "orders",
                        "from_column": "user_id",
                        "to_table": "users",
                        "to_column": "id",
                        "relationship_type": "foreign_key"
                    }
                ],
                "data_types": ["integer", "varchar"],
                "constraints": ["primary_key", "foreign_key"],
                "performance_notes": ["Consider indexing user_id in orders table"],
                "business_logic": ["Users can have multiple orders"],
                "common_patterns": ["JOIN users and orders tables"],
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class QueryRefinementRequest(BaseModel):
    """
    Request model for SQL query refinement.
    """

    original_sql: str = Field(
        ...,
        min_length=1,
        description="Original SQL query to refine",
        example=DESC_SQL_EXAMPLE_ALL_USERS
    )
    refinement_request: str = Field(
        ...,
        min_length=1,
        description="Request for refinement",
        example="Add a WHERE clause to filter active users only"
    )
    database_type: str = Field(
        default="postgresql",
        description=DESC_DATABASE_TYPE
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA
    )
    provider: NLPProvider = Field(
        default=NLPProvider.GROQ,
        description="NLP provider to use for refinement"
    )

    @field_validator("original_sql")
    @classmethod
    def validate_original_sql(cls, v):
        """Validate original SQL query format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Original SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY)
        return v.strip()

    @field_validator("refinement_request")
    @classmethod
    def validate_refinement_request(cls, v):
        """Validate refinement request format.
        
        Args:
            cls (Type[QueryRefinementRequest]): The QueryRefinementRequest class
            v (str): Refinement request string to validate
            
        Returns:
            str: Stripped refinement request string if valid
            
        Raises:
            ValueError: If refinement request is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refinement_request": "Add a WHERE clause to filter active users only",
                "database_type": "postgresql",
                "schema": {
                    "tables": {
                        "users": {
                            "columns": {
                                "id": {"data_type": "integer", "is_nullable": False},
                                "name": {"data_type": "varchar", "is_nullable": False},
                                "active": {"data_type": "boolean", "is_nullable": False}
                            }
                        }
                    }
                },
                "provider": "gemini"
            }
        }
    }


class QueryRefinementResponse(BaseModel):
    """
    Response model for SQL query refinement results.
    """

    success: bool = Field(
        ...,
        description="Whether the refinement was successful"
    )
    original_sql: str = Field(
        ...,
        description="Original SQL query"
    )
    refined_sql: str = Field(
        ...,
        description="Refined SQL query"
    )
    refinement_notes: List[str] = Field(
        default_factory=list,
        description="Notes about the refinement"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result for the refined query"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the refinement"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refined_sql": "SELECT * FROM users WHERE active = true;",
                "refinement_notes": ["Added WHERE clause to filter active users"],
                "validation_result": {
                    "valid": True,
                    "issues": [],
                    "suggestions": []
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to AI_PROVIDER from .env (legacy, use model_config instead)"
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class QueryRefinementResponse(BaseModel):
    """
    Response model for SQL query refinement results.
    """

    success: bool = Field(
        ...,
        description="Whether the refinement was successful"
    )
    original_sql: str = Field(
        ...,
        description="Original SQL query"
    )
    refined_sql: str = Field(
        ...,
        description="Refined SQL query"
    )
    refinement_notes: List[str] = Field(
        default_factory=list,
        description="Notes about the refinement"
    )
    validation_result: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Validation result for the refined query"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the refinement"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "original_sql": DESC_SQL_EXAMPLE_ALL_USERS,
                "refined_sql": "SELECT * FROM users WHERE active = true;",
                "refinement_notes": ["Added WHERE clause to filter active users"],
                "validation_result": {
                    "valid": True,
                    "issues": [],
                    "suggestions": []
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to AI_PROVIDER from .env (legacy, use model_config instead)"
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class NLPApiResponse(BaseModel):
    """
    Generic API response model for NLP operations.
    
    Used for consistent API responses across all NLP endpoints.
    """

    success: bool = Field(
        ...,
        description="Whether the request was successful"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        default=None,
        description="Response data if successful"
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if unsuccessful"
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code"
    )
    processing_time_ms: Optional[float] = Field(
        default=None,
        description="Processing time in milliseconds"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "summary": "Successful Query Generation",
                    "description": "A successful natural language to SQL query generation",
                    "value": {
                        "success": True,
                        "message": "Query generated successfully",
                        "data": {
                            "generated_query": "SELECT * FROM students WHERE grade > 85;",
                            "explanation": "This query retrieves all students with grades above 85",
                            "confidence": 0.95,
                            "query_type": "SELECT"
                        },
                        "error": None,
                        "error_code": None,
                        "processing_time_ms": 1250.5,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                },
                {
                    "summary": "Query Generation Error",
                    "description": "A failed natural language to SQL query generation",
                    "value": {
                        "success": False,
                        "message": ERROR_FAILED_TO_GENERATE_SQL,
                        "data": None,
                        "error": ERROR_UNABLE_TO_UNDERSTAND_INPUT,
                        "error_code": "NLP_PROCESSING_ERROR",
                        "processing_time_ms": 500.0,
                        "timestamp": "2024-01-01T12:00:00Z"
                    }
                }
            ]
        }
    }


class GenerateAndExecuteRequest(BaseModel):
    """
    Request model for generating SQL from natural language and executing it.
    
    This unified request combines connection credentials with the NLP question
    to provide a complete flow: connect -> fetch schema -> generate SQL -> execute -> return results.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who registered in the last 30 days"
    )
    limit: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of rows to return"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to AI_PROVIDER from .env (legacy, use model_config instead)"
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided. Temperature fixed at 0.7, max_tokens fixed at 8000."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The GenerateAndExecuteRequest class
            v (str): Question string to validate
            
        Returns:
            str: Stripped question string if valid
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[GenerateAndExecuteRequest]): The class (classmethod parameter).
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                },
                "question": "Show me all users who registered in the last 30 days",
                "limit": 100,
                "provider": "gemini",
                "use_few_shot": True
            }
        }
    }


class ManualExecuteRequest(BaseModel):
    """
    Request model for manually executing SQL queries (INSERT/UPDATE/DELETE).
    
    This request is used when users want to execute queries that were previously
    blocked for safety after reviewing the warnings.
    """

    connection: Dict[str, Any] = Field(
        ...,
        description="Database connection credentials",
        example={
            "database_type": "postgresql",
            "host": "localhost",
            "port": 5432,
            "username": "myuser",
            "password": "mypassword",
            "database": "mydatabase"
        }
    )

    @field_validator("connection")
    @classmethod
    def validate_connection(cls, v):
        """Validate connection structure.
        
        Args:
            cls (Type[ManualExecuteRequest]): The ManualExecuteRequest class
            v (Dict[str, Any]): Connection dictionary to validate
            
        Returns:
            Dict[str, Any]: Validated connection dictionary
            
        Raises:
            ValueError: If required fields are missing
        """
        required_fields = ["database_type", "host", "username", "database"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Connection must contain '{field}' field")
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "connection": {
                    "database_type": "postgresql",
                    "host": "localhost",
                    "port": 5432,
                    "username": "myuser",
                    "password": "mypassword",
                    "database": "mydatabase"
                }
            }
        }
    }


class ModelConfigValidationRequest(BaseModel):
    """
    Request model for validating model configuration (API key and model name).
    
    This endpoint validates API keys and model names without sending any prompts
    or consuming any tokens. Uses POST with empty body to trigger validation.
    """

    provider: str = Field(
        ...,
        description="AI provider (groq, gemini, or openai)",
        example="groq"
    )
    model_name: str = Field(
        ...,
        description="Model name for the selected provider",
        example="meta-llama/llama-4-scout-17b-16e-instruct"
    )
    api_key: str = Field(
        ...,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase. This validator is used for ModelConfigValidationRequest
        to ensure only valid providers can be validated.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): Provider name string to validate.
            
        Returns:
            str: Lowercase provider name if valid.
            
        Raises:
            ValueError: If the provider is not one of the supported providers.
                Error message includes the list of allowed providers.
        """
        allowed_providers = ["groq", "gemini", "openai"]
        if v.lower() not in allowed_providers:
            raise ValueError(f"Provider must be one of: {', '.join(allowed_providers)}")
        return v.lower()

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, v):
        """Validate that the API key is not empty or whitespace-only.
        
        Ensures the API key field contains a non-empty value after stripping
        whitespace. This validator is used for ModelConfigValidationRequest
        to ensure API keys are provided before attempting validation with
        the AI provider APIs.
        
        Args:
            cls (Type[ModelConfigValidationRequest]): The ModelConfigValidationRequest class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class ModelConfigValidationResponse(BaseModel):
    """
    Response model for model configuration validation.
    """

    success: bool = Field(
        ...,
        description="Whether the validation request was successful"
    )
    valid: bool = Field(
        ...,
        description="Whether the API key and model are valid"
    )
    message: str = Field(
        ...,
        description="Human-readable validation message"
    )
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional validation details"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "valid": True,
                "message": "API key and model validated successfully",
                "details": {
                    "provider": "groq",
                    "model_name": "meta-llama/llama-4-scout-17b-16e-instruct",
                    "status_code": 400,
                    "reason": "Valid API key and model exists (missing model field error)"
                }
            }
        }
    }


class QuestionExplanationResponse(BaseModel):
    """
    Response model for question explanation and guidelines for Elasticsearch query generation.
    
    Provides comprehensive analysis of the user's question including:
    - Required fields/columns
    - Allowed operations
    - Field type information
    - Operation-specific guidelines
    - Query generation instructions
    """

    success: bool = Field(
        ...,
        description="Whether the question analysis was successful"
    )
    explanation: str = Field(
        ...,
        description="Human-readable explanation of what the question is asking for"
    )
    required_fields: List[str] = Field(
        default_factory=list,
        description="List of field names that are needed for this query"
    )
    field_types: Dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of field names to their Elasticsearch types (text, keyword, float, etc.)"
    )
    allowed_operations: List[str] = Field(
        default_factory=list,
        description="List of operations that can be performed (SEARCH, INSERT, UPDATE, DELETE, AGGREGATION)"
    )
    operation_type: str = Field(
        ...,
        description="Primary operation type identified from the question"
    )
    guidelines: str = Field(
        ...,
        description="Detailed guidelines for generating the Elasticsearch query based on the question analysis"
    )
    query_structure_hints: Dict[str, Any] = Field(
        default_factory=dict,
        description="Hints about the expected query structure (query type, filters, aggregations, etc.)"
    )
    provider: NLPProvider = Field(
        ...,
        description=DESC_NLP_PROVIDER_USED
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of the analysis"
    )

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "explanation": "The user wants to search for products with price greater than 100",
                "required_fields": ["price"],
                "field_types": {
                    "price": "float"
                },
                "allowed_operations": ["SEARCH"],
                "operation_type": "SEARCH",
                "guidelines": "Use a range query with 'gt' (greater than) for the price field. Since price is a float type, use range query. Return all matching documents.",
                "query_structure_hints": {
                    "query_type": "range",
                    "field": "price",
                    "operator": "gt",
                    "value": 100
                },
                "provider": "gemini",
                "timestamp": DESC_TIMESTAMP_EXAMPLE
            }
        }
    }
