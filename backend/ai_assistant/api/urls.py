"""
URL routing for the AI Assistant API.

Endpoints:
- POST   /api/ai/chat/
- GET    /api/ai/conversations/
- GET    /api/ai/conversations/<conversation_id>/
- DELETE /api/ai/conversations/<conversation_id>/
- GET    /api/ai/conversations/<conversation_id>/messages/
- GET    /api/ai/health/
- GET    /api/ai/suggested-questions/
"""

from django.urls import path

from .views import (
    ChatAPIView,
    ChatHealthAPIView,
    ConversationDetailAPIView,
    ConversationListAPIView,
    ConversationMessagesAPIView,
    SuggestedQuestionsAPIView,
)

urlpatterns = [
    path('chat/', ChatAPIView.as_view(), name='ai-chat'),
    path('conversations/', ConversationListAPIView.as_view(), name='ai-conversation-list'),
    path(
        'conversations/<str:conversation_id>/',
        ConversationDetailAPIView.as_view(),
        name='ai-conversation-detail',
    ),
    path(
        'conversations/<str:conversation_id>/messages/',
        ConversationMessagesAPIView.as_view(),
        name='ai-conversation-messages',
    ),
    path('health/', ChatHealthAPIView.as_view(), name='ai-health'),
    path(
        'suggested-questions/',
        SuggestedQuestionsAPIView.as_view(),
        name='ai-suggested-questions',
    ),
]
