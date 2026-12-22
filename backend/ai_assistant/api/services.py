"""
Chat API Service Layer.

Contains business logic for the chat endpoint, keeping views thin.
Handles conversation memory loading, agent execution, turn persistence,
error mapping, and logging.
"""

import logging
from typing import Any, Dict, Optional

from ai_assistant.agent import AgentService, create_agent_service
from ai_assistant.agent.exceptions import (
    AgentExecutionError,
    AgentTimeoutError,
)
from ai_assistant.services.memory_service import (
    ConversationAccessDeniedError,
    ConversationMemoryService,
    ConversationNotFoundError,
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

    Encapsulates memory retrieval, agent execution, turn persistence,
    error handling, and logging.
    """

    MAX_MESSAGE_LENGTH = 4000

    def __init__(
        self,
        agent: Optional[AgentService] = None,
        memory_service: Optional[ConversationMemoryService] = None,
    ):
        self._agent = agent
        self._memory_service = memory_service

    @property
    def agent(self) -> AgentService:
        """Lazy-load or return configured agent."""
        if self._agent is None:
            self._agent = create_agent_service()
        return self._agent

    @property
    def memory_service(self) -> ConversationMemoryService:
        """Lazy-load or return configured memory service."""
        if self._memory_service is None:
            self._memory_service = ConversationMemoryService()
        return self._memory_service

    def process_message(
        self,
        message: str,
        employee: TeamMember,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a chat message through the AI agent with persistent sliding-window memory.

        Args:
            message: User's natural language message.
            employee: Authenticated TeamMember from request.user.
            conversation_id: Optional UUID string of an existing conversation.

        Returns:
            Dict with keys: success, conversation_id, conversation_title,
            answer, tool_calls, execution_time_ms.
        """
        logger.info(
            'Processing chat request',
            extra={
                'employee_id': employee.id,
                'employee_email': employee.email,
                'has_conversation_id': bool(conversation_id),
                'message_length': len(message),
            },
        )

        conversation = None
        history = []

        if conversation_id:
            try:
                conversation = self.memory_service.get_conversation_for_employee(
                    conversation_id=conversation_id,
                    employee=employee,
                )
            except ConversationNotFoundError as exc:
                raise ChatServiceError(
                    message=str(exc),
                    status_code=404,
                ) from exc
            except ConversationAccessDeniedError as exc:
                raise ChatServiceError(
                    message=str(exc),
                    status_code=403,
                ) from exc

            history = self.memory_service.load_langchain_history(
                conversation=conversation,
                employee=employee,
                current_message=message,
            )

        try:
            result = self.agent.run(message, employee, history=history)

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

            saved_conversation = self.memory_service.save_turn(
                employee=employee,
                user_message=message,
                assistant_message=result.answer,
                conversation=conversation,
            )

            logger.info(
                'Chat request completed successfully',
                extra={
                    'employee_id': employee.id,
                    'conversation_id': str(saved_conversation.id),
                    'tool_calls_count': len(result.tool_calls),
                    'execution_time_ms': result.execution_time_ms,
                },
            )

            return {
                'success': True,
                'conversation_id': str(saved_conversation.id),
                'conversation_title': saved_conversation.title,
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
