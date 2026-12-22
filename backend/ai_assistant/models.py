"""AI Assistant database models for persistent conversation history."""

import uuid

from django.db import models


class Conversation(models.Model):
    """Represents a chat conversation owned by an authenticated TeamMember."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(
        'team.TeamMember',
        on_delete=models.CASCADE,
        related_name='ai_conversations',
        db_index=True,
    )
    title = models.CharField(max_length=200, default='New Conversation')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ['-updated_at', '-created_at']
        indexes = [
            models.Index(fields=['employee', '-updated_at'], name='ai_conv_emp_updated_idx'),
            models.Index(fields=['employee', 'created_at'], name='ai_conv_emp_created_idx'),
        ]

    def __str__(self):
        return f'{self.title} ({self.employee.email})'


class ChatMessage(models.Model):
    """Represents a single user or assistant message within a Conversation."""

    class Role(models.TextChoices):
        USER = 'user', 'User'
        ASSISTANT = 'assistant', 'Assistant'

    id = models.BigAutoField(primary_key=True)
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        db_index=True,
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        db_index=True,
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['created_at', 'id']
        indexes = [
            models.Index(fields=['conversation', 'created_at', 'id'], name='ai_msg_conv_chrono_idx'),
        ]

    def __str__(self):
        preview = self.content[:40].replace('\n', ' ')
        return f'[{self.role}] {preview}'
