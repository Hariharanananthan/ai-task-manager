"""Business logic and query helpers for the tasks app."""

from datetime import timedelta

from django.db.models import Case, Count, IntegerField, Q, Value, When
from django.utils import timezone

from .models import Task

ALLOWED_ORDERINGS = {
    'created_at': 'created_at',
    '-created_at': '-created_at',
    'due_date': 'due_date',
    '-due_date': '-due_date',
    'title': 'title',
    '-title': '-title',
}

PRIORITY_RANK = Case(
    When(priority=Task.Priority.URGENT, then=Value(4)),
    When(priority=Task.Priority.HIGH, then=Value(3)),
    When(priority=Task.Priority.MEDIUM, then=Value(2)),
    When(priority=Task.Priority.LOW, then=Value(1)),
    default=Value(0),
    output_field=IntegerField(),
)


def filter_tasks_queryset(queryset, params):
    """Apply status, priority, search, and ordering filters from query params."""
    status_filter = (params.get('status') or '').strip()
    if status_filter and status_filter in Task.Status.values:
        queryset = queryset.filter(status=status_filter)

    priority_filter = (params.get('priority') or '').strip()
    if priority_filter and priority_filter in Task.Priority.values:
        queryset = queryset.filter(priority=priority_filter)

    assignee_filter = (params.get('assignee') or '').strip()
    if assignee_filter == 'unassigned':
        queryset = queryset.filter(assignee__isnull=True)
    elif assignee_filter:
        if assignee_filter.isdigit():
            queryset = queryset.filter(assignee_id=int(assignee_filter))
        else:
            queryset = queryset.none()

    search = (params.get('search') or '').strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(tags__icontains=search)
        )

    ordering = (params.get('ordering') or '-created_at').strip()
    if ordering == 'priority':
        return queryset.annotate(priority_rank=PRIORITY_RANK).order_by('priority_rank', '-created_at')
    if ordering == '-priority':
        return queryset.annotate(priority_rank=PRIORITY_RANK).order_by('-priority_rank', '-created_at')
    if ordering in ALLOWED_ORDERINGS:
        return queryset.order_by(ALLOWED_ORDERINGS[ordering], '-id')
    return queryset.order_by('-created_at', '-id')


def get_task_statistics():
    """Compute aggregated task metrics for the dashboard."""
    today = timezone.localdate()
    upcoming_cutoff = today + timedelta(days=7)

    aggregates = Task.objects.aggregate(
        total=Count('id'),
        todo=Count('id', filter=Q(status=Task.Status.TODO)),
        in_progress=Count('id', filter=Q(status=Task.Status.IN_PROGRESS)),
        in_review=Count('id', filter=Q(status=Task.Status.IN_REVIEW)),
        done=Count('id', filter=Q(status=Task.Status.DONE)),
        low=Count('id', filter=Q(priority=Task.Priority.LOW)),
        medium=Count('id', filter=Q(priority=Task.Priority.MEDIUM)),
        high=Count('id', filter=Q(priority=Task.Priority.HIGH)),
        urgent=Count('id', filter=Q(priority=Task.Priority.URGENT)),
        overdue=Count(
            'id',
            filter=Q(due_date__lt=today) & ~Q(status=Task.Status.DONE),
        ),
        due_soon=Count(
            'id',
            filter=Q(due_date__gte=today, due_date__lte=upcoming_cutoff)
            & ~Q(status=Task.Status.DONE),
        ),
        unassigned=Count('id', filter=Q(assignee__isnull=True)),
    )

    total = aggregates['total']
    done = aggregates['done']
    completion_rate = round((done / total) * 100, 1) if total > 0 else 0.0

    recent_tasks = Task.objects.select_related('assignee').order_by('-updated_at', '-id')[:5]

    return {
        'total': total,
        'completion_rate': completion_rate,
        'overdue': aggregates['overdue'],
        'due_soon': aggregates['due_soon'],
        'unassigned': aggregates['unassigned'],
        'by_status': {
            Task.Status.TODO: aggregates['todo'],
            Task.Status.IN_PROGRESS: aggregates['in_progress'],
            Task.Status.IN_REVIEW: aggregates['in_review'],
            Task.Status.DONE: aggregates['done'],
        },
        'by_priority': {
            Task.Priority.LOW: aggregates['low'],
            Task.Priority.MEDIUM: aggregates['medium'],
            Task.Priority.HIGH: aggregates['high'],
            Task.Priority.URGENT: aggregates['urgent'],
        },
        'recent_tasks': recent_tasks,
    }
