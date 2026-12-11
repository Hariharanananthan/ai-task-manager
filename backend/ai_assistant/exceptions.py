"""Custom exceptions for the AI Assistant LLM service."""


class OllamaServiceError(Exception):
    """Base exception for all Ollama service errors."""

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class OllamaConnectionError(OllamaServiceError):
    """Raised when the Ollama server cannot be reached."""


class OllamaModelUnavailableError(OllamaServiceError):
    """Raised when the requested model is not available on the Ollama server."""


class OllamaTimeoutError(OllamaServiceError):
    """Raised when an Ollama request times out."""
