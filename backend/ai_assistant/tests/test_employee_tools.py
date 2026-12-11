"""
Unit tests for Secure Employee Task Tools.

Tests cover:
- Tool argument validation (Pydantic schemas)
- Employee data isolation (cross-employee tests)
- Empty results handling
- Invalid arguments handling
- Pagination and limits
- All tool functionality
"""

from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from django.utils import timezone

from ai_assistant.tools.employee_tasks import (
    GetMyTasksTool,
    GetTasksByStatusTool,
    GetTasksByDateTool,
    GetTasksByPriorityTool,
    GetOverdueTasksTool,
    GetTaskStatisticsTool,
    SearchMyTasksTool,
    create_employee_task_tools,
)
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
from team.models import TeamMember


class EmployeeTaskToolSchemasTestCase(TestCase):
    """Test Pydantic schema validation for all tool arguments."""

    def test_get_my_tasks_args_valid(self):
        args = GetMyTasksArgs(status=TaskStatus.TODO, priority=TaskPriority.HIGH, limit=10, offset=0)
        self.assertEqual(args.status, TaskStatus.TODO)
        self.assertEqual(args.priority, TaskPriority.HIGH)
        self.assertEqual(args.limit, 10)
        self.assertEqual(args.offset, 0)

    def test_get_my_tasks_args_defaults(self):
        args = GetMyTasksArgs()
        self.assertIsNone(args.status)
        self.assertIsNone(args.priority)
        self.assertEqual(args.limit, 20)
        self.assertEqual(args.offset, 0)
        self.assertEqual(args.ordering, '-created_at')

    def test_get_my_tasks_args_limit_bounds(self):
        with self.assertRaises(Exception):
            GetMyTasksArgs(limit=0)
        with self.assertRaises(Exception):
            GetMyTasksArgs(limit=101)
        GetMyTasksArgs(limit=1)
        GetMyTasksArgs(limit=100)

    def test_get_tasks_by_status_args_valid(self):
        args = GetTasksByStatusArgs(status=TaskStatus.IN_PROGRESS, limit=5)
        self.assertEqual(args.status, TaskStatus.IN_PROGRESS)
        self.assertEqual(args.limit, 5)

    def test_get_tasks_by_status_args_missing_status(self):
        with self.assertRaises(Exception):
            GetTasksByStatusArgs()

    def test_get_tasks_by_priority_args_valid(self):
        args = GetTasksByPriorityArgs(priority=TaskPriority.URGENT)
        self.assertEqual(args.priority, TaskPriority.URGENT)

    def test_get_tasks_by_date_args_preset(self):
        args = GetTasksByDateArgs(preset=DateRangePreset.TODAY, date_field='due_date')
        self.assertEqual(args.preset, DateRangePreset.TODAY)
        self.assertEqual(args.date_field, 'due_date')

    def test_get_tasks_by_date_args_custom_range(self):
        today = date.today()
        tomorrow = today + timedelta(days=1)
        args = GetTasksByDateArgs(start_date=today, end_date=tomorrow)
        self.assertEqual(args.start_date, today)
        self.assertEqual(args.end_date, tomorrow)
        self.assertIsNone(args.preset)

    def test_get_tasks_by_date_args_preset_and_custom_conflict(self):
        today = date.today()
        with self.assertRaises(Exception):
            GetTasksByDateArgs(preset=DateRangePreset.TODAY, start_date=today)

    def test_get_tasks_by_date_args_invalid_range(self):
        today = date.today()
        yesterday = today - timedelta(days=1)
        with self.assertRaises(Exception):
            GetTasksByDateArgs(start_date=today, end_date=yesterday)

    def test_get_overdue_tasks_args_valid(self):
        args = GetOverdueTasksArgs(limit=15)
        self.assertEqual(args.limit, 15)

    def test_get_task_statistics_args_valid(self):
        args = GetTaskStatisticsArgs(include_recent=False)
        self.assertFalse(args.include_recent)

    def test_search_my_tasks_args_valid(self):
        args = SearchMyTasksArgs(query='test query', status=TaskStatus.DONE, limit=5)
        self.assertEqual(args.query, 'test query')
        self.assertEqual(args.status, TaskStatus.DONE)
        self.assertEqual(args.limit, 5)

    def test_search_my_tasks_args_empty_query(self):
        with self.assertRaises(Exception):
            SearchMyTasksArgs(query='')

    def test_search_my_tasks_args_query_too_long(self):
        with self.assertRaises(Exception):
            SearchMyTasksArgs(query='x' * 201)
