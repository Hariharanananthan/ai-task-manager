"""
Serializers for the AI Assistant Chat API.

Follows existing project conventions for validation and response formatting.
"""

from rest_framework import serializers


class ChatRequestSerializer(serializers.Serializer):
    """Validate incoming chat request."""

    message = serializers.CharField(
        min_length=1,
        max_length=4000,
        trim_whitespace=True,
        help_text='Natural language message to send to the AI assistant.',
    )

    def validate_message(self, value):
        """Ensure message is not empty after trimming."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Message cannot be empty.')
        return cleaned


class ChatResponseSerializer(serializers.Serializer):
    """Serialize successful chat response."""

    success = serializers.BooleanField(default=True)
    answer = serializers.CharField(
        help_text='Generated answer from the AI assistant.'
    )
    tool_calls = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        help_text='List of tool calls made during agent execution.',
    )
    execution_time_ms = serializers.IntegerField(
        required=False,
        help_text='Total execution time in milliseconds.',
    )


class ChatErrorResponseSerializer(serializers.Serializer):
    """Serialize error chat response."""

    success = serializers.BooleanField(default=False)
    message = serializers.CharField()
    errors = serializers.DictField(required=False)
    status_code = serializers.IntegerField()


class SuggestedQuestionSerializer(serializers.Serializer):
    """Serialize a suggested question."""

    id = serializers.CharField()
    text = serializers.CharField()
    category = serializers.CharField()


class SuggestedQuestionsResponseSerializer(serializers.Serializer):
    """Serialize suggested questions response."""

    success = serializers.BooleanField(default=True)
    questions = SuggestedQuestionSerializer(many=True)