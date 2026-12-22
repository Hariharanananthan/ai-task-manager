"""
DRF Views for AI Assistant Chat and Persistent Conversation History APIs.
"""

import logging

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from ai_assistant.agent.exceptions import AgentExecutionError, AgentTimeoutError
from ai_assistant.api.serializers import (
    ChatMessageSerializer,
    ChatRequestSerializer,
    ChatResponseSerializer,
    ConversationDetailSerializer,
    ConversationListItemSerializer,
    SuggestedQuestionsResponseSerializer,
)
from ai_assistant.api.services import ChatServiceError, get_chat_service
from ai_assistant.services.memory_service import (
    ConversationAccessDeniedError,
    ConversationMemoryService,
    ConversationNotFoundError,
)
from team.models import TeamMember

logger = logging.getLogger(__name__)


class ChatRateThrottle(UserRateThrottle):
    """Rate limiting for chat endpoint (default 30/minute)."""

    scope = 'chat'
    rate = '30/minute'


class ConversationPagination(PageNumberPagination):
    """Pagination for conversation list responses."""

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class MessagePagination(PageNumberPagination):
    """Pagination for messages inside a conversation."""

    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200


def _get_authenticated_employee(request):
    """Return authenticated TeamMember or None."""
    employee = getattr(request, 'user', None)
    if not isinstance(employee, TeamMember) or not getattr(employee, 'id', None):
        return None
    return employee


def _error_response(message: str, status_code: int, errors=None) -> Response:
    return Response(
        {
            'success': False,
            'message': message,
            'errors': errors,
            'status_code': status_code,
        },
        status=status_code,
    )


class ChatAPIView(APIView):
    """Authenticated POST /api/ai/chat/ endpoint with persistent conversation memory."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ChatRateThrottle]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chat_service = get_chat_service()

    def post(self, request):
        """Process chat message with optional conversation_id and return AI response."""
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response(
                'Validation failed. Please check the submitted fields.',
                status.HTTP_400_BAD_REQUEST,
                errors=serializer.errors,
            )

        employee = getattr(request, 'user', None)
        if not hasattr(employee, 'id') or not hasattr(employee, 'email'):
            logger.warning(
                'Invalid user type in chat request',
                extra={'user_type': type(employee).__name__},
            )
            return _error_response('Authentication required.', status.HTTP_401_UNAUTHORIZED)

        message = serializer.validated_data['message']
        conversation_id = serializer.validated_data.get('conversation_id')

        try:
            result = self.chat_service.process_message(
                message=message,
                employee=employee,
                conversation_id=str(conversation_id) if conversation_id else None,
            )
            response_serializer = ChatResponseSerializer(data=result)
            response_serializer.is_valid(raise_exception=True)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except AgentTimeoutError:
            return _error_response(
                'Request timed out. Please try a simpler question.',
                status.HTTP_504_GATEWAY_TIMEOUT,
            )

        except AgentExecutionError as e:
            return _error_response(
                'AI assistant encountered an error. Please try again.',
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                errors={'error': str(e)},
            )

        except ChatServiceError as e:
            logger.warning(
                'Chat service error',
                extra={
                    'employee_id': getattr(employee, 'id', None),
                    'error': e.message,
                    'status_code': e.status_code,
                },
            )
            return _error_response(
                e.message,
                e.status_code,
                errors=e.details if e.details else None,
            )

        except Exception:
            logger.exception(
                'Unexpected error in chat view',
                extra={'employee_id': getattr(employee, 'id', None)},
            )
            return _error_response(
                'An unexpected error occurred. Please try again.',
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class ConversationListAPIView(APIView):
    """GET /api/ai/conversations/ — Paginated list of employee's conversations."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        employee = _get_authenticated_employee(request)
        if employee is None:
            return _error_response('Authentication required.', status.HTTP_401_UNAUTHORIZED)

        memory_service = ConversationMemoryService()
        queryset = memory_service.list_conversations_for_employee(employee)
        paginator = ConversationPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serialized = ConversationListItemSerializer(page, many=True).data

        return Response(
            {
                'success': True,
                'count': paginator.page.paginator.count,
                'next': paginator.get_next_link(),
                'previous': paginator.get_previous_link(),
                'results': serialized,
            },
            status=status.HTTP_200_OK,
        )


def _paginated_conversation_messages_response(request, conversation_id: str) -> Response:
    employee = _get_authenticated_employee(request)
    if employee is None:
        return _error_response('Authentication required.', status.HTTP_401_UNAUTHORIZED)

    memory_service = ConversationMemoryService()
    try:
        conversation, messages_qs = memory_service.get_messages_for_employee(
            conversation_id=conversation_id,
            employee=employee,
        )
    except ConversationNotFoundError as exc:
        return _error_response(str(exc), status.HTTP_404_NOT_FOUND)
    except ConversationAccessDeniedError as exc:
        return _error_response(str(exc), status.HTTP_403_FORBIDDEN)

    paginator = MessagePagination()
    page = paginator.paginate_queryset(messages_qs, request)
    serialized_messages = ChatMessageSerializer(page, many=True).data

    return Response(
        {
            'success': True,
            'conversation': ConversationDetailSerializer(conversation).data,
            'count': paginator.page.paginator.count,
            'next': paginator.get_next_link(),
            'previous': paginator.get_previous_link(),
            'results': serialized_messages,
        },
        status=status.HTTP_200_OK,
    )


class ConversationDetailAPIView(APIView):
    """GET / DELETE /api/ai/conversations/<conversation_id>/."""

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id: str):
        return _paginated_conversation_messages_response(request, conversation_id)

    def delete(self, request, conversation_id: str):
        employee = _get_authenticated_employee(request)
        if employee is None:
            return _error_response('Authentication required.', status.HTTP_401_UNAUTHORIZED)

        memory_service = ConversationMemoryService()
        try:
            memory_service.delete_conversation_for_employee(
                conversation_id=conversation_id,
                employee=employee,
            )
        except ConversationNotFoundError as exc:
            return _error_response(str(exc), status.HTTP_404_NOT_FOUND)
        except ConversationAccessDeniedError as exc:
            return _error_response(str(exc), status.HTTP_403_FORBIDDEN)

        return Response(
            {
                'success': True,
                'message': 'Conversation deleted.',
            },
            status=status.HTTP_200_OK,
        )


class ConversationMessagesAPIView(APIView):
    """GET /api/ai/conversations/<conversation_id>/messages/ — Paginated messages."""

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id: str):
        return _paginated_conversation_messages_response(request, conversation_id)


class ChatHealthAPIView(APIView):
    """GET /api/ai/health/ — Agent and Ollama provider health check."""

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        chat_service = get_chat_service()
        health = chat_service.agent.health_check()

        return Response(
            {
                'success': True,
                'agent': health,
            },
            status=status.HTTP_200_OK,
        )


class SuggestedQuestionsAPIView(APIView):
    """GET /api/ai/suggested-questions/ — Generic suggested starter questions."""

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        suggested_questions = [
            {'id': '1', 'text': 'How do I create a new task?', 'category': 'Tasks'},
            {'id': '2', 'text': 'What are the task priorities?', 'category': 'Tasks'},
            {'id': '3', 'text': 'How do I assign a task to a team member?', 'category': 'Tasks'},
            {'id': '4', 'text': 'How do I filter tasks by status?', 'category': 'Tasks'},
            {'id': '5', 'text': 'What is the difference between In Progress and In Review?', 'category': 'Tasks'},
            {'id': '6', 'text': 'How do I view my assigned tasks?', 'category': 'Tasks'},
            {'id': '7', 'text': 'Show me overdue tasks', 'category': 'Tasks'},
            {'id': '8', 'text': 'What tasks are due this week?', 'category': 'Tasks'},
            {'id': '9', 'text': 'How do I update a task status?', 'category': 'Tasks'},
            {'id': '10', 'text': 'List all team members', 'category': 'Team'},
        ]

        serializer = SuggestedQuestionsResponseSerializer(
            data={
                'success': True,
                'questions': suggested_questions,
            }
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
