"""DRF ViewSets for task CRUD and dashboard statistics."""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Task
from .serializers import TaskSerializer
from .services import filter_tasks_queryset, get_task_statistics


class TaskViewSet(viewsets.ModelViewSet):
    """REST API endpoint for creating, viewing, updating, deleting, and summarizing tasks."""

    serializer_class = TaskSerializer
    queryset = Task.objects.select_related('assignee').all()

    def get_queryset(self):
        return filter_tasks_queryset(
            Task.objects.select_related('assignee').all(),
            self.request.query_params,
        )

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """Return aggregated dashboard statistics for all tasks."""
        statistics = get_task_statistics()
        recent_serialized = TaskSerializer(statistics['recent_tasks'], many=True).data
        return Response(
            {
                'total': statistics['total'],
                'completion_rate': statistics['completion_rate'],
                'overdue': statistics['overdue'],
                'due_soon': statistics['due_soon'],
                'unassigned': statistics['unassigned'],
                'by_status': statistics['by_status'],
                'by_priority': statistics['by_priority'],
                'recent_tasks': recent_serialized,
            },
            status=status.HTTP_200_OK,
        )
