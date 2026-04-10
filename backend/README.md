# Database Connection Validator API

> **Enterprise-Grade Backend Service for Multi-Database Connectivity and AI-Powered Query Generation**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Tests](https://img.shields.io/badge/Tests-1703%20passed-success)](tests/)
[![Coverage](https://img.shields.io/badge/Coverage-86%25-yellowgreen)](htmlcov/index.html)
[![Code Style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A production-ready FastAPI application designed for enterprise environments requiring secure, multi-database connectivity with AI-assisted natural language query generation. Built with async-first architecture, comprehensive error handling, and security best practices.

---

## 🎯 Core Capabilities

### **🔌 Universal Database Connectivity**
- **Multi-Database Support**: PostgreSQL, MySQL/MariaDB, SQLite, Neo4j, Elasticsearch
- **Cloud Provider Detection**: Automatic SSL and configuration for 15+ cloud providers
  - PostgreSQL: Neon, Supabase, AWS RDS, Google Cloud SQL, Azure Database
  - MySQL: PlanetScale, MariaDB SkySQL, AWS Aurora, Azure MySQL
- **Intelligent Connection Testing**: Health checks, timeout handling, connection pooling
- **Schema Introspection**: Automatic table discovery, foreign key analysis, data type detection

### **🤖 AI-Powered Query Intelligence**
- **Natural Language Processing**: Convert plain English to optimized SQL
- **Intelligent Intent Detection**: Automatically classifies user questions into:
  - **QUERY_EXECUTION**: Data retrieval and manipulation queries
  - **RELATIONSHIP_EXPLANATION**: Table relationships and foreign key connections
  - **SCHEMA_INFO**: Database structure information
- **Relationship Analyzer**: Explains how tables are connected via foreign keys (PostgreSQL, MySQL, SQLite)
- **Multi-LLM Support**: Google Gemini (gemini-2.0-flash-exp), Groq (llama-4-maverick-17b), OpenAI with automatic failover
- **Model Configuration**: Form-based configuration via frontend (`/model-config` page) - preferred method
- **Context-Aware Generation**: Schema understanding, relationship inference, constraint validation
- **Query Optimization**: Index suggestions, JOIN optimization, performance analysis
- **Bidirectional Translation**: SQL → Natural Language explanation engine
- **Query Validation**: Syntax checking, security scanning (SQL injection prevention)
- **Impact Analysis**: Detailed analysis for INSERT/UPDATE operations before execution

### **🏢 Enterprise Production Features**
- **Async-First Architecture**: High concurrency with asyncio and async/await
- **Comprehensive Error Handling**: Specific error codes, detailed diagnostics, graceful degradation
- **Security Hardening**: 
  - SSL/TLS support with automatic cloud detection
  - Parameterized queries (SQL injection prevention)
  - **Robust SQL Validation**: Uses `sqlglot` for rigorous syntax checking and security validation
  - Credential masking in logs
  - Input validation with Pydantic v2
  - CORS configuration with origin whitelisting
- **Structured Logging**: JSON-formatted logs, log rotation (10MB, 5 backups), request tracing
- **Health Monitoring**: Kubernetes-ready health checks, liveness/readiness probes
- **Type Safety**: 100% type hints, Pydantic models, mypy validation
- **Auto-Generated Documentation**: OpenAPI 3.0, Swagger UI, ReDoc
- **Redis Caching**: Schema metadata caching with configurable TTL (default: 10 minutes)
- **Schema Caching**: Automatic schema caching to reduce database load and improve performance

---

## 🏗️ System Architecture

### **3-Module Design Pattern**

```
┌──────────────────────────────────────────────────────────────┐
│                      FastAPI Application                      │
│                    (main.py + CORS + Auth)                    │
└────────────────────┬─────────────────────────────────────────┘
                     │
     ┌───────────────┼───────────────┐
     │               │               │
     ▼               ▼               ▼
┌─────────┐   ┌─────────┐   ┌─────────┐
│ MODULE  │   │ MODULE  │   │ MODULE  │
│    1    │   │    2    │   │    3    │
│─────────│   │─────────│   │─────────│
│Connection│  │  Query  │   │  Query  │
│Management│  │Generation│  │Executor │
│─────────│   │─────────│   │─────────│
│ Routes  │   │ Routes  │   │ Routes  │
│ Schemas │   │ Schemas │   │ Schemas │
│ Service │   │ Service │   │ Service │
│ Models  │   │ Models  │   │ Models  │
└────┬────┘   └────┬────┘   └────┬────┘
     │             │             │
     └─────────────┼─────────────┘
                   ▼
     ┌──────────────────────────┐
     │   Database Adapters      │
     │ (PostgreSQL, MySQL, etc) │
     └──────────────────────────┘
                   │
                   ▼
     ┌──────────────────────────┐
     │      AI/ML Layer         │
     │  (Gemini, Groq APIs)     │
     └──────────────────────────┘
```

### **Directory Structure**

```
backend/
├── app/
│   ├── core/                    # Core configuration and utilities
│   │   ├── constants.py         # Application constants
│   │   ├── exceptions.py        # Custom exception classes
│   │   ├── logger.py            # Logging configuration
│   │   ├── schemas.py           # Shared Pydantic models
│   │   └── settings.py          # Environment configuration
│   │
│   ├── apis/                    # API modules (business logic)
│   │   ├── connection/          # MODULE 1: Connection Management (17 endpoints)
│   │   │   ├── routes.py        # Router aggregator
│   │   │   ├── endpoints/       # FastAPI route handlers
│   │   │   │   ├── testing.py
│   │   │   │   ├── tables.py
│   │   │   │   ├── schema.py
│   │   │   │   ├── data.py
│   │   │   │   ├── execution.py
│   │   │   │   └── defaults.py
│   │   │   ├── services/        # Business logic services
│   │   │   │   ├── connection_manager.py
│   │   │   │   ├── interfaces.py
│   │   │   │   └── sqlite/      # SQLite-specific services
│   │   │   │       ├── async_wrapper.py
│   │   │   │       ├── operations.py
│   │   │   │       ├── response_builder.py
│   │   │   │       └── validator.py
│   │   │   ├── drivers/         # Database adapters (Strategy pattern)
│   │   │   │   ├── driver_base.py
│   │   │   │   ├── postgresql.py
│   │   │   │   ├── mysql.py
│   │   │   │   ├── sqlite.py
│   │   │   │   ├── neo4j.py
│   │   │   │   ├── elasticsearch.py
│   │   │   │   └── schema_batch_fetcher.py
│   │   │   ├── schemas/         # Pydantic models
│   │   │   │   ├── common.py
│   │   │   │   ├── connection.py
│   │   │   │   ├── pagination.py
│   │   │   │   └── validation.py
│   │   │   └── utils/           # Helpers (detection, validation, formatting, file handling)
│   │   │       ├── configuration.py
│   │   │       ├── connection_strings.py
│   │   │       ├── detection.py
│   │   │       ├── errors.py
│   │   │       ├── file_handling.py
│   │   │       ├── formatting.py
│   │   │       ├── security.py
│   │   │       └── validation.py
│   │   │
│   │   ├── query_generation/     # MODULE 2: AI Query Generation (10 endpoints)
│   │   │   ├── routes.py        # NLP API endpoints
│   │   │   ├── schemas.py       # Query generation models
│   │   │   ├── models.py        # Query history models
│   │   │   ├── services/        # LLM orchestration
│   │   │   │   ├── ai_generator.py
│   │   │   │   ├── query_generator_service.py
│   │   │   │   ├── query_validator.py
│   │   │   │   └── schema_analyzer.py
│   │   │   └── query_utils/     # Query utilities
│   │   │
│   │   └── query_executor/      # MODULE 3: Query Execution (1 endpoint)
│   │       ├── routes.py        # Execution endpoints
│   │       ├── schemas.py       # Execution models
│   │       └── services/        # Query execution logic
│   │           └── executor.py
│   │
│   ├── ai/                      # AI/ML layer
│   │   ├── llm/                 # LLM integrations
│   │   │   ├── base.py          # Base LLM interface
│   │   │   ├── gemini_client.py # Google Gemini client
│   │   │   └── groq_client.py   # Groq API client
│   │   └── prompts/             # Prompt engineering
│   │       ├── templates.py     # Prompt templates
│   │       ├── chain.py         # Prompt chaining
│   │       └── few_shot.py      # Few-shot examples
│   │
│   ├── database.py              # SQLAlchemy configuration
│   └── helper.py                # Utility functions
│
├── tests/                       # Comprehensive test suite (1,703 tests)
│   ├── unit/                    # Unit tests
│   ├── integration/             # Integration tests
│   └── functional/              # End-to-end tests
│
├── data/                        # Data storage (cache, schemas, temp, prompts)
│
├── logs/                        # Application logs
│   ├── app.log                  # General application logs
│   └── error.log                # Error-only logs
│
├── main.py                      # Application entry point
├── requirements.txt             # Python dependencies
├── pytest.ini                   # Test configuration
├── .env.example                 # Environment variables template (committed)
└── .env                         # Environment variables (gitignored)
```

---

## 🔗 Frontend Integration

This backend API is designed to work seamlessly with the Next.js frontend application. Key integration points:

- **Model Configuration**: The frontend provides a `/model-config` page for configuring AI models (Gemini, Groq, OpenAI) without requiring environment variables. The backend accepts `model_config` in request bodies, falling back to environment variables if not provided.

- **Database Connection**: The frontend manages database connections through React Context, storing connection state and passing it to backend endpoints.

- **Query Generation**: The frontend's `/query-generator` page uses the backend's intent detection to route queries appropriately (query execution, relationship explanation, or schema info).

- **Relationship Visualization**: The backend's relationship analyzer provides data that the frontend visualizes using interactive graph diagrams.

For frontend setup and documentation, see [../frontend/README.md](../frontend/README.md).

---

## 🚀 Quick Start

### **Prerequisites**

- **Python**: 3.10 or higher (3.11 recommended)
- **Package Manager**: pip
- **Virtual Environment**: venv
- **Optional**: Docker for containerized deployment

### **Installation**

#### **Option A: Using Quick Start Script (Recommended)**

From the project root directory:

```bash
# Make script executable
chmod +x run-backend.sh

# Run the script
./run-backend.sh
```

The script will automatically:
- ✅ Check Python version (requires 3.8+)
- ✅ Create virtual environment if needed
- ✅ Install all dependencies
- ✅ Create `.env` file from `.env.example` if missing
- ✅ Start the FastAPI server

**Backend will be available at**: `http://localhost:8000`  
**API Docs**: `http://localhost:8000/docs`

#### **Option B: Manual Setup**

##### **1. Navigate to Backend Directory**
```bash
cd backend
```

##### **2. Create Virtual Environment**
```bash
# Using venv (recommended)
python3 -m venv venv

# Activate on Linux/Mac
source venv/bin/activate

# Activate on Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Activate on Windows (CMD)
venv\Scripts\activate.bat
```

##### **3. Install Dependencies**
```bash
# Upgrade pip first
pip install --upgrade pip

# Install all requirements
pip install -r requirements.txt

# Verify installation
pip list | grep fastapi
```

##### **4. Configure Environment Variables**

The application will use default values from `app/core/settings.py` if `.env` is not present. 

**Quick Setup:**
```bash
# Copy the example file (uses placeholders for secrets/Redis)
cp .env.example .env

# Edit with your values (set SECRET_KEY, Redis, AI keys, etc.)
nano .env  # or use your preferred editor
```

**Minimum Required Configuration:**
```bash
# Core Application Settings
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=your-super-secret-key-minimum-32-characters-long-change-this

# AI Provider (at least one required for AI features)
GOOGLE_API_KEY=your_google_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
AI_PROVIDER=groq  # or 'gemini'

# CORS (adjust for your frontend)
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Database (SQLAlchemy - for internal app database)
DATABASE_URL=sqlite:///./users.db

# Redis Caching (optional but recommended)
REDIS_ENABLED=true
REDIS_HOST=localhost
REDIS_PORT=6379
```

**Note**: See `.env.example` for all available configuration options with detailed comments.

##### **5. Set PYTHONPATH**

Important for imports to work correctly:

```bash
# Linux/Mac
export PYTHONPATH=$(pwd)

# Windows CMD
set PYTHONPATH=%cd%

# Windows PowerShell
$env:PYTHONPATH = (pwd).Path
```

##### **6. Run Development Server**
```bash
# Option 1: Direct Python execution
python main.py

# Option 2: Using uvicorn directly (more control)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Option 3: With custom settings
uvicorn main:app --reload --log-level debug --access-log
```

##### **7. Verify Installation**
```bash
# Check health endpoint
curl http://localhost:8000/health

# Expected response:
# {"status":"healthy","version":"1.0.0","environment":"development"}

# Open interactive API documentation
open http://localhost:8000/docs  # Mac
xdg-open http://localhost:8000/docs  # Linux
start http://localhost:8000/docs  # Windows
```

**Note**: Database tables are created automatically on first run.

### **🐳 Docker Installation (Alternative)**

```dockerfile
# Dockerfile (already configured)
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Build image
docker build -t database-validator-api .

# Run container
docker run -d \
  --name db-validator \
  -p 8000:8000 \
  -e GOOGLE_API_KEY=your_key \
  -e GROQ_API_KEY=your_key \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  database-validator-api

# View logs
docker logs -f db-validator
```

**The API will be available at** `http://localhost:8000`

---

## 📚 API Documentation

### **Interactive Documentation**

Once the server is running, access comprehensive API documentation:

- **Swagger UI** (Interactive): `http://localhost:8000/docs`
  - Try out endpoints directly from browser
  - View request/response schemas
  - See example payloads
  
- **ReDoc** (Reference): `http://localhost:8000/redoc`
  - Clean, searchable documentation
  - Complete API reference
  - Code samples in multiple languages

- **OpenAPI Schema** (JSON): `http://localhost:8000/openapi.json`
  - For code generation tools
  - Import into Postman/Insomnia
  - API testing frameworks

---

## 🧠 Intelligent Features

### **Intent Detection**

The system automatically detects user intent from natural language questions using LLM-based classification:

- **QUERY_EXECUTION**: For data retrieval and manipulation queries
  - Example: "Show me all users who registered last month"
  - Response: Generates and executes SQL query

- **RELATIONSHIP_EXPLANATION**: For understanding table relationships
  - Example: "How are users and orders connected?"
  - Response: Explains foreign key relationships with visual diagrams

- **SCHEMA_INFO**: For database structure information
  - Example: "What tables exist in this database?"
  - Response: Returns schema information

**Supported Databases**: PostgreSQL, MySQL, SQLite

**Implementation**: `app/apis/query_generation/services/intent_detector.py`

### **Relationship Analyzer**

Automatically analyzes and explains database relationships:

- **Foreign Key Detection**: Identifies relationships between tables
- **Relationship Visualization**: Generates relationship diagrams
- **Path Finding**: Explains how tables are connected through multiple relationships
- **Constraint Analysis**: Shows referential integrity constraints

**Example Query:**
```
Question: "Explain the relationship between users and orders"
Response: 
- users.id → orders.user_id (One-to-Many)
- users.id → orders.shipping_address_id (One-to-Many via addresses)
```

**Implementation**: `app/apis/query_generation/services/relationship_analyzer.py`

---

## 📡 Complete API Endpoints Reference

### **Overview**
- **Total Endpoints**: 27 endpoints across 3 modules + 3 system endpoints = **30 endpoints**
- **Base URL**: `http://localhost:8000`
- **Authentication**: Not required (public endpoints)
- **Content-Type**: `application/json` (except file uploads: `multipart/form-data`)

### **Module 1: Connection Management** (`/api/v1/connection`)
**17 Endpoints** - Database connectivity and schema management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/test` | Test database connection |
| `POST` | `/validate-sqlite-file` | Validate SQLite file format |
| `POST` | `/test-sqlite` | Test SQLite file connection |
| `POST` | `/tables` | Get list of tables (PostgreSQL, MySQL, Neo4j, Elasticsearch) |
| `POST` | `/tables-sqlite` | Get list of tables from SQLite file |
| `POST` | `/schema` | Get table schema details |
| `POST` | `/schema-sqlite` | Get SQLite table schema |
| `GET` | `/data/{database_type}` | Get table data with pagination |
| `POST` | `/data-sqlite` | Get SQLite table data with pagination |
| `POST` | `/generate-and-execute-sqlite` | Generate SQL from natural language and execute (SQLite) |
| `POST` | `/execute-insert-sqlite` | Execute INSERT query on SQLite with validation |
| `POST` | `/execute-update-sqlite` | Execute UPDATE query on SQLite with impact analysis |
| `GET` | `/defaults` | Get default connection parameters |
| `POST` | `/prefetch-schema-sqlite` | Prefetch and cache SQLite schema |
| `POST` | `/prefetch-schema` | Prefetch and cache database schema |

**Example Request (Test Connection):**
```json
POST /api/v1/connection/test
{
  "database_type": "postgresql",
  "host": "localhost",
  "port": 5432,
  "username": "myuser",
  "password": "mypassword",
  "database": "mydatabase",
  "ssl": true,
  "timeout": 5
}
```

---

### **Module 2: Query Generation** (`/api/v1/query-generation`)
**10 Endpoints** - AI-powered query generation and analysis

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/generate-and-execute` | Generate SQL from natural language and execute |
| `POST` | `/generate-and-execute-sqlite` | Generate SQL from NLP for SQLite with LLM |
| `POST` | `/execute-insert` | Execute INSERT query with validation |
| `POST` | `/execute-update` | Execute UPDATE query with impact analysis |
| `POST` | `/validate-sql` | Validate SQL query syntax and security |
| `POST` | `/explain-sql` | Convert SQL to natural language explanation |
| `POST` | `/analyze-schema` | Analyze database schema with recommendations |
| `GET` | `/history` | Get query generation history |
| `GET` | `/stats` | Get usage statistics |
| `GET` | `/templates` | List prompt templates |

> **💡 Model Configuration**: All query generation endpoints accept an optional `model_config` parameter in the request body. This allows the frontend to pass model configuration (provider, API key, model name, temperature, max_tokens) without requiring environment variables. If `model_config` is not provided, the API falls back to environment variables.

**Example Request (Generate and Execute):**
```json
POST /api/v1/query-generation/generate-and-execute
{
  "database_type": "postgresql",
  "host": "localhost",
  "port": 5432,
  "username": "user",
  "password": "pass",
  "database": "mydb",
  "question": "Show me all users who registered in the last 30 days"
}
```

---

### **Module 3: Query Executor** (`/api/v1/query-executor`)
**1 Endpoint** - Secure query execution

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/execute` | Execute SQL query with safety checks (supports `bypass_safety_checks` param) |

**Safety Features:**
- Blocks `DELETE`, `DROP`, `TRUNCATE` by default
- Enforces result limits
- Query timeout protection
- Transaction rollback on errors

---

### **System Endpoints**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check endpoint |
| `GET` | `/` | API information and version |
| `GET` | `/docs` | Interactive API documentation (Swagger UI) |
| `GET` | `/redoc` | Alternative API documentation (ReDoc) |
| `GET` | `/openapi.json` | OpenAPI 3.0 schema |

**Example Health Check Response:**
```json
GET /health
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "timestamp": 1705404123.456
}
```

---

**For detailed API documentation with request/response examples, visit**: `http://localhost:8000/docs` when the server is running.

---

## 🗄️ Supported Database Systems

### **PostgreSQL** (9.0+)
- **Default Port**: `5432`
- **Driver**: `psycopg2-binary`
- **Cloud Providers Supported**:
  - **Neon** (serverless PostgreSQL)
  - **Supabase** (PostgreSQL with real-time capabilities)
  - **AWS RDS** (managed PostgreSQL)
  - **Google Cloud SQL**
  - **Azure Database for PostgreSQL**
  - **DigitalOcean Managed Databases**
- **Features**:
  - Automatic SSL detection for cloud hosts
  - Connection pooling support
  - Advanced type support (JSON, arrays, etc.)
  - Foreign key introspection
  - View and materialized view detection

**Connection Example:**
```json
{
  "database_type": "postgresql",
  "host": "ep-silent-moon-12345678.us-east-2.aws.neon.tech",
  "port": 5432,
  "username": "neondb_owner",
  "password": "your_password",
  "database": "neondb",
  "ssl": true,
  "timeout": 10
}
```

### **MySQL / MariaDB** (5.7+, MariaDB 10.3+)
- **Default Ports**: 
  - Standard: `3306`
  - SkySQL Serverless: `4080`
- **Driver**: `mysql-connector-python`
- **Cloud Providers Supported**:
  - **MariaDB SkySQL** (serverless, optimized port 4080)
  - **PlanetScale** (serverless MySQL)
  - **AWS RDS / Aurora**
  - **Google Cloud SQL**
  - **Azure Database for MySQL**
- **Features**:
  - Automatic SkySQL detection and optimization
  - UTF-8 charset configuration
  - SSL/TLS automatic configuration
  - Query result buffering
  - Autocommit handling

**SkySQL Connection Example:**
```json
{
  "database_type": "mysql",
  "host": "serverless-eastus.sysp0000.db3.skysql.com",
  "port": 4080,
  "username": "dbadmin",
  "password": "your_skysql_password",
  "database": "my_database",
  "ssl": true,
  "timeout": 10
}
```

**Note**: SkySQL automatically enables SSL. Port 4080 is standard for serverless instances.

### **SQLite** (3.0+)
- **Default Port**: N/A (file-based)
- **Driver**: Built-in Python `sqlite3`
- **Features**:
  - File upload support (multipart/form-data)
  - In-memory caching for repeated queries
  - No credentials required
  - Perfect for demos and testing
  - Full-text search support

**Usage:**
```bash
# Upload SQLite file via multipart/form-data
curl -X POST http://localhost:8000/api/v1/connection/test-sqlite \
  -F "file=@mydatabase.db"
```

### **Neo4j** (4.0+)
- **Default Port**: `7687` (Bolt protocol)
- **Driver**: `neo4j`
- **Features**:
  - Cypher query generation from natural language
  - Graph relationship detection
  - Node and edge introspection
  - Cloud support (Neo4j Aura)

**Connection Example:**
```json
{
  "database_type": "neo4j",
  "host": "neo4j+s://your-instance.databases.neo4j.io",
  "port": 7687,
  "username": "neo4j",
  "password": "your_password",
  "database": "neo4j"
}
```

### **Elasticsearch** (7.0+, 8.0+)
- **Default Port**: `9200`
- **Driver**: `elasticsearch`
- **Features**:
  - Document index introspection
  - Query DSL support
  - Full-text search queries
  - Aggregation support

**Connection Example:**
```json
{
  "database_type": "elasticsearch",
  "host": "localhost",
  "port": 9200,
  "username": "elastic",
  "password": "your_password"
}
```

---

## ⚙️ Configuration

### **Environment Variables**

All configuration is managed via environment variables in `.env` file. See `.env.example` for a complete template with all available options and detailed comments.

#### **Application Settings**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `APP_NAME` | Application name | `Database Connection Validator API` | No |
| `VERSION` | API version | `1.0.0` | No |
| `ENVIRONMENT` | Environment mode | `development` | Yes |
| `DEBUG` | Enable debug mode | `true` | Yes |
| `HOST` | Server bind address | `0.0.0.0` | No |
| `PORT` | Server port | `8000` | No |

#### **Security Settings**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `SECRET_KEY` | JWT secret (32+ chars) | - | **Yes** |
| `ALLOWED_HOSTS` | Trusted hosts (comma-separated) | `None` | No |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:3000` to `3004` | Yes |
| `ALGORITHM` | JWT algorithm | `HS256` | No |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry | `30` | No |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token expiry | `7` | No |
| `RSA_KEY_SIZE` | RSA Key Size (bits) | `2048` | No |

#### **AI/ML Settings** ⚠️ **DEPRECATED**

> **Note:** These environment variables are deprecated. Model configuration should now be set via the `/model-config` page in the frontend. These settings are only used as a fallback when `model_config` is not provided in API requests.

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GOOGLE_API_KEY` | [DEPRECATED] Google Gemini API key - Use form-based config instead | - | No |
| `GEMINI_API_KEY` | [DEPRECATED] Google Gemini API key - Use form-based config instead | - | No |
| `GROQ_API_KEY` | [DEPRECATED] Groq API key - Use form-based config instead | - | No |
| `OPENAI_API_KEY` | [DEPRECATED] OpenAI API key - Use form-based config instead | - | No |
| `AI_PROVIDER` | [DEPRECATED] Default AI provider - Use form-based config instead | `groq` | No |

#### **Database Settings**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | SQLAlchemy connection URL | `sqlite:///./users.db` | Yes |
| `DEFAULT_CONNECTION_TIMEOUT` | Connection timeout (seconds) | `5` | No |
| `MAX_CONNECTION_RETRIES` | Retry attempts | `1` | No |

#### **Redis Caching Settings**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `REDIS_ENABLED` | Enable Redis caching | `false` | No |
| `REDIS_HOST` | Redis host | `localhost` | No |
| `REDIS_PORT` | Redis port | `6379` | No |
| `REDIS_PASSWORD` | Redis password | - | No |
| `REDIS_DB` | Redis database number | `0` | No |
| `REDIS_TTL` | Cache TTL in seconds | `600` | No |
| `REDIS_SSL` | Enable SSL for Redis | `false` | No |

#### **Logging Settings**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `LOG_FORMAT` | Log message format | `%(asctime)s - %(name)s...` | No |

#### **Rate Limiting** (Future)

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `RATE_LIMIT_REQUESTS` | Requests per window | `100` | No |
| `RATE_LIMIT_WINDOW` | Window size (seconds) | `60` | No |

### **SSL/TLS Configuration**

The API automatically detects cloud database providers and enables SSL:

**Auto-SSL Detection:**
- **PostgreSQL**: Neon, Supabase, AWS RDS (`.amazonaws.com`, `.rds.amazonaws.com`)
- **MySQL**: PlanetScale (`.psdb.cloud`), SkySQL (`.skysql.com`), AWS RDS
- **Neo4j**: Neo4j Aura (`neo4j+s://`)

**Manual Override:**
```json
{
  "database_type": "postgresql",
  "host": "my-server.com",
  "ssl": false,  // Explicitly disable SSL
  "timeout": 10
}
```

### **Configuration Validation**

The application validates all configuration on startup:
- ✅ `SECRET_KEY` must be 32+ characters
- ✅ `ENVIRONMENT` must be `development`, `staging`, or `production`
- ✅ `DEBUG` must be `false` in production
- ✅ At least one CORS origin must be specified
- ✅ AI API keys are validated on first use

---

## 🚨 Error Handling

The API uses a standardized error response format with specific error codes for debugging.

### **Error Response Format**

```json
{
  "success": false,
  "message": "Human-readable error message",
  "error_code": "SPECIFIC_ERROR_CODE",
  "details": {
    "additional": "context",
    "timestamp": "2025-01-16T10:30:00Z"
  }
}
```

### **Database Connection Error Codes**

| Error Code | HTTP Status | Description | Solution |
|------------|-------------|-------------|----------|
| `AUTHENTICATION_FAILED` | 400 | Invalid username/password | Check credentials |
| `CONNECTION_REFUSED` | 400 | Server not reachable | Verify host and port |
| `CONNECTION_TIMEOUT` | 400 | Connection timed out | Increase timeout or check network |
| `DATABASE_NOT_FOUND` | 400 | Database doesn't exist | Verify database name |
| `HOST_UNREACHABLE` | 400 | Network connectivity issues | Check firewall/network |
| `SSL_REQUIRED` | 400 | Server requires SSL | Set `"ssl": true` |
| `SSL_ERROR` | 400 | SSL handshake failed | Check SSL certificates |
| `UNSUPPORTED_DATABASE_TYPE` | 400 | Database type not supported | Use supported types |
| `INVALID_PORT` | 400 | Port number invalid | Use valid port (1-65535) |

### **AI/NLP Error Codes**

| Error Code | HTTP Status | Description | Solution |
|------------|-------------|-------------|----------|
| `AI_PROVIDER_ERROR` | 500 | AI API call failed | Check API keys, retry |
| `INVALID_SCHEMA` | 400 | Schema format invalid | Verify database connection |
| `QUERY_GENERATION_FAILED` | 500 | Failed to generate SQL | Rephrase question, provide more context |
| `AMBIGUOUS_QUESTION` | 400 | Question too vague | Be more specific |
| `UNSUPPORTED_QUERY_TYPE` | 400 | Query type not supported | Use supported query types |

### **Query Execution Error Codes**

| Error Code | HTTP Status | Description | Solution |
|------------|-------------|-------------|----------|
| `SQL_SYNTAX_ERROR` | 400 | Invalid SQL syntax | Check query syntax |
| `SQL_EXECUTION_ERROR` | 500 | Query execution failed | Check database logs |
| `UNSAFE_QUERY` | 403 | Dangerous operation detected | Remove DELETE/DROP/TRUNCATE |
| `QUERY_TIMEOUT` | 408 | Query exceeded timeout | Optimize query or increase timeout |
| `RESULT_TOO_LARGE` | 413 | Result set too large | Add LIMIT clause |

### **General Error Codes**

| Error Code | HTTP Status | Description |
|------------|-------------|-------------|
| `INVALID_INPUT` | 400 | Request validation failed |
| `MISSING_PARAMETER` | 400 | Required parameter missing |
| `INTERNAL_ERROR` | 500 | Unexpected server error |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable |

---

## 📝 Logging

The application implements production-grade structured logging.

### **Log Configuration**

| Feature | Configuration |
|---------|---------------|
| **Format** | JSON (production) / Human-readable (development) |
| **Rotation** | 10MB per file, 5 backups |
| **Levels** | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| **Outputs** | File + Console (development only) |

### **Log Files**

```
logs/
├── app.log        # All logs (INFO and above)
├── app.log.1      # Rotated backup
├── app.log.2      # Rotated backup
├── ...
└── error.log      # Error logs only (ERROR and above)
```

### **Log Entry Format**

```json
{
  "timestamp": "2025-01-16T10:30:00.123Z",
  "level": "INFO",
  "logger": "app.apis.connection.service",
  "message": "Database connection successful",
  "request_id": "abc123-def456",
  "user_agent": "Mozilla/5.0...",
  "ip_address": "192.168.1.100",
  "duration_ms": 150.5,
  "database_type": "postgresql",
  "host": "example.com",
  "extra": {
    "additional": "context"
  }
}
```

### **Log Levels**

- **DEBUG**: Detailed information for diagnosing problems
- **INFO**: General informational messages
- **WARNING**: Warning messages for potentially harmful situations
- **ERROR**: Error events that might still allow the application to continue
- **CRITICAL**: Critical events that cause the application to abort

### **Sensitive Data Protection**

The following data is **never logged**:
- ❌ Passwords
- ❌ API keys
- ❌ JWT tokens
- ❌ Credit card numbers
- ❌ Social Security numbers

Passwords in connection requests are automatically masked as `********`.

---

## 🛠️ Development

### **Setting Up Development Environment**

```bash
# 1. Clone and navigate
cd backend

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate

# 3. Install dependencies (including dev dependencies)
pip install -r requirements.txt

# 4. Set PYTHONPATH
export PYTHONPATH=$(pwd)  # Linux/Mac
set PYTHONPATH=%cd%       # Windows CMD
$env:PYTHONPATH = (pwd).Path  # Windows PowerShell

# 5. Run in development mode
python main.py
```

### **Running Tests**

#### **Run All Tests with Coverage:**
```bash
# Activate virtual environment first
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Set PYTHONPATH
export PYTHONPATH=$(pwd)

# Run all tests
pytest --cov=app --cov-report=html --cov-report=term-missing -v

# Shorter version
pytest --cov=app --cov-report=html -v
```

#### **Run Specific Test Suites:**
```bash
# Unit tests only (fast)
pytest tests/unit/ -v

# Integration tests only
pytest tests/integration/ -v

# Functional tests only
pytest tests/functional/ -v

# Specific module
pytest tests/unit/test_apis/test_connection/ -v

# Specific file
pytest tests/unit/test_apis/test_query_generation/test_routes.py -v

# Specific test class
pytest tests/unit/test_apis/test_query_generation/test_routes.py::TestGenerateAndExecuteEndpoint -v

# Specific test function
pytest tests/unit/test_apis/test_query_generation/test_routes.py::TestGenerateAndExecuteEndpoint::test_successful_generation -v
```

#### **Test with Markers:**
```bash
# Run only database tests
pytest -m database -v

# Skip slow tests
pytest -m "not slow" -v

# Run only AI tests
pytest -m ai -v
```

#### **View Coverage Report:**
```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html

# Open in browser (Linux)
xdg-open htmlcov/index.html

# Open in browser (Mac)
open htmlcov/index.html

# Open in browser (Windows)
start htmlcov/index.html
```

#### **Intent Consistency Testing:**

Test intent detection consistency by running the same question multiple times:

```bash
# From project root directory
python test_intent_consistency.py [num_tests]

# Example: Test 5 times
python test_intent_consistency.py 5

# Default: 5 tests if no argument provided
python test_intent_consistency.py
```

This script:
- Tests the same question multiple times to ensure consistent intent detection
- Verifies that query execution questions are correctly classified
- Checks for relationship explanation misclassification
- Provides detailed statistics and consistency reports

**Note**: Requires the backend server to be running on `http://localhost:8000`

#### **Current Test Statistics:**
- ✅ **Total Tests**: 1,703 passing
- ✅ **Code Coverage**: 86% (target: 95%)
- ✅ **Test Types**:
  - Unit tests: 1,500+ (`tests/unit/`)
  - Integration tests: 150+ (`tests/integration/`)
  - Functional tests: 50+ (`tests/functional/`)
- ✅ **Execution Time**: ~45 seconds (full suite)

### **Code Quality Tools**

#### **Code Formatting (Black)**
```bash
# Format all Python files
black .

# Check without modifying
black . --check

# Format specific file
black app/apis/connection/routes.py
```

#### **Import Sorting (isort)**
```bash
# Sort all imports
isort .

# Check without modifying
isort . --check-only

# Sort specific file
isort app/apis/connection/routes.py
```

#### **Linting (Flake8)**
```bash
# Run linter
flake8 app/

# With specific rules
flake8 app/ --max-line-length=120 --exclude=venv
```

#### **Type Checking (mypy)**
```bash
# Check all files
mypy .

# Check specific module
mypy app/apis/connection/

# Strict mode
mypy . --strict
```

#### **Run All Quality Checks:**
```bash
# Combined command
black . && isort . && flake8 app/ && mypy . && pytest --cov=app
```

### **CI/CD & Quality Gates**

- Jenkins pipeline (`Jenkinsfile`) runs SonarQube analysis, Flake8, Black checks, unit tests (85%+ coverage), and Docker-based deployment.
- Coverage reports are published to HTML; pipeline fails if coverage drops below 85%.
- SonarQube project configuration lives at the repo root (`sonar-project.properties`).

### **Development Workflow**

1. **Create Feature Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make Changes**
   - Write code
   - Add tests
   - Update documentation

3. **Run Quality Checks**
   ```bash
   black .
   isort .
   flake8 app/
   mypy .
   ```

4. **Run Tests**
   ```bash
   pytest --cov=app -v
   ```

5. **Commit Changes**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

6. **Push and Create PR**
   ```bash
   git push origin feature/your-feature-name
   ```

---

## 🚀 Production Deployment

### **Option 1: Docker (Recommended)**

#### **Dockerfile**
```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

#### **Build and Run**
```bash
# Build image
docker build -t database-validator-api:latest .

# Run container
docker run -d \
  --name db-validator \
  -p 8000:8000 \
  -e ENVIRONMENT=production \
  -e DEBUG=false \
  -e SECRET_KEY=your-production-secret-key \
  -e GOOGLE_API_KEY=your_google_api_key \
  -e GROQ_API_KEY=your_groq_api_key \
  -e ALLOWED_ORIGINS=https://your-domain.com \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  --restart unless-stopped \
  database-validator-api:latest

# View logs
docker logs -f db-validator

# Stop container
docker stop db-validator

# Remove container
docker rm db-validator
```

### **Option 2: Gunicorn + Uvicorn Workers**

```bash
# Install gunicorn
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 \
  -k uvicorn.workers.UvicornWorker \
  main:app \
  --bind 0.0.0.0:8000 \
  --access-logfile logs/access.log \
  --error-logfile logs/error.log \
  --log-level info \
  --timeout 120 \
  --keep-alive 5 \
  --max-requests 1000 \
  --max-requests-jitter 50
```

### **Option 3: Systemd Service**

Create `/etc/systemd/system/database-validator.service`:

```ini
[Unit]
Description=Database Connection Validator API
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/var/www/database-validator
Environment="PATH=/var/www/database-validator/venv/bin"
EnvironmentFile=/var/www/database-validator/.env
ExecStart=/var/www/database-validator/venv/bin/gunicorn \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    main:app \
    --bind 127.0.0.1:8000 \
    --access-logfile /var/log/database-validator/access.log \
    --error-logfile /var/log/database-validator/error.log
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable database-validator
sudo systemctl start database-validator

# Check status
sudo systemctl status database-validator

# View logs
sudo journalctl -u database-validator -f
```

### **Option 4: Kubernetes**

#### **deployment.yaml**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: database-validator-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: database-validator-api
  template:
    metadata:
      labels:
        app: database-validator-api
    spec:
      containers:
      - name: api
        image: database-validator-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENVIRONMENT
          value: "production"
        - name: DEBUG
          value: "false"
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: secret-key
        - name: GOOGLE_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-secrets
              key: google-api-key
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: database-validator-api
spec:
  selector:
    app: database-validator-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### **Production Checklist**

- [ ] **Environment**: Set `ENVIRONMENT=production`, `DEBUG=false`
- [ ] **Security**: Generate strong `SECRET_KEY` (32+ characters)
- [ ] **CORS**: Configure `ALLOWED_ORIGINS` for your domain
- [ ] **SSL/TLS**: Set up HTTPS with valid certificates
- [ ] **Reverse Proxy**: Use Nginx/Apache for SSL termination
- [ ] **Database**: Configure production database (not SQLite)
- [ ] **Logging**: Set up log aggregation (ELK, Datadog, Papertrail)
- [ ] **Monitoring**: Configure metrics (Prometheus, Grafana, New Relic)
- [ ] **Error Tracking**: Set up Sentry or similar
- [ ] **Backups**: Configure automated database backups
- [ ] **Rate Limiting**: Enable and configure rate limits
- [ ] **API Keys**: Secure storage in secrets manager (Vault, AWS Secrets)
- [ ] **Workers**: Configure appropriate number of workers
- [ ] **Health Checks**: Set up monitoring on `/health` endpoint
- [ ] **Auto-scaling**: Configure based on CPU/memory metrics
- [ ] **Disaster Recovery**: Document and test recovery procedures

### **Performance Tuning**

```python
# In main.py or settings
import uvicorn

uvicorn.run(
    "main:app",
    host="0.0.0.0",
    port=8000,
    workers=4,  # Number of worker processes (typically 2-4 × CPU cores)
    loop="uvloop",  # Use uvloop for better performance
    http="h11",  # HTTP protocol implementation
    log_level="info",
    access_log=True,
    proxy_headers=True,  # Trust X-Forwarded-* headers
    forwarded_allow_ips="*",  # Allow all IPs (adjust for security)
)
```

### **Batch Schema Fetching**

The application implements a unified batch schema fetcher (`schema_batch_fetcher.py`) that significantly optimizes database introspection:
- **PostgreSQL**: Fetches all table schemas in a single query (75% faster)
- **MySQL**: Fetches all table schemas in a single query (75% faster)
- **SQLite**: Uses optimized PRAGMA batch queries (50% faster)
- **Neo4j/Elasticsearch**: Parallel individual fetches

---

## 🔒 Security Best Practices

### **Input Validation**
- ✅ All inputs validated using Pydantic v2 models
- ✅ Type checking with Python type hints
- ✅ Constraint validation (min/max, regex patterns)
- ✅ Automatic request body parsing and validation

### **SQL Injection Prevention**
- ✅ **Always** use parameterized queries
- ✅ Never concatenate user input into SQL strings
- ✅ Query validation before execution
- ✅ Blocks dangerous operations (`DROP`, `DELETE`, `TRUNCATE`)

### **Credential Handling**
- ✅ Passwords never logged (masked as `********`)
- ✅ No credentials in error messages
- ✅ Use environment variables, not hardcoded values
- ✅ Secrets rotation policy recommended

### **Authentication & Authorization**
- ✅ JWT framework ready (currently all endpoints public)
- ✅ Token expiration configured (30 minutes)
- ✅ Refresh token support (7 days)
- ⚠️ **TODO**: Implement role-based access control (RBAC)

### **Network Security**
- ✅ CORS configured with specific origins
- ✅ SSL/TLS auto-detection for cloud databases
- ✅ Trusted host middleware ready
- ✅ Security headers (configure in reverse proxy)

### **Rate Limiting**
```python
# TODO: Implement using SlowAPI or similar
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.get("/api/v1/connection/test")
@limiter.limit("10/minute")
async def test_connection():
    ...
```

### **Security Headers (Nginx)**
```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "no-referrer-when-downgrade" always;
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;
```

---

## 🐛 Troubleshooting

### **Common Issues**

#### **1. Module Import Errors**
```bash
# Problem: ModuleNotFoundError: No module named 'app'
# Solution: Set PYTHONPATH
export PYTHONPATH=$(pwd)
python main.py
```

#### **2. Database Connection Fails**
```bash
# Problem: Connection timeout or refused
# Solution: Check firewall, port, credentials

# Test connectivity
telnet <host> <port>  # Linux/Mac
Test-NetConnection <host> -Port <port>  # Windows PowerShell

# Check logs
tail -f logs/app.log
```

#### **3. AI API Errors**
```bash
# Problem: AI_PROVIDER_ERROR
# Solutions:
# 1. Verify API keys are set
echo $GOOGLE_API_KEY
echo $GROQ_API_KEY

# 2. Check API key validity (test with curl)
curl -H "Authorization: Bearer $GROQ_API_KEY" https://api.groq.com/...

# 3. Check rate limits and quotas
```

#### **4. Port Already in Use**
```bash
# Problem: Address already in use
# Solution: Find and kill process or use different port

# Find process using port 8000
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # Linux/Mac
taskkill /PID <PID> /F  # Windows

# Or use different port
uvicorn main:app --port 8001
```

#### **5. Permission Denied Errors**
```bash
# Problem: Permission denied on logs/ or data/ directories
# Solution: Fix permissions
chmod -R 755 logs/ data/
chown -R $USER:$USER logs/ data/
```

---

## 📚 Additional Resources

### **Documentation**
- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [Pydantic Documentation](https://docs.pydantic.dev)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org)
- [Uvicorn Documentation](https://www.uvicorn.org)

### **Related Files**
- [API Endpoints Reference](docs/CURRENT_API_ENDPOINTS.json)
- [Frontend README](../frontend/README.md)
- [Main Project README](../README.md)

---

## 🤝 Contributing

We welcome contributions from the community!

### **How to Contribute**

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass (`pytest --cov=app`)
6. Run code quality checks (`black .`, `isort .`, `flake8`, `mypy`)
7. Commit with conventional commits (`feat: add amazing feature`)
8. Push to your fork (`git push origin feature/amazing-feature`)
9. Open a Pull Request

### **Contribution Guidelines**

- Write clean, documented code
- Maintain 85%+ test coverage
- Follow PEP 8 style guide (enforced by Black)
- Add type hints to all functions
- Update documentation for new features
- Write meaningful commit messages

---

## 📝 License

This project is licensed under the **MIT License** - see the [LICENSE](../LICENSE) file for details.

---

## 📞 Support

For support, questions, or feature requests:

- 🐛 **Bug Reports**: [Open an issue](https://github.com/yourusername/connect_database/issues)
- 💡 **Feature Requests**: [Open an issue](https://github.com/yourusername/connect_database/issues)
- 📖 **Documentation**: Check `/docs` endpoint when API is running
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/connect_database/discussions)

---

**Built with 💙 by senior engineers, for engineers**

*Enterprise-grade database connectivity with AI-powered intelligence.*
