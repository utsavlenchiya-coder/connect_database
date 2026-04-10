# Connect Database Project Features Document

## Overview

`connect_database` is a full-stack database access platform that lets users:

- authenticate into the application,
- connect to multiple database engines,
- inspect schema and table data,
- configure an AI model provider,
- generate queries from natural language,
- execute approved queries safely,
- review relationship explanations and query history from the UI.

The project combines a `FastAPI` backend with a `Next.js` frontend and is organized around four main capability areas:

1. Authentication
2. Database connection management
3. AI-powered query generation and analysis
4. Query execution

## Primary User Flow

The implemented frontend experience follows this sequence:

1. User signs in or registers on `/login`
2. User connects a database using the connection form
3. User configures an AI provider on `/model-config`
4. User lands on `/dashboard` for browsing and querying
5. User can also use `/query-generator` for direct natural-language-to-query workflows

## Core Features

### 1. User Authentication and Session Management

The project includes a working authentication module under `/api/v1/auth` and protected frontend pages.

Implemented features:

- User registration with name, email, password, and theme preference
- User login with password verification
- JWT-based access and refresh token generation
- Authenticated profile retrieval and profile updates
- Frontend route protection for dashboard and model configuration pages
- User logout support
- Rate limiting on auth endpoints

Additional user account features:

- Per-user chat history storage and retrieval
- Support for saving generated SQL and response summaries with each chat entry

### 2. Multi-Database Connection Management

The platform supports connecting to several database technologies through a unified connection module.

Supported database types:

- PostgreSQL
- MySQL / MariaDB
- SQLite
- Neo4j
- Elasticsearch

Implemented connection features:

- Connection testing before use
- Unified connection request handling across supported database engines
- Default connection parameter discovery via `/api/v1/connection/defaults`
- Driver-based architecture for each database type
- Connection pooling infrastructure
- Timeout handling and database-specific configuration helpers
- Cloud/provider-aware connection configuration detection

SQLite-specific features:

- SQLite database file upload from the frontend
- SQLite file format validation before use
- SQLite schema discovery and query execution against uploaded files
- Ability to return a modified SQLite file after insert or update operations

### 3. Schema Discovery and Data Browsing

The connection module includes schema inspection and browsing capabilities that power the dashboard experience.

Implemented features:

- Fetch list of tables from connected databases
- Fetch schema for a specific table
- Fetch schema for all tables
- Background schema prefetching and caching
- Table data retrieval with pagination
- Schema-oriented browsing from the dashboard
- Human-readable formatting of table and column metadata in the UI

Relationship and structure support:

- Foreign-key-aware relationship analysis
- Table relationship explanation for SQL databases
- Dedicated UI components for relationship display and diagrams
- Neo4j graph visualization support for graph-shaped results

### 4. AI Model Configuration

The frontend includes a dedicated model configuration flow before the user reaches the dashboard.

Implemented features:

- Dedicated `/model-config` page
- Form-based configuration for AI provider, model name, and API key
- Local persistence of model configuration in browser storage
- Validation endpoint for model configuration
- Request-time injection of AI credentials via headers/body

Supported AI providers in code:

- OpenAI
- Google Gemini
- Groq

### 5. Natural Language Query Generation

This is the project’s main intelligence layer and is implemented under `/api/v1/query-generation`.

Implemented features:

- Natural language to query generation
- Schema-aware query generation using database context
- Provider-based LLM orchestration
- Prompt templates, prompt chaining, and few-shot support
- Separate generation engine and orchestration services
- Request preprocessing before generation
- Query formatting utilities

The system performs intent detection and routes user questions into different modes:

- Query execution intent
- Relationship explanation intent
- Schema information intent

This enables the product to answer more than simple “generate SQL” requests. It can also:

- explain how tables are related,
- answer schema-oriented questions,
- prepare query execution requests from plain English.

### 6. Query Validation, Safety, and Impact Analysis

The project includes strong safety controls around generated and manual queries.

Implemented features:

- SQL validation endpoint
- Syntax and structure validation
- Safety checks for potentially destructive queries
- Insert validation
- Query impact analysis
- Dedicated handling for blocked or review-required queries
- Safety warnings surfaced in the frontend
- Support for manual execution flows when a query requires explicit confirmation

Safety behavior visible in code includes:

- separate execution flows for insert/update operations,
- protection against unsafe destructive behavior,
- bypass controls for manual execution in specific endpoints,
- special handling for warning-only results.

### 7. Query Execution Engine

The project contains a dedicated query executor module and database-specific executors.

Implemented features:

- Execute SQL/query text against supported databases
- Pagination metadata in execution responses
- Result formatting into frontend-friendly structures
- Row count, total count, and truncation metadata
- Execution-time tracking
- Dedicated executors for PostgreSQL, MySQL, SQLite, Neo4j, and Elasticsearch
- Specialized handling for graph results from Neo4j
- Safety-aware execution with optional bypass flag for manual flows

SQLite execution features:

- Dedicated select-style SQLite execution
- Separate endpoints for SQLite insert and update operations
- File-return workflow after mutating SQLite databases

### 8. Dashboard and Frontend Experience

The frontend implements a guided product experience rather than a raw API demo.

Implemented frontend features:

- Login and registration screen
- Database connection form with validation feedback
- SQLite upload UI with validation result display
- Success/error status messaging during connection flow
- Dashboard page gated by authentication
- Natural language query page with result rendering
- Relationship explanation display
- Graph visualization component for Neo4j
- Theme toggle
- React context providers for authentication, database connection, model configuration, and theme state

Dashboard-oriented UX features visible in code:

- query replay safety filtering,
- query result visibility rules,
- formatted headers for generated columns,
- connection-state-aware messaging,
- responsive layouts and styled UI components.

### 9. Chat History and User Productivity Features

The authenticated product experience includes user-specific query history.

Implemented features:

- Persisted user chat history in backend auth database
- History entries include question, generated SQL, summary, database type, and status
- Frontend types for chat history entries
- Dashboard helpers for rendering human-friendly timestamps
- Safe replay rules to avoid replaying destructive queries from history

### 10. Security and Reliability Features

The codebase includes several operational and security-focused features.

Implemented features:

- CORS configuration with allowed origins
- Trusted host middleware support
- Security headers on all responses
- Request ID generation for traceability
- Structured logging setup
- Centralized exception handling
- Health check endpoint
- Root status endpoint
- Rate limiting with `slowapi`
- Optional Redis-backed rate limit storage
- Redis caching support for schema/metadata workloads
- Password hashing for auth users
- RSA encryption utilities
- Token revocation support
- Shared dependency and security helpers

## Backend API Modules

The backend is structured into four API areas.

### Authentication Module

Base path: `/api/v1/auth`

Capabilities:

- register user
- login user
- fetch current user profile
- update user profile
- create chat history
- fetch chat history

### Connection Module

Base path: `/api/v1/connection`

Capabilities:

- test connection
- validate SQLite file
- fetch tables
- fetch schema
- prefetch schema
- fetch paginated table data
- execute SQLite queries
- execute SQLite insert/update workflows
- fetch default connection settings

### Query Generation Module

Base path: `/api/v1/query-generation`

Capabilities:

- generate and execute from natural language
- generate and execute against SQLite uploads
- validate SQL
- explain SQL
- explain user question
- validate model configuration
- manual execution flows for insert/update scenarios

### Query Executor Module

Base path: `/api/v1/query-executor`

Capabilities:

- execute query text with safety-aware handling
- return formatted results and pagination metadata

## Architecture Highlights

The project uses several architectural patterns that support extensibility.

Highlights:

- Driver-based database abstraction for supported engines
- Service-layer separation for generation, analysis, safety, execution, and analytics
- Pydantic schema validation throughout the API layer
- React context architecture for cross-page frontend state
- Dedicated AI layer for provider-specific LLM clients
- Utility modules for connection strings, validation, formatting, security, and file handling

## Testing and Quality Signals

The repository includes broad automated coverage across backend modules.

Visible coverage areas include:

- unit tests
- integration tests
- functional tests
- connection workflows
- auth flows
- schema workflows
- query generation workflows
- query execution workflows
- safety validation
- analytics tracking
- AI prompt and provider integrations

## Summary

`connect_database` is not just a connection tester. It is a full-stack database operations product with:

- authenticated user access,
- multi-database connectivity,
- schema exploration,
- AI-assisted query generation,
- relationship-aware analysis,
- guarded execution workflows,
- SQLite upload support,
- user chat history,
- production-oriented security and observability features.

It is best described as an AI-assisted database interaction platform for teams that want a guided way to connect to databases, inspect structures, generate queries from natural language, and execute them with safety controls.
