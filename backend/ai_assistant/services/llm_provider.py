"""Abstract interface for LLM providers, enabling clean architecture and testability."""

from abc import ABC, abstractmethod
from typing import List, Optional


class LLMProvider(ABC):
    """Abstract base class defining the contract for any LLM provider."""

    @abstractmethod
    def generate(self, prompt: str, temperature: Optional[float] = None) -> str:
        """Generate a completion for the given prompt."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the LLM backend is reachable and responsive."""

    @abstractmethod
    def list_available_models(self) -> List[str]:
        """Return the list of model names available on the backend."""

    @abstractmethod
    def is_model_available(self, model_name: str) -> bool:
        """Return True if the given model is available on the backend."""
