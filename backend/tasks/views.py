"""DRF ViewSets for task CRUD and dashboard statistics."""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Task
from .serializers import TaskSerializer
from .services import filter_tasks_queryset, get_task_statistics


class TaskViewSet(viewsets.ModelViewSet):
    """REST API endpoint for creating, viewing, updating, deleting, and summarizing tasks."""

    serializer_class = TaskSerializer
    queryset = Task.objects.select_related('assignee').all()

    def get_queryset(self):
        queryset = filter_tasks_queryset(
            Task.objects.select_related('assignee').all(),
            self.request.query_params,
        )
        user = getattr(self.request, 'user', None)
        if user is not None and getattr(user, 'user_role', None) == 'employee':
            queryset = queryset.filter(assignee=user)
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        if getattr(user, 'user_role', None) == 'employee':
            serializer.save(assignee=user)
        else:
            serializer.save()

    def perform_update(self, serializer):
        user = self.request.user
        instance = self.get_object()
        if getattr(user, 'user_role', None) == 'employee' and instance.assignee_id != user.id:
            raise PermissionDenied('Employees can only update their own assigned tasks.')
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if getattr(user, 'user_role', None) == 'employee' and instance.assignee_id != user.id:
            raise PermissionDenied('Employees can only delete their own assigned tasks.')
        instance.delete()

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """Return aggregated dashboard statistics for all tasks."""
        user = getattr(request, 'user', None)
        statistics = get_task_statistics()
        if user is not None and getattr(user, 'user_role', None) == 'employee':
            employee_tasks = Task.objects.filter(assignee=user)
            from django.db.models import Count, Q
            from django.utils import timezone
            from datetime import timedelta
            today = timezone.localdate()
            upcoming = today + timedelta(days=7)
            total = employee_tasks.count()
            done = employee_tasks.filter(status=Task.Status.DONE).count()
            overdue = employee_tasks.filter(
                Q(due_date__lt=today) & ~Q(status=Task.Status.DONE),
            ).count()
            due_soon = employee_tasks.filter(
                Q(due_date__gte=today, due_date__lte=upcoming) & ~Q(status=Task.Status.DONE),
            ).count()
            unassigned = 0
            statistics.update({
                'total': total,
                'completion_rate': round((done / total) * 100, 1) if total > 0 else 0.0,
                'overdue': overdue,
                'due_soon': due_soon,
                'unassigned': unassigned,
                'recent_tasks': list(employee_tasks.order_by('-updated_at', '-id')[:5]),
            })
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
