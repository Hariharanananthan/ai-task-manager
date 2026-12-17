"""
URL routing for the AI Assistant API.

Phase 4: Chat endpoint at /api/ai/chat/
"""

from django.urls import path

from .views import ChatAPIView, ChatHealthAPIView, SuggestedQuestionsAPIView

urlpatterns = [
    path('chat/', ChatAPIView.as_view(), name='ai-chat'),
    path('health/', ChatHealthAPIView.as_view(), name='ai-health'),
    path('suggested-questions/', SuggestedQuestionsAPIView.as_view(), name='ai-suggested-questions'),
]