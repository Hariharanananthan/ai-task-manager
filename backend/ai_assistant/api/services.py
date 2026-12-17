"""
Chat API Service Layer.

Contains business logic for the chat endpoint, keeping views thin.
Handles agent execution, error mapping, and logging.
"""

import logging
from typing import Any, Dict, Optional

from ai_assistant.agent import AgentService, create_agent_service
from ai_assistant.agent.exceptions import (
    AgentExecutionError,
    AgentTimeoutError,
)
from team.models import TeamMember

logger = logging.getLogger(__name__)


class ChatServiceError(Exception):
    """Base exception for chat service errors."""

    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class ChatService:
    """
    Service layer for chat API operations.

    Encapsulates agent execution, error handling, and logging.
    """

    # Maximum message length (configurable via settings)
    MAX_MESSAGE_LENGTH = 4000

    def __init__(self, agent: Optional[AgentService] = None):
        """
        Initialize chat service.

        Args:
            agent: Pre-configured AgentService instance. If None, creates default.
        """
        self._agent = agent

    @property
    def agent(self) -> AgentService:
        """Lazy-load or return configured agent."""
        if self._agent is None:
            self._agent = create_agent_service()
        return self._agent

    def process_message(
        self,
        message: str,
        employee: TeamMember,
    ) -> Dict[str, Any]:
        """
        Process a chat message through the AI agent.

        Args:
            message: User's natural language message.
            employee: Authenticated TeamMember from request.user.

        Returns:
            Dict with keys: success, answer, tool_calls, execution_time_ms

        Raises:
            ChatServiceError: For various error conditions.
        """
        # Log request (without sensitive data)
        logger.info(
            'Processing chat request',
            extra={
                'employee_id': employee.id,
                'employee_email': employee.email,
                'message_length': len(message),
            },
        )

        try:
            result = self.agent.run(message, employee)

            if not result.success:
                logger.warning(
                    'Agent returned error',
                    extra={
                        'employee_id': employee.id,
                        'error': result.error,
                    },
                )
                raise ChatServiceError(
                    message=result.answer or 'Agent execution failed.',
                    status_code=400,
                    details={'agent_error': result.error},
                )

            logger.info(
                'Chat request completed successfully',
                extra={
                    'employee_id': employee.id,
                    'tool_calls_count': len(result.tool_calls),
                    'execution_time_ms': result.execution_time_ms,
                },
            )

            return {
                'success': True,
                'answer': result.answer,
                'tool_calls': result.tool_calls,
                'execution_time_ms': result.execution_time_ms,
            }

        except AgentTimeoutError as e:
            logger.warning(
                'Agent execution timed out',
                extra={
                    'employee_id': employee.id,
                    'timeout': self.agent.timeout,
                },
            )
            raise ChatServiceError(
                message='Request timed out. Please try a simpler question.',
                status_code=504,
                details={'timeout_seconds': self.agent.timeout},
            ) from e

        except AgentExecutionError as e:
            logger.error(
                'Agent execution failed',
                extra={
                    'employee_id': employee.id,
                    'error': str(e),
                },
                exc_info=True,
            )
            raise ChatServiceError(
                message='AI assistant encountered an error. Please try again.',
                status_code=500,
                details={'error': str(e)},
            ) from e

        except ChatServiceError:
            raise

        except Exception as e:
            logger.exception(
                'Unexpected error in chat service',
                extra={'employee_id': employee.id},
            )
            raise ChatServiceError(
                message='An unexpected error occurred. Please try again.',
                status_code=500,
            ) from e


def get_chat_service() -> ChatService:
    """Factory function to get a configured ChatService instance."""
    return ChatService()