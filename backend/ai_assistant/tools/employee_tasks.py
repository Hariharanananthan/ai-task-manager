"""
Secure Employee Task Tools for LangChain Integration.

Phase 2: Provides read-only tools for retrieving employee-specific task information.
All tools derive the employee identity from the authenticated request context
and never allow the LLM to supply or override employee identity.

Tools:
- get_my_tasks: Retrieve tasks assigned to the authenticated employee with optional filters
- get_tasks_by_status: Retrieve tasks filtered by status
- get_tasks_by_date: Retrieve tasks filtered by date range (due_date or created_at)
- get_tasks_by_priority: Retrieve tasks filtered by priority
- get_overdue_tasks: Retrieve overdue tasks (due_date < today, status != done)
- get_task_statistics: Get aggregated statistics for the employee's tasks
- search_my_tasks: Search tasks by query string across title, description, tags

All tools:
- Use existing Django ORM and service layer
- Validate arguments using Pydantic schemas
- Return structured, JSON-serializable results
- Support pagination with bounded result limits (max 100)
- Use application's configured timezone (UTC)
- Never expose passwords, tokens, or sensitive employee information
"""

from datetime import date, timedelta
from typing import Any, Optional

from django.db.models import Count, Q
from django.utils import timezone
from langchain_core.tools import BaseTool
from pydantic import Field

from ai_assistant.tools.schemas import (
    DateRangePreset,
    GetMyTasksArgs,
    GetOverdueTasksArgs,
    GetTaskStatisticsArgs,
    GetTasksByDateArgs,
    GetTasksByPriorityArgs,
    GetTasksByStatusArgs,
    SearchMyTasksArgs,
    TaskPriority,
    TaskStatus,
)
from tasks.models import Task
from tasks.serializers import TaskSerializer


# Type alias for the authenticated employee (TeamMember instance)
AuthenticatedEmployee = Any


def _enum_val(value: Any) -> Optional[str]:
    """Safely extract string value from an Enum or plain string."""
    if value is None:
        return None
    return value.value if hasattr(value, 'value') else str(value)


def _get_today() -> date:
    """Get today's date in the application's configured timezone."""
    return timezone.localdate()


def _apply_ordering(queryset, ordering: str):
    """Apply ordering to queryset based on the ordering parameter."""
    if ordering == 'priority':
        from tasks.services import PRIORITY_RANK
        return queryset.annotate(priority_rank=PRIORITY_RANK).order_by('priority_rank', '-created_at')
    if ordering == '-priority':
        from tasks.services import PRIORITY_RANK
        return queryset.annotate(priority_rank=PRIORITY_RANK).order_by('-priority_rank', '-created_at')

    allowed = {
        'created_at': 'created_at',
        '-created_at': '-created_at',
        'due_date': 'due_date',
        '-due_date': '-due_date',
        'title': 'title',
        '-title': '-title',
    }
    if ordering in allowed:
        return queryset.order_by(allowed[ordering], '-id')
    return queryset.order_by('-created_at', '-id')


def _serialize_task(task: Task) -> dict:
    """Serialize a Task instance to a JSON-serializable dict."""
    serializer = TaskSerializer(task)
    return serializer.data


def _serialize_tasks(tasks) -> list[dict]:
    """Serialize a queryset or list of Task instances."""
    return [_serialize_task(task) for task in tasks]


def _compute_date_range(preset: DateRangePreset, today: date) -> tuple[date, date]:
    """Compute start and end dates for a given preset."""
    if hasattr(preset, 'value'):
        preset_val = preset.value
    else:
        preset_val = str(preset)
    if preset_val == DateRangePreset.TODAY.value:
        return today, today
    if preset_val == DateRangePreset.YESTERDAY.value:
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday
    if preset_val == DateRangePreset.TOMORROW.value:
        tomorrow = today + timedelta(days=1)
        return tomorrow, tomorrow
    if preset_val == DateRangePreset.THIS_WEEK.value:
        # Week starts on Monday
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        return start, end
    if preset_val == DateRangePreset.NEXT_WEEK.value:
        start = today - timedelta(days=today.weekday()) + timedelta(days=7)
        end = start + timedelta(days=6)
        return start, end
    if preset_val == DateRangePreset.OVERDUE.value:
        # Overdue: due_date < today, not done
        # This is handled specially in the overdue tool
        return date.min, today - timedelta(days=1)
    # Default fallback
    return today, today

class _BaseEmployeeTaskTool(BaseTool):
    """Base class for employee task tools with common functionality."""

    # The authenticated employee is injected at runtime, not provided by LLM
    employee: AuthenticatedEmployee = Field(default=None, exclude=True)

    def _get_employee_queryset(self):
        """Get base queryset filtered to the authenticated employee's tasks."""
        if self.employee is None:
            raise ValueError('Employee context not set. Tool must be used within authenticated request.')
        return Task.objects.filter(assignee=self.employee).select_related('assignee')

    def _handle_empty_result(self, message: str = 'No tasks found.') -> dict:
        """Return a consistent empty result structure."""
        return {
            'success': True,
            'count': 0,
            'tasks': [],
            'message': message,
        }


class GetMyTasksTool(_BaseEmployeeTaskTool):
    """Retrieve tasks assigned to the authenticated employee with optional filters."""

    name: str = 'get_my_tasks'
    description: str = (
        'Retrieve tasks assigned to the authenticated employee. '
        'Supports optional filtering by status and priority, with pagination and ordering. '
        'Returns a list of tasks with full details including due dates, status, priority, and assignee info.'
    )
    args_schema: type = GetMyTasksArgs

    def _run(
        self,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        limit: int = 20,
        offset: int = 0,
        ordering: str = '-created_at',
    ) -> dict:
        queryset = self._get_employee_queryset()

        status_val = _enum_val(status)
        priority_val = _enum_val(priority)

        if status_val is not None:
            queryset = queryset.filter(status=status_val)
        if priority_val is not None:
            queryset = queryset.filter(priority=priority_val)

        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'filters_applied': {
                'status': status_val,
                'priority': priority_val,
            },
        }


class GetTasksByStatusTool(_BaseEmployeeTaskTool):
    """Retrieve tasks assigned to the authenticated employee filtered by status."""

    name: str = 'get_tasks_by_status'
    description: str = (
        'Retrieve tasks assigned to the authenticated employee filtered by a specific status. '
        'Status values: todo, in_progress, in_review, done. '
        'Supports pagination and ordering.'
    )
    args_schema: type = GetTasksByStatusArgs

    def _run(
        self,
        status: TaskStatus,
        limit: int = 20,
        offset: int = 0,
        ordering: str = '-created_at',
    ) -> dict:
        status_val = _enum_val(status)
        queryset = self._get_employee_queryset().filter(status=status_val)
        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'status_filter': status_val,
        }


class GetTasksByPriorityTool(_BaseEmployeeTaskTool):
    """Retrieve tasks assigned to the authenticated employee filtered by priority."""

    name: str = 'get_tasks_by_priority'
    description: str = (
        'Retrieve tasks assigned to the authenticated employee filtered by a specific priority. '
        'Priority values: low, medium, high, urgent. '
        'Supports pagination and ordering.'
    )
    args_schema: type = GetTasksByPriorityArgs

    def _run(
        self,
        priority: TaskPriority,
        limit: int = 20,
        offset: int = 0,
        ordering: str = '-created_at',
    ) -> dict:
        priority_val = _enum_val(priority)
        queryset = self._get_employee_queryset().filter(priority=priority_val)
        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'priority_filter': priority_val,
        }

class GetTasksByDateTool(_BaseEmployeeTaskTool):
    """Retrieve tasks assigned to the authenticated employee filtered by date range."""

    name: str = 'get_tasks_by_date'
    description: str = (
        'Retrieve tasks assigned to the authenticated employee filtered by date range. '
        'Can filter by due_date or created_at. '
        'Supports predefined presets (today, yesterday, tomorrow, this_week, next_week, overdue) '
        'or custom date ranges (start_date to end_date inclusive). '
        'Note: Completion date is not tracked separately; updated_at reflects last modification. '
        'Supports pagination and ordering.'
    )
    args_schema: type = GetTasksByDateArgs

    def _run(
        self,
        date_field: str = 'due_date',
        preset: Optional[DateRangePreset] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: int = 20,
        offset: int = 0,
        ordering: str = '-created_at',
    ) -> dict:
        queryset = self._get_employee_queryset()
        today = _get_today()

        preset_val = _enum_val(preset)
        if preset_val is not None:
            start, end = _compute_date_range(preset, today)
            if preset_val == DateRangePreset.OVERDUE.value:
                queryset = queryset.filter(
                    due_date__lt=today
                ).exclude(status=Task.Status.DONE)
            else:
                queryset = queryset.filter(**{f'{date_field}__gte': start, f'{date_field}__lte': end})
        elif start_date is not None or end_date is not None:
            if start_date is not None:
                queryset = queryset.filter(**{f'{date_field}__gte': start_date})
            if end_date is not None:
                queryset = queryset.filter(**{f'{date_field}__lte': end_date})

        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'date_field': date_field,
            'preset': preset_val,
            'start_date': start_date.isoformat() if start_date else None,
            'end_date': end_date.isoformat() if end_date else None,
        }


class GetOverdueTasksTool(_BaseEmployeeTaskTool):
    """Retrieve overdue tasks assigned to the authenticated employee."""

    name: str = 'get_overdue_tasks'
    description: str = (
        'Retrieve overdue tasks assigned to the authenticated employee. '
        'Overdue tasks are those with due_date before today and status not equal to done. '
        'Supports pagination and ordering (defaults to due_date ascending).'
    )
    args_schema: type = GetOverdueTasksArgs

    def _run(
        self,
        limit: int = 20,
        offset: int = 0,
        ordering: str = 'due_date',
    ) -> dict:
        today = _get_today()
        queryset = self._get_employee_queryset().filter(
            due_date__lt=today
        ).exclude(status=Task.Status.DONE)
        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'as_of_date': today.isoformat(),
        }

class GetTaskStatisticsTool(_BaseEmployeeTaskTool):
    """Retrieve aggregated task statistics for the authenticated employee."""

    name: str = 'get_task_statistics'
    description: str = (
        'Retrieve aggregated statistics for tasks assigned to the authenticated employee. '
        'Includes totals by status, priority, overdue count, due soon count, and completion rate. '
        'Optionally includes the 5 most recently updated tasks.'
    )
    args_schema: type = GetTaskStatisticsArgs

    def _run(
        self,
        include_recent: bool = True,
    ) -> dict:
        today = _get_today()
        upcoming_cutoff = today + timedelta(days=7)
        employee_tasks = self._get_employee_queryset()

        aggregates = employee_tasks.aggregate(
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
        )

        total = aggregates['total']
        done = aggregates['done']
        completion_rate = round((done / total) * 100, 1) if total > 0 else 0.0

        result = {
            'success': True,
            'total': total,
            'completion_rate': completion_rate,
            'overdue': aggregates['overdue'],
            'due_soon': aggregates['due_soon'],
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
        }

        if include_recent:
            recent_tasks = list(employee_tasks.order_by('-updated_at', '-id')[:5])
            result['recent_tasks'] = _serialize_tasks(recent_tasks)
        else:
            result['recent_tasks'] = []

        return result


class SearchMyTasksTool(_BaseEmployeeTaskTool):
    """Search tasks assigned to the authenticated employee by query string."""

    name: str = 'search_my_tasks'
    description: str = (
        'Search tasks assigned to the authenticated employee by a query string. '
        'Matches against title, description, and tags (case-insensitive). '
        'Supports optional additional filters by status and priority. '
        'Supports pagination and ordering.'
    )
    args_schema: type = SearchMyTasksArgs

    def _run(
        self,
        query: str,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        limit: int = 20,
        offset: int = 0,
        ordering: str = '-created_at',
    ) -> dict:
        queryset = self._get_employee_queryset().filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(tags__icontains=query)
        )

        status_val = _enum_val(status)
        priority_val = _enum_val(priority)

        if status_val is not None:
            queryset = queryset.filter(status=status_val)
        if priority_val is not None:
            queryset = queryset.filter(priority=priority_val)

        queryset = _apply_ordering(queryset, ordering)
        total_count = queryset.count()
        tasks = list(queryset[offset:offset + limit])

        return {
            'success': True,
            'count': len(tasks),
            'total_count': total_count,
            'offset': offset,
            'limit': limit,
            'tasks': _serialize_tasks(tasks),
            'query': query,
            'filters_applied': {
                'status': status_val,
                'priority': priority_val,
            },
        }


def create_employee_task_tools(employee: AuthenticatedEmployee) -> list[BaseTool]:
    """
    Create a list of all employee task tools with the authenticated employee context injected.

    This function should be called within an authenticated request context where
    the employee (TeamMember instance) is available from request.user.

    Args:
        employee: The authenticated TeamMember instance (from request.user).

    Returns:
        List of configured BaseTool instances ready for use with LangChain.
    """
    tools = [
        GetMyTasksTool(employee=employee),
        GetTasksByStatusTool(employee=employee),
        GetTasksByDateTool(employee=employee),
        GetTasksByPriorityTool(employee=employee),
        GetOverdueTasksTool(employee=employee),
        GetTaskStatisticsTool(employee=employee),
        SearchMyTasksTool(employee=employee),
    ]
    return tools