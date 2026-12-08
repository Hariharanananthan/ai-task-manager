"""Django admin configuration for tasks."""

from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'priority', 'assignee', 'due_date', 'created_at')
    list_filter = ('status', 'priority', 'assignee')
    list_select_related = ('assignee',)
    search_fields = ('title', 'description', 'tags', 'assignee__full_name')
    ordering = ('-created_at',)
