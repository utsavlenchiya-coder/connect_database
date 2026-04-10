"""
Request Models for Query Generation API

This module contains all Pydantic request models used in the query generation API endpoints.
"""

from typing import Optional, Dict, Any

from app.apis.query_generation.schemas.enums import NLPProvider, QueryType
from app.core.constants import (
    DESC_DATABASE_SCHEMA,
    DESC_DATABASE_TYPE,
    DESC_SQL_EXAMPLE_ALL_USERS,
    ERROR_API_KEY_CANNOT_BE_EMPTY,
    ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE,
    ERROR_SCHEMA_MUST_BE_DICT,
    ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY,
    ERROR_SCHEMA_TABLES_MUST_BE_DICT,
    ERROR_SQL_QUERY_CANNOT_BE_EMPTY,
    ERROR_ORIGINAL_SQL_QUERY_CANNOT_BE_EMPTY,
    ERROR_REFINEMENT_REQUEST_CANNOT_BE_EMPTY,
)
from pydantic import BaseModel, Field, field_validator


class ModelConfig(BaseModel):
    """
    Model configuration for AI providers.
    
    Used to override .env settings with form-based configuration.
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
    api_key: Optional[str] = Field(
        default=None,
        min_length=10,
        description="API key for the selected provider",
        example="your-api-key-here"
    )
    
    model_config = {
        "protected_namespaces": ()
    }

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        """Validate that the provider is one of the supported AI providers.
        
        Ensures the provider string matches one of the allowed values: groq,
        gemini, or openai. The validation is case-insensitive and converts
        the value to lowercase.
        
        Args:
            cls (Type[ModelConfig]): The ModelConfig class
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
        whitespace. This is a basic validation to catch empty or invalid
        API key inputs before attempting to use them with AI provider APIs.
        
        Args:
            cls (Type[ModelConfig]): The ModelConfig class
            v (str): API key string to validate.
            
        Returns:
            str: Stripped API key string if valid.
            
        Raises:
            ValueError: If the API key is empty or contains only whitespace.
                Error message uses ERROR_API_KEY_CANNOT_BE_EMPTY constant.
        """
        if v is None:
            return None
        if not v or not v.strip():
            raise ValueError(ERROR_API_KEY_CANNOT_BE_EMPTY)
        return v.strip()


class NLPQueryRequest(BaseModel):
    """
    Request model for NLP query processing.
    
    Validates all required fields for natural language query processing.
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to process",
        example="Show me all users who have placed more than 5 orders"
    )
    database_type: str = Field(
        default="postgresql",
        description="Type of database (postgresql, mysql, sqlite, neo4j)",
        example="postgresql"
    )
    schema: Dict[str, Any] = Field(
        ...,
        description=DESC_DATABASE_SCHEMA,
        example={
            "tables": {
                "users": {
                    "columns": {
                        "id": {"data_type": "integer", "is_nullable": False},
                        "name": {"data_type": "varchar", "is_nullable": False}
                    }
                }
            }
        }
    )
    query_type: QueryType = Field(
        default=QueryType.SQL_GENERATION,
        description="Type of query processing to perform"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use. Defaults to 'groq' if not specified."
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings and provider field if provided."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples"
    )
    max_retries: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of retry attempts"
    )
    context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional context for the query"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """Validate question format.
        
        Args:
            cls (Type[NLPQueryRequest]): The NLPQueryRequest class
            v (str): Question value to validate
            
        Returns:
            str: Validated and stripped question string
            
        Raises:
            ValueError: If question is empty or whitespace only
        """
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("database_type")
    @classmethod
    def validate_database_type(cls, v):
        """Validate database type.
        
        Args:
            cls (Type[NLPQueryRequest]): The NLPQueryRequest class
            v (str): Database type value to validate
            
        Returns:
            str: Validated and lowercased database type
            
        Raises:
            ValueError: If database type is not one of the allowed types
        """
        allowed_types = ["postgresql", "mysql", "sqlite", "neo4j"]
        if v.lower() not in allowed_types:
            raise ValueError(f"Database type must be one of: {', '.join(allowed_types)}")
        return v.lower()

    @field_validator("schema")
    @classmethod
    def validate_schema(cls, v):
        """Validate schema structure.
        
        Args:
            cls (Type[NLPQueryRequest]): The NLPQueryRequest class
            v (Dict): Schema dictionary to validate
            
        Returns:
            Dict: Validated schema dictionary
            
        Raises:
            ValueError: If schema is not a dict, missing 'tables' key, or 'tables' is not a dict
        """
        if not isinstance(v, dict):
            raise ValueError(ERROR_SCHEMA_MUST_BE_DICT)

        if "tables" not in v:
            raise ValueError(ERROR_SCHEMA_MUST_CONTAIN_TABLES_KEY)

        if not isinstance(v["tables"], dict):
            raise ValueError(ERROR_SCHEMA_TABLES_MUST_BE_DICT)

        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "question": "Show me all users who have placed more than 5 orders",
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
                "query_type": "sql_generation",
                "provider": "gemini",
                "use_few_shot": True,
                "max_retries": 3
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


class QueryExplanationRequest(BaseModel):
    """
    Request model for SQL query explanation.
    """

    sql_query: str = Field(
        ...,
        min_length=1,
        description="SQL query to explain",
        example="SELECT u.name, COUNT(o.id) FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id HAVING COUNT(o.id) > 5;"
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
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key)."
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
                "sql_query": "SELECT u.name, COUNT(o.id) FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.id HAVING COUNT(o.id) > 5;",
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
        description="NLP provider to use for SQL generation (groq, gemini, or openai). Defaults to 'groq' if not specified."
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


class GenerateQueryRequest(BaseModel):
    """
    Request model for generating SQL from natural language (Token Authenticated).
    
    This request relies on the Bearer Token for connection credentials.
    """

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
    database: Optional[str] = Field(
        default=None,
        description="Database name or Elasticsearch index to override connection default",
        example="my_other_index"
    )
    provider: NLPProvider = Field(
        default_factory=NLPProvider.from_settings,
        description="NLP provider to use for SQL generation (groq, gemini, or openai)."
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key)."
    )
    use_few_shot: bool = Field(
        default=True,
        description="Whether to use few-shot examples for better SQL generation"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        if not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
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


class ManualExecuteQueryRequest(BaseModel):
    """
    Request model for manually executing SQL queries (Token Authenticated).
    
    Connection details are provided via JWT token in Authorization header.
    SQL query is provided in the request body for security and to avoid URL length limits.
    """

    sql_query: str = Field(
        ...,
        min_length=1,
        description="SQL query to execute (INSERT, UPDATE, or DELETE)",
        example="INSERT INTO users (name, email) VALUES ('John Doe', 'john@example.com')"
    )

    @field_validator("sql_query")
    @classmethod
    def validate_sql_query(cls, v):
        """Validate SQL query is not empty.
        
        Args:
            cls: The ManualExecuteQueryRequest class
            v: SQL query string to validate
            
        Returns:
            str: Validated and stripped SQL query string
            
        Raises:
            ValueError: If SQL query is empty or contains only whitespace
        """
        if not v or not v.strip():
            raise ValueError("SQL query cannot be empty")
        return v.strip()

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "sql_query": "INSERT INTO users (name, email) VALUES ('John Doe', 'john@example.com')"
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


class QuestionExplanationRequest(BaseModel):
    """
    Request model for explaining a question and identifying required columns/operations for Elasticsearch.
    
    This endpoint analyzes the user's question and provides guidelines on:
    - What columns/fields are needed
    - What operations can be performed
    - Field type information
    - Operation-specific rules
    """

    question: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Natural language question to analyze",
        example="Show me all products with price greater than 100"
    )
    database_type: str = Field(
        default="elasticsearch",
        description="Type of database (should be 'elasticsearch' for this endpoint)",
        example="elasticsearch"
    )
    schema: Dict[str, Any] = Field(
        ...,
        description="Elasticsearch index schema information",
        example={
            "index_name": "products",
            "fields": {
                "name": {"type": "text"},
                "price": {"type": "float"},
                "status": {"type": "keyword"}
            }
        }
    )
    ai_model_config: Optional[ModelConfig] = Field(
        default=None,
        alias="model_config",
        description="Model configuration (provider, model_name, api_key). Overrides .env settings if provided."
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v):
        """
        Validate question format.
        
        Args:
            cls (Type[QuestionExplanationRequest]): The QuestionExplanationRequest class
            v (str): Question string to validate
            
        Returns:
            str: Validated and stripped question string
            
        Raises:
            ValueError: If question is empty or contains only whitespace
        """
        if not v or not v.strip():
            raise ValueError(ERROR_QUESTION_CANNOT_BE_EMPTY_OR_WHITESPACE)
        return v.strip()

    @field_validator("database_type")
    @classmethod
    def validate_database_type(cls, v):
        """
        Validate database type is elasticsearch.
        
        Args:
            cls (Type[QuestionExplanationRequest]): The QuestionExplanationRequest class
            v (str): Database type string to validate
            
        Returns:
            str: Lowercased database type
            
        Raises:
            ValueError: If database type is not elasticsearch
        """
        v_lower = v.lower().strip()
        if v_lower != "elasticsearch":
            raise ValueError("This endpoint only supports 'elasticsearch' database type")
        return v_lower

    @field_validator("schema")
    @classmethod
    def validate_schema(cls, v):
        """Validate schema structure.
        
        Args:
            cls (Type[QuestionExplanationRequest]): The QuestionExplanationRequest class
            v (Dict): Schema dictionary to validate
            
        Returns:
            Dict: Validated schema dictionary
            
        Raises:
            ValueError: If schema is not a dict or missing required keys
        """
        if not isinstance(v, dict):
            raise ValueError(ERROR_SCHEMA_MUST_BE_DICT)
        return v

    model_config = {
        "use_enum_values": True,
        "json_schema_extra": {
            "example": {
                "question": "Show me all products with price greater than 100",
                "database_type": "elasticsearch",
                "schema": {
                    "index_name": "products",
                    "fields": {
                        "name": {"type": "text"},
                        "price": {"type": "float"},
                        "status": {"type": "keyword"}
                    }
                },
                "model_config": {
                    "provider": "gemini",
                    "model_name": "gemini-pro",
                    "api_key": "your-api-key"
                }
            }
        }
    }
