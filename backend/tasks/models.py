"""Task domain models."""

from django.db import models
from django.utils import timezone


class Task(models.Model):
    """Represents a standalone unit of work tracked in the workspace."""

    class Status(models.TextChoices):
        TODO = 'todo', 'To Do'
        IN_PROGRESS = 'in_progress', 'In Progress'
        IN_REVIEW = 'in_review', 'In Review'
        DONE = 'done', 'Done'

    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        URGENT = 'urgent', 'Urgent'

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        db_index=True,
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        db_index=True,
    )
    due_date = models.DateField(null=True, blank=True, db_index=True)
    estimated_hours = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        null=True,
        blank=True,
    )
    tags = models.CharField(max_length=255, blank=True, default='')
    assignee = models.ForeignKey(
        'team.TeamMember',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='tasks',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.title} ({self.get_status_display()})'

    @property
    def is_overdue(self):
        """Return True when the task has passed its due date and is not done."""
        if not self.due_date or self.status == self.Status.DONE:
            return False
        return self.due_date < timezone.localdate()

    @property
    def tag_list(self):
        """Return normalized list of non-empty tags."""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
