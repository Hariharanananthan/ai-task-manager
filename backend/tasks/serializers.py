"""Serializers and validation logic for the tasks app."""

from rest_framework import serializers

from team.models import TeamMember

from .models import Task


class TaskAssigneeSummarySerializer(serializers.ModelSerializer):
    """Lightweight read-only representation of a task's assigned team member."""

    department_label = serializers.CharField(source='get_department_display', read_only=True)
    availability_label = serializers.CharField(source='get_availability_display', read_only=True)

    class Meta:
        model = TeamMember
        fields = [
            'id',
            'full_name',
            'email',
            'role',
            'department',
            'department_label',
            'availability',
            'availability_label',
        ]
        read_only_fields = fields


class TaskSerializer(serializers.ModelSerializer):
    """Validates and serializes Task records."""

    status_label = serializers.CharField(source='get_status_display', read_only=True)
    priority_label = serializers.CharField(source='get_priority_display', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    tag_list = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
    )
    assignee = serializers.PrimaryKeyRelatedField(
        queryset=TeamMember.objects.all(),
        required=False,
        allow_null=True,
        error_messages={
            'does_not_exist': 'Selected team member does not exist.',
            'incorrect_type': 'Assignee must be a valid team member ID.',
        },
    )
    assignee_detail = TaskAssigneeSummarySerializer(source='assignee', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'description',
            'status',
            'status_label',
            'priority',
            'priority_label',
            'due_date',
            'estimated_hours',
            'tags',
            'tag_list',
            'assignee',
            'assignee_detail',
            'is_overdue',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_title(self, value):
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise serializers.ValidationError('Title must be at least 3 characters long.')
        return cleaned

    def validate_description(self, value):
        return value.strip()

    def validate_estimated_hours(self, value):
        if value is not None:
            if value <= 0:
                raise serializers.ValidationError('Estimated hours must be greater than 0.')
            if value > 500:
                raise serializers.ValidationError('Estimated hours cannot exceed 500.')
        return value

    def validate_tags(self, value):
        if not value:
            return ''
        seen = []
        for raw_tag in value.split(','):
            tag = raw_tag.strip()
            if tag and tag.lower() not in [existing.lower() for existing in seen]:
                seen.append(tag)
        if len(seen) > 8:
            raise serializers.ValidationError('You can attach at most 8 tags per task.')
        return ', '.join(seen)
