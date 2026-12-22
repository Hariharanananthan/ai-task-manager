"""Concrete LLM provider implementation backed by a local Ollama server."""

from typing import List, Optional, Sequence

import ollama
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_ollama import ChatOllama

from ai_assistant.exceptions import (
    OllamaConnectionError,
    OllamaModelUnavailableError,
    OllamaServiceError,
    OllamaTimeoutError,
)
from .llm_provider import LLMProvider


class OllamaService(LLMProvider):
    """Ollama-backed LLM provider using langchain-ollama."""

    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = 0.0,
        timeout: int = 60,
    ):
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self._llm = None

    @property
    def llm(self) -> ChatOllama:
        """Lazily construct and cache the langchain ChatOllama client."""
        if self._llm is None:
            self._llm = ChatOllama(
                base_url=self.base_url,
                model=self.model,
                temperature=self.temperature,
                timeout=self.timeout,
            )
        return self._llm

    def _client(self):
        """Return a raw ollama.Client for administrative calls (model listing)."""
        return ollama.Client(host=self.base_url)

    def generate(self, prompt: str, temperature: Optional[float] = None) -> str:
        """Generate a completion for the given prompt using the configured model."""
        return self.generate_messages([HumanMessage(content=prompt)], temperature=temperature)

    def generate_messages(
        self,
        messages: Sequence[BaseMessage],
        temperature: Optional[float] = None,
    ) -> str:
        """Generate a completion for a sequence of LangChain messages."""
        try:
            llm = self.llm
            if temperature is not None:
                llm.temperature = temperature
            response = llm.invoke(list(messages))
            return response.content
        except OllamaServiceError:
            raise
        except ollama.ResponseError as exc:
            status_code = getattr(exc, 'status_code', None) or getattr(
                exc, 'status_code', 0
            )
            if status_code == 404 or 'not found' in str(exc).lower():
                raise OllamaModelUnavailableError(
                    f"Model '{self.model}' is not available on Ollama server {self.base_url}.",
                    details={'model': self.model, 'base_url': self.base_url},
                ) from exc
            raise OllamaServiceError(
                f"Ollama API error: {exc}",
                details={'model': self.model, 'base_url': self.base_url},
            ) from exc
        except TimeoutError as exc:
            raise OllamaTimeoutError(
                f"Ollama request timed out after {self.timeout}s.",
                details={'model': self.model, 'base_url': self.base_url, 'timeout': self.timeout},
            ) from exc
        except (ConnectionError, OSError) as exc:
            raise OllamaConnectionError(
                f"Cannot connect to Ollama server at {self.base_url}.",
                details={'model': self.model, 'base_url': self.base_url},
            ) from exc
        except Exception as exc:
            raise OllamaServiceError(
                f"Unexpected Ollama error: {exc}",
                details={'model': self.model, 'base_url': self.base_url},
            ) from exc

    def is_available(self) -> bool:
        """Return True if the Ollama server is reachable and responding."""
        try:
            self.list_available_models()
            return True
        except OllamaServiceError:
            return False

    def list_available_models(self) -> List[str]:
        """Return the list of model names available on the Ollama server."""
        try:
            client = self._client()
            data = client.list()
            models = data.get('models', [])
            names = []
            for entry in models:
                name = entry.get('name') or entry.get('model')
                if name:
                    names.append(name)
            return names
        except TimeoutError as exc:
            raise OllamaTimeoutError(
                f"Ollama model listing timed out after {self.timeout}s.",
                details={'base_url': self.base_url, 'timeout': self.timeout},
            ) from exc
        except (ConnectionError, OSError) as exc:
            raise OllamaConnectionError(
                f"Cannot connect to Ollama server at {self.base_url}.",
                details={'base_url': self.base_url},
            ) from exc
        except Exception as exc:
            raise OllamaServiceError(
                f"Failed to list Ollama models: {exc}",
                details={'base_url': self.base_url},
            ) from exc

    def is_model_available(self, model_name: str) -> bool:
        """Return True if the given model is available on the Ollama server."""
        try:
            available = self.list_available_models()
        except OllamaServiceError:
            return False
        return any(
            m == model_name or m.startswith(model_name + ':') for m in available
        )
