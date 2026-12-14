"""
Custom exceptions for the AI Agent service.
"""


class AgentServiceError(Exception):
    """Base exception for all agent service errors."""

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class AgentExecutionError(AgentServiceError):
    """Raised when agent execution fails."""


class AgentTimeoutError(AgentServiceError):
    """Raised when agent execution times out."""


class ToolCallingUnsupportedError(AgentServiceError):
    """Raised when the model does not support tool calling."""

    def __init__(self, message, details=None):
        super().__init__(message, details)
        self.model = details.get('model') if details else None


class AgentConfigurationError(AgentServiceError):
    """Raised when agent is misconfigured."""