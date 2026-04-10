## Backend Code Map

Quick orientation to the FastAPI backend. Lists the key files, what they do, and why they matter for production use. All secrets/URLs must come from environment variables or `config.py`-style loaders—do not hardcode.

### Runtime and bootstrapping

- `backend/main.py` — FastAPI entrypoint; wires CORS, trusted hosts, logging middleware, exception handlers, health/root endpoints, and mounts the three API modules. Critical for service start-up and security middleware.
- `backend/app/database.py` — SQLAlchemy engine/Base setup used for internal persistence (e.g., saved connections/history). Needed so metadata is created during app lifespan.

### Core configuration and safety nets

- `backend/app/core/settings.py` — Pydantic `BaseSettings` that pulls config from env vars (host/port, JWT, DB pool, Redis, LLM fallbacks). Source of truth; override defaults via `.env` and keep credentials out of code.
- `backend/app/core/constants.py` — Shared constants (HTTP/status strings, headers). Reduces magic numbers/strings across modules.
- `backend/app/core/logger.py` — Structured logging configuration (rotating handlers). Ensures no `print()` in production and enables traceable logs.
- `backend/app/core/exceptions.py` — Custom exception types and error codes for consistent error handling. Prevents silent failures.
- `backend/app/core/schemas.py` — Shared Pydantic models used across modules to enforce typed contracts.

### API modules (3-module architecture)

- `backend/app/apis/connection/` — Connection management (17 endpoints).  
  - `routes.py` registers endpoints; `schemas.py` defines request/response models; `models.py` holds ORM tables for saved connections/history.  
  - `services/connection_manager.py` coordinates validation and persistence; `services/sqlite_*` handle SQLite-specific logic.  
  - `drivers/*.py` implement database adapters (PostgreSQL, MySQL/MariaDB, SQLite, Neo4j, Elasticsearch) inheriting from `drivers/base.py`. Critical for least-privilege, parameterized connectivity.
- `backend/app/apis/query_generation/` — AI-powered NL→SQL and relationship explanations.  
  - `routes.py` exposes NLP endpoints; `schemas.py`/`models.py` shape payloads and history.  
  - `services/ai_generator.py`, `query_generator_service.py`, `query_validator.py`, `schema_analyzer.py` orchestrate LLM calls, schema-aware intent detection, validation, and safety checks.
- `backend/app/apis/query_executor/` — Executes validated SQL.  
  - `routes.py`, `schemas.py`, `services/executor.py` run queries with safety/timeout handling.

### AI layer

- `backend/app/ai/llm/` — LLM clients (`base.py`, `gemini_client.py`, `groq_client.py`, `openai_client.py`) plus retry/backoff utilities. Keeps provider-specific auth isolated and swappable.
- `backend/app/ai/prompts/` — Prompt templates (`templates.py`, `prompt_templates.yaml`), chaining logic (`chain.py`), and few-shot examples. Centralized prompt management to avoid scattering strings.

### Utilities, data, and docs

- `backend/app/helper.py` — Common helpers shared across modules.
- `backend/data/` — Caching and temporary storage (`cache/`, `schemas/`, `temp/`). Mount as a volume in Docker to persist cache/logs.
- `backend/logs/` — Rotated application and error logs. Keep writable by runtime user.
- `backend/docs/CURRENT_API_ENDPOINTS.json` — Snapshot of available API routes for quick reference.

### Tests and quality gates

- `backend/tests/` — Unit, integration, and functional suites covering core, APIs, AI, and app wiring. Run `pytest` to guard against regressions.
- `backend/pytest.ini` — Pytest configuration (markers, paths).
- CI expectations: black, ruff/flake8, mypy, pytest, and coverage gates (see repo rules).

### Working safely

- Configure env via `.env.example` → `.env`; never commit real keys (AI, DB, Redis).  
- Constructors avoid side effects; external calls live in services/clients.  
- Prefer dependency injection via FastAPI dependencies (e.g., `app/apis/connection/dependencies.py`) to keep functions pure/testable.  
- Validate all incoming payloads with Pydantic schemas before touching drivers or LLMs.  
- Logging must use `logging` module with context; avoid printing sensitive fields (passwords/tokens).  
- For new code, follow naming (snake_case/PascalCase), docstrings on public surfaces, and keep functions side-effect free where possible.

