"""
Serializers for the AI Assistant Chat and Conversation History APIs.

Follows existing project conventions for validation and response formatting.
"""

from rest_framework import serializers

from ai_assistant.models import ChatMessage, Conversation


class ChatRequestSerializer(serializers.Serializer):
    """Validate incoming chat request."""

    message = serializers.CharField(
        min_length=1,
        max_length=4000,
        trim_whitespace=True,
        help_text='Natural language message to send to the AI assistant.',
    )
    conversation_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text='Optional existing conversation UUID to continue.',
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
    conversation_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text='Conversation UUID for continuing this conversation.',
    )
    conversation_title = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Display title for the conversation.',
    )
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


class ChatMessageSerializer(serializers.ModelSerializer):
    """Serialize persisted conversation messages."""

    class Meta:
        model = ChatMessage
        fields = ['id', 'role', 'content', 'created_at']
        read_only_fields = fields


class ConversationListItemSerializer(serializers.ModelSerializer):
    """Serialize conversation summary entries for listing."""

    message_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'message_count', 'created_at', 'updated_at']
        read_only_fields = fields


class ConversationDetailSerializer(serializers.ModelSerializer):
    """Serialize conversation metadata."""

    class Meta:
        model = Conversation
        fields = ['id', 'title', 'created_at', 'updated_at']
        read_only_fields = fields


class SuggestedQuestionSerializer(serializers.Serializer):
    """Serialize a suggested question."""

    id = serializers.CharField()
    text = serializers.CharField()
    category = serializers.CharField()


class SuggestedQuestionsResponseSerializer(serializers.Serializer):
    """Serialize suggested questions response."""

    success = serializers.BooleanField(default=True)
    questions = SuggestedQuestionSerializer(many=True)
