"""High-level LLM service orchestrating provider calls with consistent error handling."""

from typing import Optional, Sequence

from langchain_core.messages import BaseMessage

from ai_assistant.exceptions import OllamaServiceError
from .llm_provider import LLMProvider


class LLMService:
    """Application-layer service that exposes LLM capabilities to callers.

    Depends only on the abstract LLMProvider interface, making it easy to swap
    or mock the underlying provider without changing consumers.
    """

    def __init__(self, provider: LLMProvider):
        self.provider = provider

    def generate_response(self, prompt: str, temperature: Optional[float] = None) -> str:
        """Generate an LLM response for the given prompt."""
        if not prompt or not prompt.strip():
            raise ValueError("Prompt must not be empty.")
        return self.provider.generate(prompt, temperature=temperature)

    def generate_chat_response(
        self,
        messages: Sequence[BaseMessage],
        temperature: Optional[float] = None,
    ) -> str:
        """Generate an LLM response from a sequence of LangChain conversation messages."""
        if not messages:
            raise ValueError("Messages must not be empty.")
        if hasattr(self.provider, 'generate_messages'):
            return self.provider.generate_messages(messages, temperature=temperature)
        formatted = '\n'.join(
            f"{getattr(msg, 'type', 'user')}: {msg.content}" for msg in messages
        )
        return self.provider.generate(formatted, temperature=temperature)

    def health_check(self) -> dict:
        """Return a health-report dict describing server and model availability."""
        server_available = self.provider.is_available()
        model_available = False
        available_models: list = []
        if server_available:
            try:
                available_models = self.provider.list_available_models()
                model_available = self.provider.is_model_available(self.provider.model)
            except OllamaServiceError:
                available_models = []
        return {
            'server_available': server_available,
            'model_available': model_available,
            'configured_model': self.provider.model,
            'available_models': available_models,
            'base_url': self.provider.base_url,
        }
