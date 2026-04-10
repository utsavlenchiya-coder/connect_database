# Database Connection Validator & Query Generator

> **Enterprise-Grade Database Management Platform with AI-Powered Natural Language Query Generation**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-14.2.0-black.svg?style=flat&logo=Next.js&logoColor=white)](https://nextjs.org)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=flat&logo=Python&logoColor=white)](https://www.python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6.svg?style=flat&logo=TypeScript&logoColor=white)](https://www.typescriptlang.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🎯 Executive Summary

The **Database Connection Validator & Query Generator** is a production-ready, full-stack platform designed to simplify database operations through intelligent automation. Built for enterprises requiring secure, multi-database connectivity with AI-assisted query generation, this platform reduces technical barriers and accelerates data access workflows.

### **Business Value**
- ⚡ **60% Faster** database query development with natural language processing
- 🔒 **Enterprise Security** with SSL/TLS support and secure credential handling
- 🌐 **Multi-Database Support** (PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch)
- 🤖 **AI-Powered** SQL generation using Google Gemini and Groq
- 📊 **Production-Ready** with comprehensive logging, monitoring, and error handling

---

## 🏗️ System Architecture

### **Technology Stack**

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND LAYER                          │
│  Next.js 14 + React 18 + TypeScript + Tailwind CSS         │
│  Modern Glass Morphism UI • Responsive • Accessible        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    API GATEWAY LAYER                        │
│           FastAPI 0.104 • CORS • Rate Limiting              │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│   MODULE 1   │   │   MODULE 2   │   │   MODULE 3   │
│  CONNECTION  │   │    QUERY     │   │    QUERY     │
│  MANAGEMENT  │   │  GENERATION  │   │   EXECUTOR   │
└──────────────┘   └──────────────┘   └──────────────┘
        │                   │                   │
        └───────────────────┼───────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   DATABASE ADAPTERS                         │
│  PostgreSQL • MySQL • SQLite • Neo4j • Elasticsearch        │
│  Connection Pooling • Timeout Handling • SSL Support        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      AI/ML LAYER                            │
│         Google Gemini API • Groq API                        │
│    Natural Language → SQL Translation                       │
└─────────────────────────────────────────────────────────────┘
```

### **3-Module Backend Architecture**

#### **Module 1: Connection Management** (`/api/v1/connection`)
- Database connectivity testing and validation
- Multi-database support with automatic cloud provider detection
- Schema introspection and table analysis
- SQLite file upload and management
- Connection health monitoring

#### **Module 2: Query Generation** (`/api/v1/query-generation`)
- AI-powered natural language to SQL conversion
- **Intelligent Intent Detection**: Automatically classifies queries into:
  - **QUERY_EXECUTION**: Data retrieval and manipulation
  - **RELATIONSHIP_EXPLANATION**: Table relationships and foreign keys
  - **SCHEMA_INFO**: Database structure information
- **Relationship Analyzer**: Visualizes table connections via foreign keys
- Query validation and syntax checking
- SQL explanation in plain English
- Schema analysis and recommendations
- Query history tracking and analytics
- **Model Configuration**: Form-based AI model configuration (Gemini, Groq, OpenAI)

#### **Module 3: Query Executor** (`/api/v1/query-executor`)
- Secure SQL query execution
- Result pagination and formatting
- Query performance metrics
- Safety checks (prevents destructive operations)
- Transaction management

---

## 📁 Project Structure

```
connect_database/
├── backend/                    # FastAPI Backend Application
│   ├── app/
│   │   ├── apis/              # API Modules (3-module architecture)
│   │   │   ├── connection/   # Module 1: Connection Management
│   │   │   ├── query_generation/  # Module 2: AI Query Generation
│   │   │   └── query_executor/   # Module 3: Query Execution
│   │   ├── ai/                # AI/ML Layer (LLM clients)
│   │   ├── core/              # Core configuration & utilities
│   │   └── database.py        # SQLAlchemy configuration
│   ├── tests/                 # Comprehensive test suite (1,703 tests)
│   │   ├── unit/              # Unit tests
│   │   ├── integration/       # Integration tests
│   │   └── functional/        # End-to-end tests
│   ├── data/                  # Data storage (cache, schemas, temp)
│   ├── logs/                   # Application logs
│   ├── main.py                # Application entry point
│   └── requirements.txt       # Python dependencies
│
├── frontend/                   # Next.js Frontend Application
│   ├── src/
│   │   ├── app/               # Next.js App Router pages
│   │   │   ├── page.tsx       # Home (connection form)
│   │   │   ├── model-config/  # Model configuration page
│   │   │   ├── dashboard/     # Database dashboard
│   │   │   └── query-generator/  # Query generator page
│   │   ├── components/        # React components
│   │   ├── contexts/         # React contexts (state management)
│   │   ├── hooks/             # Custom React hooks
│   │   └── types/             # TypeScript definitions
│   ├── public/                # Static assets
│   └── package.json           # Node.js dependencies
│
├── README.md                   # This file (main documentation)
├── backend/README.md           # Backend-specific documentation
├── frontend/README.md          # Frontend-specific documentation
├── Documentation/              # Additional project documentation
│   └── Pytest-Contribution-Guidelines.md
├── Jenkinsfile                 # CI/CD pipeline configuration
├── sonar-project.properties    # SonarQube analysis configuration
├── LICENSE                     # MIT License
└── logs/                       # Application logs (root level)
```

---

## 🚀 Quick Start

### **Prerequisites**
- **Backend**: Python 3.10+, pip/poetry
- **Frontend**: Node.js 18+, npm 8+
- **Optional**: Docker, Docker Compose (for containerized deployment)

### **1. Clone Repository**
```bash
git clone <repository-url>
cd connect_database
```

### **2. Backend Setup**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys and settings (SECRET_KEY, Redis, AI keys, etc.)

# Run development server
python main.py
```

**Backend runs at**: `http://localhost:8000`  
**API Docs**: `http://localhost:8000/docs`

### **3. Frontend Setup**
```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Edit .env.local with your values (e.g., NEXT_PUBLIC_API_URL, analytics IDs)

# Run development server
npm run dev
```

**Frontend runs at**: `http://localhost:3000`

### **4. Application Pages**

Once the frontend is running, you'll have access to:

- **`/`** - Database connection interface (home page)
- **`/model-config`** - AI model configuration (Gemini, Groq, OpenAI)
- **`/dashboard`** - Database management and table browsing
- **`/query-generator`** - AI-powered natural language query interface

### **5. Quick Scripts**
```bash
# Run backend (from root)
./run-backend.sh

# Run frontend (from root)
./run-frontend.sh
```

---

## 💡 Key Features

### **🔌 Universal Database Connectivity**
- **PostgreSQL**: Full support including cloud providers (Neon, Supabase, AWS RDS, Azure)
- **MySQL/MariaDB**: Including SkySQL serverless with port 4080 optimization
- **SQLite**: File upload support with in-memory caching
- **Neo4j**: Graph database support with Cypher query generation
- **Elasticsearch**: Document store integration

### **🤖 AI-Powered Query Generation**
- **Natural Language Processing**: "Show me all users who signed up last month"
- **Intelligent Intent Detection**: Automatically routes queries based on user intent
  - Query execution for data retrieval
  - Relationship explanation with visual diagrams
  - Schema information requests
- **Context-Aware**: Understands database schema and relationships
- **Multi-Provider Support**: Google Gemini (gemini-2.0-flash-exp), Groq (llama-4-maverick-17b), OpenAI with automatic failover
- **Model Configuration UI**: Frontend page (`/model-config`) for configuring AI models
- **Relationship Visualization**: Interactive graph diagrams showing table connections
- **Query Optimization**: Suggests indexes and performance improvements
- **Explanation Engine**: Converts SQL back to plain English
- **Impact Analysis**: Detailed analysis for INSERT/UPDATE operations before execution

### **🔒 Enterprise Security**
- ✅ SSL/TLS automatic detection for cloud databases
- ✅ Secure credential handling (never logged)
- ✅ SQL injection prevention via parameterized queries
- ✅ **Robust SQL Validation**: Uses `sqlglot` for rigorous syntax checking
- ✅ Input validation with Pydantic models
- ✅ CORS configuration with allowed origins
- ✅ Rate limiting (configurable)
- ✅ JWT-ready authentication framework
- ✅ **Client-Side RSA Encryption**: Hybrid encryption ensures credentials are never sent in plaintext
- ✅ [**Security Policy**](SECURITY.md): Comprehensive security architecture documentation

### **📊 Production Features**
- ✅ Structured logging with rotation (10MB, 5 backups)
- ✅ Health check endpoints for Kubernetes/Docker
- ✅ Request/response timing metrics
- ✅ Comprehensive error handling with specific error codes
- ✅ Connection pooling and timeout management
- ✅ Async/await architecture for high concurrency
- ✅ **Redis Caching**: Schema metadata caching with configurable TTL (default: 10 minutes)
- ✅ **Schema Caching**: Automatic schema caching to reduce database load

### **🎨 Modern User Interface**
- ✅ Glass morphism design with smooth animations
- ✅ Responsive layout (mobile, tablet, desktop)
- ✅ Full accessibility (WCAG 2.1 Level AA)
- ✅ Dark mode support
- ✅ Real-time validation and feedback
- ✅ Keyboard navigation
- ✅ Screen reader compatible
- ✅ **Multiple Pages**: Connection, Model Configuration, Dashboard, Query Generator
- ✅ **Relationship Visualization**: Interactive graph diagrams for database relationships
- ✅ **Intent-Based UI**: Dynamic interface that adapts based on user intent

---

## 📖 Documentation

### **Backend Documentation**
- [Backend Setup & Configuration](backend/README.md)
- [API Endpoints Reference](backend/docs/CURRENT_API_ENDPOINTS.json)
- [**Security Architecture**](SECURITY.md)
- Testing: 1703 passing tests • 86% coverage

### **Frontend Documentation**
- [Frontend Setup & Customization](frontend/README.md)
- Component architecture and styling guide
- **Pages**:
  - `/` - Database connection form
  - `/model-config` - AI model configuration interface
  - `/dashboard` - Database dashboard with table browsing
  - `/query-generator` - Natural language query interface with intent detection

### **API Documentation**
When running the backend, visit:
- **Interactive Docs**: `http://localhost:8000/docs` (Swagger UI)
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`

---

## 🔧 Configuration

### **Backend Environment Variables**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `ENVIRONMENT` | Environment mode | `development` | Yes |
| `DEBUG` | Enable debug mode | `true` | Yes |
| `SECRET_KEY` | JWT secret (32+ chars) | - | Yes |
| `GOOGLE_API_KEY` | [DEPRECATED] Google Gemini API key - Use form-based config instead | - | No |
| `GROQ_API_KEY` | [DEPRECATED] Groq API key - Use form-based config instead | - | No |
| `GEMINI_API_KEY` | [DEPRECATED] Gemini API key - Use form-based config instead | - | No |
| `OPENAI_API_KEY` | [DEPRECATED] OpenAI API key - Use form-based config instead | - | No |
| `AI_PROVIDER` | [DEPRECATED] AI provider - Use form-based config instead | `groq` | No |

> **⚠️ Note:** AI/ML environment variables are deprecated. Model configuration should now be set via the `/model-config` page in the frontend. These settings are only used as a fallback when `model_config` is not provided in API requests.
| `ALLOWED_ORIGINS` | CORS origins | `http://localhost:3000` to `3004` | Yes |
| `DATABASE_URL` | SQLAlchemy DB URL | `sqlite:///./users.db` | Yes |
| `REDIS_ENABLED` | Enable Redis caching | `false` | No |
| `REDIS_HOST` | Redis host | `localhost` | No |
| `REDIS_PORT` | Redis port | `6379` | No |
| `REDIS_PASSWORD` | Redis password | - | No |

### **Frontend Environment Variables**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `http://localhost:8000` | Yes |
| `NEXT_PUBLIC_APP_NAME` | Application name | `Database Connection Validator` | No |
| `NEXT_PUBLIC_ENVIRONMENT` | Environment | `development` | No |

---

## 📊 Testing

### **Backend Testing**
```bash
cd backend
source venv/bin/activate

# Run all tests with coverage
pytest --cov=app --cov-report=html --cov-report=term-missing -v

# Run specific test module
pytest tests/unit/test_apis/test_connection/ -v

# View coverage report
open htmlcov/index.html
```

**Test Statistics:**
- ✅ **1703 passing tests**
- ✅ **86% code coverage** (target: 95%)
- ✅ Unit, integration, and functional test suites

### **Frontend Testing**
```bash
cd frontend

# Run tests
npm run test

# Run tests with coverage
npm run test:coverage

# Run tests in watch mode
npm run test:watch
```

---

## 🚀 Production Deployment

### **Option 1: Docker Compose (Recommended)**

Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
      - SECRET_KEY=${SECRET_KEY}
      # AI/ML settings are deprecated - use form-based config instead
      # These are only used as fallback when model_config is not provided
      # - GOOGLE_API_KEY=${GOOGLE_API_KEY}  # Optional (deprecated)
      # - GROQ_API_KEY=${GROQ_API_KEY}  # Optional (deprecated)
    volumes:
      - ./backend/data:/app/data
      - ./backend/logs:/app/logs
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://backend:8000
    depends_on:
      - backend
    restart: unless-stopped
```

```bash
docker-compose up -d
```

### **Option 2: Manual Deployment**

**Backend (with Gunicorn):**
```bash
cd backend
pip install gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000
```

**Frontend (with PM2):**
```bash
cd frontend
npm run build
npm install -g pm2
pm2 start npm --name "database-frontend" -- start
```

### **Option 3: Cloud Platforms**

**Vercel (Frontend)**
```bash
cd frontend
vercel --prod
```

**Railway / Render / Fly.io (Backend)**
- Connect your Git repository
- Set environment variables
- Deploy automatically on push

### **CI/CD Pipeline**

The project includes a Jenkins CI/CD pipeline (`Jenkinsfile`) that automates:
- ✅ Code quality checks (Flake8, Black formatting)
- ✅ SonarQube code analysis
- ✅ Automated testing with 85% coverage requirement
- ✅ Docker-based deployment to Hetzner server
- ✅ Post-deployment health checks

**Pipeline Stages:**
1. Checkout & Setup
2. SonarQube Analysis
3. Install Dependencies
4. Code Quality Check (Flake8, Black)
5. Run Unit Tests (with coverage reporting)
6. Deploy to Production
7. Post-Deployment Health Check

### **Production Checklist**

- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Generate strong `SECRET_KEY` (32+ characters)
- [ ] Configure `ALLOWED_ORIGINS` for your domain
- [ ] Set up SSL/TLS certificates
- [ ] Configure database backups
- [ ] Set up log aggregation (e.g., ELK Stack, Datadog)
- [ ] Configure monitoring (e.g., Prometheus, Grafana)
- [ ] Set up error tracking (e.g., Sentry)
- [ ] Configure rate limiting
- [ ] Enable CDN for frontend assets
- [ ] Set up CI/CD pipeline (Jenkinsfile included)
- [ ] Configure database connection pooling
- [ ] Test disaster recovery procedures

---

## 🔍 Monitoring & Observability

### **Health Check Endpoints**

```bash
# Basic health check
curl http://localhost:8000/health

# Response:
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "timestamp": 1705404123.456
}
```

### **Logging**

Structured logs are written to:
- `backend/logs/app.log` - Application logs
- `backend/logs/error.log` - Error-only logs

**Log Format:**
```json
{
  "timestamp": "2024-01-16T10:30:00Z",
  "level": "INFO",
  "module": "app.apis.connection",
  "message": "Database connection successful",
  "request_id": "abc123",
  "duration_ms": 150.5
}
```

### **Metrics**

All responses include `X-Process-Time` header for performance tracking.

---

## 🛡️ Security Best Practices

### **For Production Deployments**

1. **Environment Variables**: Never commit `.env` files
2. **API Keys**: Rotate regularly, use secrets management (AWS Secrets Manager, Vault)
3. **Database Credentials**: Use IAM roles instead of passwords where possible
4. **HTTPS Only**: Enforce SSL/TLS in production
5. **Rate Limiting**: Implement per-IP rate limiting
6. **Input Validation**: All inputs validated via Pydantic schemas
7. **SQL Injection**: Always use parameterized queries
8. **CORS**: Restrict to specific domains
9. **Logging**: Never log sensitive data (passwords, tokens)
10. **Updates**: Regularly update dependencies for security patches

### **Security Headers**

Configure in reverse proxy (Nginx/Apache):
```nginx
add_header X-Frame-Options "SAMEORIGIN";
add_header X-Content-Type-Options "nosniff";
add_header X-XSS-Protection "1; mode=block";
add_header Strict-Transport-Security "max-age=31536000";
```

---

## 🎯 Use Cases

### **1. Database Migration Validation**
Quickly test connectivity to new database servers before migration.

### **2. Data Analyst Workflows**
Non-technical users can query databases using natural language.

### **3. Multi-Cloud Database Management**
Manage connections across AWS RDS, Azure SQL, Google Cloud SQL from one interface.

### **4. Developer Onboarding**
New team members can explore database schema without SQL expertise.

### **5. Database Health Monitoring**
Continuous connection testing for uptime monitoring.

### **6. Schema Documentation**
Automatically generate schema documentation with AI explanations.

### **7. Model Configuration Management**
Configure AI models (Gemini, Groq, OpenAI) via user-friendly interface without environment variables.

### **8. Relationship Analysis**
Visualize and understand complex database relationships through interactive graph diagrams.

---

## 🐛 Troubleshooting

### **Backend Issues**

**Problem**: Module import errors
```bash
# Solution: Set PYTHONPATH
export PYTHONPATH=$(pwd)
```

**Problem**: Database connection timeout
```bash
# Solution: Increase timeout in .env
DEFAULT_CONNECTION_TIMEOUT=30
```

**Problem**: API key errors
```bash
# Solution: Verify API keys are set
echo $GOOGLE_API_KEY
echo $GROQ_API_KEY
```

### **Frontend Issues**

**Problem**: API connection refused
```bash
# Solution: Verify backend is running and NEXT_PUBLIC_API_URL is correct
curl http://localhost:8000/health
```

**Problem**: Build errors
```bash
# Solution: Clear cache and reinstall
rm -rf .next node_modules
npm install
npm run build
```

---

## 📈 Performance Optimization

### **Backend**

1. **Connection Pooling**: Configure in `settings.py`
2. **Caching**: Redis enabled for schema metadata caching (10-minute TTL)
3. **Schema Caching**: Automatic schema caching to reduce database load
4. **Async Operations**: All I/O operations use async/await
5. **Query Optimization**: Limit result sets, use pagination
6. **Database Indexing**: Create indexes on frequently queried columns

### **Frontend**

1. **Code Splitting**: Automatic with Next.js
2. **Image Optimization**: Use Next.js Image component
3. **Lazy Loading**: Components loaded on demand
4. **Bundle Analysis**: `npm run analyze`
5. **CDN**: Deploy static assets to CDN

---

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

### **Development Workflow**

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/amazing-feature`
3. **Make** your changes
4. **Test** thoroughly: `pytest` (backend), `npm test` (frontend)
5. **Commit** with conventional commits: `feat: add new feature`
6. **Push** to your fork: `git push origin feature/amazing-feature`
7. **Create** a Pull Request

### **Commit Message Format**

```
<type>[optional scope]: <description>

[optional body]

[optional footer]
```

**Types**: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`, `revert`

**Example**:
```
feat(query-generation): add support for complex JOIN queries

- Implemented multi-table JOIN detection
- Added unit tests for JOIN scenarios
- Updated documentation

Closes #123
```

### **Code Quality Standards**

- ✅ **Backend**: Black, isort, mypy, pytest, Flake8
- ✅ **Frontend**: ESLint, Prettier, TypeScript strict mode
- ✅ **Documentation**: Update README for new features
- ✅ **Tests**: Maintain 85%+ coverage (enforced in CI/CD)
- ✅ **Code Analysis**: SonarQube integration for code quality metrics
- ✅ **CI/CD**: Automated quality checks in Jenkins pipeline

---

## 📝 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

## 👥 Support & Community

### **Getting Help**

- 📖 **Documentation**: Check README files and API docs
- 🐛 **Bug Reports**: Open an issue with reproduction steps
- 💡 **Feature Requests**: Open an issue with use case details
- 💬 **Discussions**: Use GitHub Discussions for questions

### **Professional Support**

For enterprise support, custom development, or consulting services, please contact the development team.

---

## 🗺️ Roadmap

### **Version 1.1.0** (Q2 2025)
- [x] Redis caching for schema metadata (✅ Implemented)
- [ ] Redis caching for query results
- [ ] Real-time query execution streaming
- [ ] Advanced query builder UI
- [ ] Query scheduling and automation

### **Version 1.2.0** (Q3 2025)
- [ ] Multi-user authentication with roles
- [ ] Saved connection management
- [ ] Query templates library
- [ ] Export results (CSV, JSON, Excel)

### **Version 2.0.0** (Q4 2025)
- [ ] GraphQL API support
- [ ] MongoDB and DynamoDB support
- [ ] Advanced analytics dashboard
- [ ] Webhook integrations
- [ ] API rate limiting UI

---

## 🎓 Technology Choices & Rationale

### **Why FastAPI?**
- **Performance**: Async-first design for high concurrency
- **Type Safety**: Automatic validation with Pydantic
- **Documentation**: Auto-generated OpenAPI docs
- **Modern**: Python 3.10+ features (type hints, async/await)

### **Why Next.js?**
- **SSR/SSG**: Server-side rendering for better SEO and performance
- **React 18**: Latest React features (concurrent rendering, suspense)
- **TypeScript**: Type safety across the entire frontend
- **Developer Experience**: Hot reload, fast refresh, excellent tooling

### **Why Tailwind CSS?**
- **Utility-First**: Rapid UI development
- **Consistency**: Design system built-in
- **Performance**: Purges unused CSS in production
- **Customization**: Highly configurable

### **Why Multiple AI Providers?**
- **Redundancy**: Fallback if one provider has issues
- **Cost Optimization**: Choose based on pricing
- **Feature Comparison**: Different strengths (Gemini for complex queries, Groq for speed)

---

## 📊 Project Statistics

- **Total Lines of Code**: ~25,000+
- **Backend Tests**: 1,703 passing (86% coverage, target: 95%)
- **API Endpoints**: 30 endpoints (27 module endpoints + 3 system endpoints)
  - Connection Management: 17 endpoints
  - Query Generation: 10 endpoints
  - Query Executor: 1 endpoint
  - System: 3 endpoints (health, root, docs)
- **Supported Databases**: 5 (PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch)
- **AI Providers**: 3 (Google Gemini, Groq, OpenAI)
- **Frontend Pages**: 4 (Connection, Model Config, Dashboard, Query Generator)
- **Dependencies**: 60+ backend, 70+ frontend
- **Response Time**: <200ms average (query generation ~2-5s with AI)
- **Redis Caching**: Enabled for schema metadata (10-minute TTL)
- **CI/CD**: Jenkins pipeline with automated testing and deployment
- **Code Quality**: SonarQube integration, Flake8 linting, Black formatting

---

## 🌟 Star History

If this project helps you, please consider giving it a ⭐️!

---

## 📞 Contact

- **Project Repository**: [GitHub](https://github.com/yourusername/connect_database)
- **Issues**: [GitHub Issues](https://github.com/yourusername/connect_database/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/connect_database/discussions)

---

**Built with ❤️ by developers, for developers**

*Making database interactions intelligent, secure, and accessible to everyone.*

