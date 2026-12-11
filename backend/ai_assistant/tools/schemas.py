"""
Pydantic schemas for validating employee task tool arguments.

All schemas enforce strict validation and provide clear error messages.
"""

from datetime import date
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class TaskStatus(str, Enum):
    """Valid task status values matching the Task model."""
    TODO = 'todo'
    IN_PROGRESS = 'in_progress'
    IN_REVIEW = 'in_review'
    DONE = 'done'

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls}


class TaskPriority(str, Enum):
    """Valid task priority values matching the Task model."""
    LOW = 'low'
    MEDIUM = 'medium'
    HIGH = 'high'
    URGENT = 'urgent'

    @classmethod
    def values(cls) -> set[str]:
        return {item.value for item in cls}


class DateRangePreset(str, Enum):
    """Predefined date range presets for convenience."""
    TODAY = 'today'
    YESTERDAY = 'yesterday'
    TOMORROW = 'tomorrow'
    THIS_WEEK = 'this_week'
    NEXT_WEEK = 'next_week'
    OVERDUE = 'overdue'

class GetMyTasksArgs(BaseModel):
    """Arguments for retrieving the authenticated employee's tasks."""
    status: Optional[TaskStatus] = Field(
        default=None,
        description='Filter by task status (todo, in_progress, in_review, done).'
    )
    priority: Optional[TaskPriority] = Field(
        default=None,
        description='Filter by task priority (low, medium, high, urgent).'
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='-created_at',
        description='Field to order results by. Prefix with - for descending.'
    )


class GetTasksByStatusArgs(BaseModel):
    """Arguments for retrieving tasks filtered by status."""
    status: TaskStatus = Field(
        description='Task status to filter by (todo, in_progress, in_review, done).'
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='-created_at',
        description='Field to order results by. Prefix with - for descending.'
    )


class GetTasksByPriorityArgs(BaseModel):
    """Arguments for retrieving tasks filtered by priority."""
    priority: TaskPriority = Field(
        description='Task priority to filter by (low, medium, high, urgent).'
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='-created_at',
        description='Field to order results by. Prefix with - for descending.'
    )

class GetTasksByDateArgs(BaseModel):
    """Arguments for retrieving tasks filtered by date field and range."""
    date_field: Literal['due_date', 'created_at'] = Field(
        default='due_date',
        description='Which date field to filter on. Note: completion date is not tracked separately; updated_at reflects last modification.'
    )
    preset: Optional[DateRangePreset] = Field(
        default=None,
        description='Predefined date range (today, yesterday, tomorrow, this_week, next_week, overdue).'
    )
    start_date: Optional[date] = Field(
        default=None,
        description='Custom range start date (inclusive). Use with end_date for custom ranges.'
    )
    end_date: Optional[date] = Field(
        default=None,
        description='Custom range end date (inclusive). Use with start_date for custom ranges.'
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='-created_at',
        description='Field to order results by. Prefix with - for descending.'
    )

    @field_validator('end_date')
    @classmethod
    def validate_date_range(cls, v: Optional[date], info) -> Optional[date]:
        if v is not None and info.data.get('start_date') is not None:
            if v < info.data['start_date']:
                raise ValueError('end_date must be on or after start_date')
        return v

    @field_validator('preset')
    @classmethod
    def validate_preset_exclusive(cls, v: Optional[DateRangePreset], info) -> Optional[DateRangePreset]:
        if v is not None and (info.data.get('start_date') is not None or info.data.get('end_date') is not None):
            raise ValueError('Cannot use preset together with custom start_date/end_date')
        return v


class GetOverdueTasksArgs(BaseModel):
    """Arguments for retrieving overdue tasks."""
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='due_date',
        description='Field to order results by. Prefix with - for descending.'
    )


class GetTaskStatisticsArgs(BaseModel):
    """Arguments for retrieving task statistics for the authenticated employee."""
    include_recent: bool = Field(
        default=True,
        description='Whether to include the 5 most recently updated tasks in the response.'
    )


class SearchMyTasksArgs(BaseModel):
    """Arguments for searching the authenticated employee's tasks."""
    query: str = Field(
        min_length=1,
        max_length=200,
        description='Search query to match against title, description, and tags.'
    )
    status: Optional[TaskStatus] = Field(
        default=None,
        description='Optional additional filter by task status.'
    )
    priority: Optional[TaskPriority] = Field(
        default=None,
        description='Optional additional filter by task priority.'
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description='Maximum number of tasks to return (1-100).'
    )
    offset: int = Field(
        default=0,
        ge=0,
        description='Number of tasks to skip for pagination.'
    )
    ordering: Literal['created_at', '-created_at', 'due_date', '-due_date', 'title', '-title', 'priority', '-priority'] = Field(
        default='-created_at',
        description='Field to order results by. Prefix with - for descending.'
    )
