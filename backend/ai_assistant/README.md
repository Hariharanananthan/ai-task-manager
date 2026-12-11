# AI Assistant (Ollama + LangChain) Integration

## Overview

The `ai_assistant` Django app provides a reusable, clean-architecture LLM service
backed by a locally running Ollama server. No external paid API, RAG, vector
database, chatbot endpoint, or frontend changes are included in Phase 1.

## Architecture

```
ai_assistant/
├── exceptions.py          # Custom exceptions (OllamaServiceError, etc.)
├── services/
│   ├── llm_provider.py    # Abstract LLMProvider interface
│   ├── ollama_service.py  # Concrete Ollama implementation (langchain-ollama)
│   └── llm_service.py     # High-level application service
├── management/
│   └── commands/
│       └── test_ollama.py # Django management command to verify connectivity
├── tests.py               # Unit tests with mocked LLM responses
├── apps.py
├── models.py              # Reserved for future extension (no models in Phase 1)
└── migrations/
```

- `LLMProvider` (abstract): defines the contract (`generate`, `is_available`,
  `list_available_models`, `is_model_available`).
- `OllamaService` (concrete): wraps `langchain_ollama.ChatOllama` for text
  generation and the raw `ollama` client for model listing/health checks.
- `LLMService`: application-layer service depending only on `LLMProvider`,
  making it trivial to mock or swap providers.

## Configuration

All settings are read from environment variables (loaded via `python-dotenv`
from a `.env` file; see `backend/.env.example`). Nothing is hardcoded.

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server address |
| `OLLAMA_MODEL` | `qwen2.5:1.5b` | Lightweight model suited to low-spec laptops |
| `OLLAMA_TEMPERATURE` | `0` | Sampling temperature |
| `OLLAMA_TIMEOUT` | `60` | Request timeout in seconds |

## Dependencies

Added to `backend/requirements.txt`:
- `langchain-ollama==0.1.3`
- `langchain-core==0.3.0`
- `ollama==0.3.0`
- `python-dotenv==1.0.1`

Install with:

```
cd backend
pip install -r requirements.txt
```

## Usage

### Management command (connectivity + generation test)

```
cd backend
python manage.py test_ollama
python manage.py test_ollama --model qwen2.5:1.5b --prompt "Say hello in one word."
python manage.py test_ollama --no-generate
```

### In Python code

```python
from ai_assistant.services.ollama_service import OllamaService
from ai_assistant.services.llm_service import LLMService
from django.conf import settings

provider = OllamaService(
    base_url=settings.OLLAMA_BASE_URL,
    model=settings.OLLAMA_MODEL,
    temperature=settings.OLLAMA_TEMPERATURE,
    timeout=settings.OLLAMA_TIMEOUT,
)
service = LLMService(provider=provider)

# Health check
report = service.health_check()
print(report)  # {'server_available': True, 'model_available': True, ...}

# Generate a response
answer = service.generate_response("Summarize this task in one sentence.")
```

## Exception handling

- `OllamaConnectionError` — server unreachable
- `OllamaModelUnavailableError` — requested model not found (hint: `ollama pull <model>`)
- `OllamaTimeoutError` — request exceeded `OLLAMA_TIMEOUT`
- `OllamaServiceError` — base / other Ollama errors

## Testing

Run the app's unit tests (fully mocked, no Ollama server required):

```
cd backend
python manage.py test ai_assistant
```

## Notes

- Phase 1 intentionally includes no chatbot API, no RAG, no ChromaDB, no
  AI agents, and no frontend changes. Existing TaskFlow functionality is
  preserved.
