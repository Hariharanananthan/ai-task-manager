"""
DRF Views for AI Assistant Chat API.

Phase 4: Authenticated POST /api/ai/chat/ endpoint.
"""

import logging

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle

from ai_assistant.api.serializers import (
    ChatRequestSerializer,
    ChatResponseSerializer,
    ChatErrorResponseSerializer,
    SuggestedQuestionsResponseSerializer,
)
from ai_assistant.api.services import ChatService, ChatServiceError, get_chat_service

logger = logging.getLogger(__name__)


class ChatRateThrottle(UserRateThrottle):
    """
    Rate limiting for chat endpoint.

    Default: 30 requests per minute per user.
    Configurable via CHAT_RATE_LIMIT setting.
    """
    scope = 'chat'
    rate = '30/minute'


class ChatAPIView(APIView):
    """
    AI Assistant Chat Endpoint.

    POST /api/ai/chat/

    Accepts a natural language message from an authenticated employee
    and returns the AI assistant's response with optional tool call details.

    Authentication:
        TokenAuthentication (Authorization: Token <token>)

    Permissions:
        IsAuthenticated (employee must have valid auth_token)

    Rate Limiting:
        30 requests/minute per user (ChatRateThrottle)

    Request Body:
        {
            "message": "What are my overdue tasks?"
        }

    Success Response (200):
        {
            "success": true,
            "answer": "You have 2 overdue tasks: ...",
            "tool_calls": [
                {"tool": "get_overdue_tasks", "args": {}, "result": {...}}
            ],
            "execution_time_ms": 1250
        }

    Error Responses:
        400 - Validation error (empty message, etc.)
        401 - Unauthorized (invalid/expired token)
        429 - Rate limit exceeded
        500 - Server error (Ollama unavailable, agent failure)
        504 - Gateway timeout (agent execution timeout)
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [ChatRateThrottle]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chat_service = get_chat_service()

    def post(self, request):
        """
        Process chat message and return AI response.

        The employee identity is derived from request.user (authenticated
        via TokenAuthentication), never from request data.
        """
        # Validate request
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    'success': False,
                    'message': 'Validation failed. Please check the submitted fields.',
                    'errors': serializer.errors,
                    'status_code': status.HTTP_400_BAD_REQUEST,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        message = serializer.validated_data['message']
        employee = request.user

        # Verify employee is a TeamMember (not AnonymousUser or other)
        if not hasattr(employee, 'id') or not hasattr(employee, 'email'):
            logger.warning('Invalid user type in chat request', extra={
                'user_type': type(employee).__name__,
            })
            return Response(
                {
                    'success': False,
                    'message': 'Authentication required.',
                    'status_code': status.HTTP_401_UNAUTHORIZED,
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Process message through chat service
        try:
            result = self.chat_service.process_message(message, employee)
            response_serializer = ChatResponseSerializer(data=result)
            response_serializer.is_valid(raise_exception=True)
            return Response(response_serializer.data, status=status.HTTP_200_OK)

        except ChatServiceError as e:
            logger.warning(
                'Chat service error',
                extra={
                    'employee_id': getattr(employee, 'id', None),
                    'error': e.message,
                    'status_code': e.status_code,
                },
            )
            return Response(
                {
                    'success': False,
                    'message': e.message,
                    'errors': e.details if e.details else None,
                    'status_code': e.status_code,
                },
                status=e.status_code,
            )


class ChatHealthAPIView(APIView):
    """
    Health check endpoint for AI Assistant.

    GET /api/ai/health/

    Returns agent and provider health status.
    No authentication required for basic health check.
    """

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        """Return agent health status."""
        chat_service = get_chat_service()
        health = chat_service.agent.health_check()

        return Response({
            'success': True,
            'agent': health,
        }, status=status.HTTP_200_OK)


class SuggestedQuestionsAPIView(APIView):
    """
    Suggested Questions Endpoint.

    GET /api/ai/suggested-questions/

    Returns a list of suggested questions for the AI assistant.
    No authentication required - these are generic suggestions.
    """

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        """Return suggested questions."""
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

        serializer = SuggestedQuestionsResponseSerializer(data={
            'success': True,
            'questions': suggested_questions,
        })
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data, status=status.HTTP_200_OK)