"""URL configuration for the Task Manager API project."""

from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(['GET'])
def health_check(request):
    """Simple health check endpoint for verifying backend readiness."""
    return Response({'status': 'ok'})


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='api-health'),
    path('api/tasks/', include('tasks.urls')),
    path('api/team-members/', include('team.urls')),
    path('api/ai/', include('ai_assistant.api.urls')),
]
