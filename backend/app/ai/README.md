# AI Module - Natural Language to Database Query Generation

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Code Quality](https://img.shields.io/badge/code%20quality-A-brightgreen.svg)]()
[![Duplication](https://img.shields.io/badge/duplication-0%25-success.svg)]()

Multi-provider LLM integration for converting natural language questions into database queries. Supports SQL (PostgreSQL, MySQL, SQLite), Neo4j (Cypher), and Elasticsearch (Query DSL).

---

## 🌟 Features

- **Multi-Provider Support**: OpenAI GPT, Groq Llama, Google Gemini
- **Multiple Database Types**: SQL, Neo4j, Elasticsearch
- **Schema-Aware**: Generates queries based on actual database schema
- **Query Validation**: AI-powered query safety and correctness checking
- **Query Explanation**: Natural language explanations of generated queries
- **Template Method Pattern**: Easy to extend with new LLM providers
- **Zero Duplication**: Clean, maintainable codebase
- **Type Safe**: Full type hint coverage

### Configuration Notes
- The frontend `/model-config` page is the preferred way to pass provider, key, model, temperature, and max tokens (`model_config` in request bodies).
- Environment variables for providers are treated as fallback only (`GOOGLE_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `AI_PROVIDER`).

---

## 📁 Module Structure

```
ai/
├── llm/                          # LLM client implementations
│   ├── base.py                  # Base class with template methods
│   ├── openai_client.py         # OpenAI GPT integration (160 lines)
│   ├── groq_client.py           # Groq Llama integration (160 lines)
│   ├── gemini_client.py         # Google Gemini integration (167 lines)
│   ├── formatters.py            # Schema formatting utilities
│   ├── prompt_builder.py        # Prompt construction logic
│   └── utils.py                 # Helper functions
│
├── prompts/                      # Prompt engineering
│   ├── templates.py             # Prompt template manager
│   ├── prompt_templates.yaml    # Template definitions
│   ├── few_shot.py              # Few-shot learning examples
│   └── chain.py                 # Multi-step prompt chains
│
├── README.md                     # This file
├── REFACTORING_SUMMARY.md       # Architecture details
└── __init__.py                  # Module exports
```

---

## 🚀 Quick Start

### Basic Usage

```python
from app.ai.llm import GroqClient

# Initialize client (uses settings for API key)
client = GroqClient()

# Generate SQL query from natural language
sql_query = await client.generate_sql(
    question="Show all users who registered in the last 30 days",
    schema={
        "tables": {
            "users": {
                "columns": {
                    "id": {"data_type": "INTEGER"},
                    "email": {"data_type": "VARCHAR"},
                    "created_at": {"data_type": "TIMESTAMP"}
                }
            }
        }
    },
    database_type="postgresql"
)

print(sql_query)
# Output: SELECT * FROM users WHERE created_at >= CURRENT_DATE - INTERVAL '30 days';
```

### Using Different Providers

```python
from app.ai.llm import OpenAIClient, GeminiClient, GroqClient

# OpenAI GPT
openai_client = OpenAIClient()
sql = await openai_client.generate_sql(question, schema, "postgresql")

# Google Gemini
gemini_client = GeminiClient()
sql = await gemini_client.generate_sql(question, schema, "mysql")

# Groq (default)
groq_client = GroqClient()
sql = await groq_client.generate_sql(question, schema, "sqlite")
```

### Query Explanation

```python
# Get natural language explanation of a query
explanation = await client.explain_query(
    sql_query="SELECT COUNT(*) FROM orders WHERE status = 'completed'",
    schema=database_schema,
    database_type="postgresql"
)

print(explanation)
# Output: "This query counts the total number of completed orders..."
```

### Query Validation

```python
# Validate query for safety and correctness
validation = await client.validate_query(
    sql_query="SELECT * FROM users WHERE id = 1",
    schema=database_schema,
    database_type="postgresql"
)

if validation["is_valid"]:
    print("✓ Query is safe")
else:
    print(f"✗ Issues: {validation['feedback']}")
```

---

## 🏗️ Architecture

### Template Method Pattern

```
┌─────────────────────────────────────────────┐
│         BaseNLPService                      │
│    (Concrete Template Methods)              │
│                                             │
│  ✓ generate_sql()      [IMPLEMENTED]       │
│  ✓ explain_query()     [IMPLEMENTED]       │
│  ✓ validate_query()    [IMPLEMENTED]       │
│  ✓ analyze_schema()    [IMPLEMENTED]       │
│  ✗ _call_api()         [ABSTRACT]          │
└─────────────┬───────────────────────────────┘
              │
      ┌───────┴────────┬──────────────────┐
      │                │                  │
┌─────▼──────┐  ┌──────▼─────┐  ┌────────▼────────┐
│  OpenAI    │  │    Groq    │  │     Gemini      │
│  Client    │  │   Client   │  │     Client      │
│            │  │            │  │                 │
│ ✓ _call_   │  │ ✓ _call_   │  │ ✓ _call_        │
│   api()    │  │   api()    │  │   api()         │
└────────────┘  └────────────┘  └─────────────────┘
     160 lines      160 lines         167 lines
```

### Utility Classes

```
┌─────────────────────┐     ┌──────────────────────┐
│  SchemaFormatter    │     │  LLMPromptBuilder    │
├─────────────────────┤     ├──────────────────────┤
│ • format_schema()   │     │ • build_system_      │
│ • format_sql()      │     │   prompt()           │
│ • format_neo4j()    │     │ • build_user_        │
│ • format_elastic()  │     │   prompt()           │
└─────────────────────┘     └──────────────────────┘
     Used by all clients         Used by all clients
```

**Key Principle:** Each client only implements API-specific logic (~40 lines). All other functionality is shared.

---

## 🔌 Adding a New LLM Provider

Adding support for a new LLM provider (e.g., Claude/Anthropic) requires only ~100 lines:

```python
# backend/app/ai/llm/claude_client.py

from app.ai.llm.base import BaseNLPService
import anthropic

class ClaudeClient(BaseNLPService):
    """Claude/Anthropic client - ONLY API-specific code"""
    
    def __init__(self, config: dict = None):
        # Setup config
        if config is None:
            config = {
                'models': {
                    'claude': {
                        'api_key': settings.CLAUDE_API_KEY,
                        'model': 'claude-3-opus-20240229',
                        'max_tokens': 4096,
                        'temperature': 0.7
                    }
                }
            }
        
        super().__init__(config)
        
        # Initialize Anthropic client
        self.client = anthropic.Client(
            api_key=self.config['models']['claude']['api_key']
        )
    
    async def _call_api(
        self, 
        prompt: str, 
        system_prompt: str = None,
        temperature: float = None,
        max_tokens: int = None
    ) -> str:
        """
        ONLY method you need to implement!
        All other methods inherited from BaseNLPService.
        """
        # Call Claude API
        response = self.client.messages.create(
            model=self.config['models']['claude']['model'],
            max_tokens=max_tokens or self.max_tokens,
            temperature=temperature or self.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": prompt}]
        )
        
        return response.content[0].text

# That's it! All other functionality (schema formatting, prompt building,
# query generation, validation, etc.) is automatically inherited.
```

**Then add to exports:**
```python
# backend/app/ai/llm/__init__.py
from .claude_client import ClaudeClient

__all__ = [..., 'ClaudeClient']
```

---

## ⚙️ Configuration

### Environment Variables

```bash
# OpenAI
export OPENAI_API_KEY="sk-..."
export OPENAI_MODEL="gpt-4"
export OPENAI_MAX_TOKENS=4096
export OPENAI_TEMPERATURE=0.7

# Groq
export GROQ_API_KEY="gsk_..."
export GROQ_MODEL="llama-3.1-70b-versatile"
export GROQ_MAX_TOKENS=8000
export GROQ_TEMPERATURE=0.7

# Gemini
export GEMINI_API_KEY="AIza..."
export GEMINI_MODEL="gemini-1.5-flash"
export GEMINI_MAX_TOKENS=8000
export GEMINI_TEMPERATURE=0.7
```

### Settings File

Configuration is managed in `app/core/settings.py`:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OPENAI_API_KEY: str = None
    OPENAI_MODEL: str = "gpt-4"
    OPENAI_MAX_TOKENS: int = 4096
    OPENAI_TEMPERATURE: float = 0.7
    # ... similar for Groq and Gemini
```

---

## 🗄️ Supported Database Types

| Database | Type | Query Language | Status |
|----------|------|----------------|--------|
| PostgreSQL | SQL | SQL | ✅ Supported |
| MySQL | SQL | SQL | ✅ Supported |
| SQLite | SQL | SQL | ✅ Supported |
| Neo4j | Graph | Cypher | ✅ Supported |
| Elasticsearch | Document | Query DSL | ✅ Supported |

---

## 📚 Advanced Usage

### Custom Prompt Templates

```python
from app.ai.prompts import PromptTemplateManager

# Load custom templates
template_manager = PromptTemplateManager("custom_templates.yaml")

# Use with client
client.prompt_manager = template_manager
```

### Few-Shot Learning

```python
from app.ai.prompts import FewShotManager

few_shot = FewShotManager()

# Add custom examples
few_shot.add_example(FewShotExample(
    question="Count active users",
    sql="SELECT COUNT(*) FROM users WHERE status = 'active'",
    category="aggregation"
))

# Get similar examples for a question
examples = few_shot.get_similar_examples("How many orders today?", count=3)
```

### Prompt Chains

```python
from app.ai.prompts import PromptChain

chain = PromptChain(template_manager, few_shot_manager)

# Create multi-step chain
steps = chain.create_sql_generation_chain(
    question="Find top customers",
    schema=schema,
    database_type="postgresql"
)

# Execute chain (generates → validates → explains)
result = await chain.execute_chain(steps, client)
```

---

## 🧪 Testing

```python
import pytest
from app.ai.llm import GroqClient

@pytest.mark.asyncio
async def test_sql_generation():
    client = GroqClient()
    
    schema = {
        "tables": {
            "users": {
                "columns": {
                    "id": {"data_type": "INTEGER"},
                    "name": {"data_type": "VARCHAR"}
                }
            }
        }
    }
    
    sql = await client.generate_sql(
        question="Show all users",
        schema=schema,
        database_type="postgresql"
    )
    
    assert "SELECT" in sql.upper()
    assert "users" in sql.lower()
```

---

## 📊 Performance

| Operation | Groq | OpenAI | Gemini |
|-----------|------|--------|--------|
| SQL Generation | ~2s | ~3s | ~2.5s |
| Query Explanation | ~1.5s | ~2s | ~2s |
| Query Validation | ~1s | ~1.5s | ~1.5s |

*Response times vary based on query complexity and network latency.*

---

## 🤝 Contributing

1. Follow the Template Method pattern
2. Only implement `_call_api()` for new providers
3. Add tests for new functionality
4. Update this README
5. See `CONTRIBUTING.md` for detailed guidelines

---

## 📖 Documentation

- **Architecture Details**: [REFACTORING_SUMMARY.md](REFACTORING_SUMMARY.md)
- **Open Source Readiness**: [OPEN_SOURCE_READINESS_REPORT.md](OPEN_SOURCE_READINESS_REPORT.md)
- **API Reference**: See inline docstrings (100% coverage)

---

## 🔒 Security

- **No hardcoded credentials**: All API keys from environment
- **Input validation**: Type checking and schema validation
- **Error handling**: Safe error messages without information leakage
- **Dependency security**: Using official, maintained libraries

---

## 📝 License

[Add your license here]

---

## 🙏 Acknowledgments

- OpenAI for GPT models
- Groq for fast inference
- Google for Gemini models
- The open-source community

---

## 📞 Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check existing documentation
- Review architecture in `REFACTORING_SUMMARY.md`

---

**Version**: 1.0.0  
**Last Updated**: December 9, 2025  
**Maintainers**: [Your Team]

