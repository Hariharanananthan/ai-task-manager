"""Persistent conversation memory service with sliding window and token-budget trimming."""

import uuid
from typing import Optional, Sequence

from django.conf import settings
from django.db import transaction
from django.db.models import Count
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from ai_assistant.models import ChatMessage, Conversation
from team.models import TeamMember


class ConversationNotFoundError(Exception):
    """Raised when a requested conversation does not exist."""


class ConversationAccessDeniedError(Exception):
    """Raised when an employee attempts to access another employee's conversation."""


def generate_conversation_title(message: str, max_length: int = 60) -> str:
    """Create a concise human-readable title from the opening user message."""
    cleaned = ' '.join((message or '').split())
    if not cleaned:
        return 'New Conversation'
    if len(cleaned) <= max_length:
        return cleaned
    truncated = cleaned[: max_length - 3].rsplit(' ', 1)[0].strip()
    if not truncated:
        truncated = cleaned[: max_length - 3].strip()
    return f'{truncated}...'


class ConversationMemoryService:
    """Manages persistent conversations, ownership checks, and sliding-window memory."""

    # Reserve headroom for system prompt, tool schemas, current user turn, and answer.
    DEFAULT_RESERVED_CONTEXT_TOKENS = 1200

    @staticmethod
    def _validate_employee(employee: TeamMember) -> None:
        if employee is None or not isinstance(employee, TeamMember) or not employee.id:
            raise ConversationAccessDeniedError('Authenticated employee context is required.')

    @staticmethod
    def estimate_tokens(text: str) -> int:
        """Estimate token usage using a lightweight ~4 chars/token heuristic plus framing."""
        content = text or ''
        return max(1, (len(content) + 3) // 4) + 4

    def get_effective_token_budget(
        self,
        max_tokens: Optional[int] = None,
        reserved_tokens: int = DEFAULT_RESERVED_CONTEXT_TOKENS,
    ) -> int:
        """Compute memory token budget clamped inside the configured Ollama context window."""
        configured_max = (
            max_tokens
            if max_tokens is not None
            else getattr(settings, 'AI_MEMORY_MAX_TOKENS', 2000)
        )
        context_window = getattr(settings, 'OLLAMA_CONTEXT_WINDOW', 4096)
        safe_ceiling = max(256, context_window - reserved_tokens)
        return max(0, min(configured_max, safe_ceiling))

    def get_conversation_for_employee(
        self,
        conversation_id: object,
        employee: TeamMember,
    ) -> Conversation:
        """Retrieve a conversation while strictly verifying ownership."""
        self._validate_employee(employee)
        try:
            parsed_id = uuid.UUID(str(conversation_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ConversationNotFoundError('Conversation not found.') from exc

        conversation = Conversation.objects.filter(pk=parsed_id).first()
        if conversation is None:
            raise ConversationNotFoundError('Conversation not found.')

        if conversation.employee_id != employee.id:
            raise ConversationAccessDeniedError(
                'You do not have permission to access this conversation.'
            )
        return conversation

    def create_conversation(
        self,
        employee: TeamMember,
        title: Optional[str] = None,
    ) -> Conversation:
        """Create a new conversation owned by the authenticated employee."""
        self._validate_employee(employee)
        clean_title = (title or '').strip() or 'New Conversation'
        return Conversation.objects.create(
            employee=employee,
            title=clean_title[:200],
        )

    def list_conversations_for_employee(self, employee: TeamMember):
        """Return conversations belonging exclusively to the authenticated employee."""
        self._validate_employee(employee)
        return (
            Conversation.objects.filter(employee=employee)
            .annotate(message_count=Count('messages'))
            .order_by('-updated_at', '-created_at')
        )

    def get_messages_for_employee(self, conversation_id: object, employee: TeamMember):
        """Return (conversation, chronological messages queryset) after ownership check."""
        conversation = self.get_conversation_for_employee(conversation_id, employee)
        messages = conversation.messages.order_by('created_at', 'id')
        return conversation, messages

    def delete_conversation_for_employee(
        self,
        conversation_id: object,
        employee: TeamMember,
    ) -> None:
        """Delete an owned conversation and its messages."""
        conversation = self.get_conversation_for_employee(conversation_id, employee)
        conversation.delete()

    def get_sliding_window_messages(
        self,
        conversation: Conversation,
        employee: TeamMember,
        window_size: Optional[int] = None,
        max_tokens: Optional[int] = None,
        current_message: Optional[str] = None,
    ) -> list[ChatMessage]:
        """Return the most recent messages fitting within window_size and token budget.

        Messages are returned in strict chronological order (oldest -> newest).
        """
        self._validate_employee(employee)
        if conversation.employee_id != employee.id:
            raise ConversationAccessDeniedError(
                'You do not have permission to access this conversation.'
            )

        effective_window = (
            window_size
            if window_size is not None
            else getattr(settings, 'AI_MEMORY_WINDOW_SIZE', 10)
        )
        if effective_window <= 0:
            return []

        budget = self.get_effective_token_budget(max_tokens=max_tokens)
        if budget <= 0:
            return []

        # Fetch newest N messages then reverse to chronological order.
        recent_desc = list(
            conversation.messages.order_by('-created_at', '-id')[:effective_window]
        )
        chronological = list(reversed(recent_desc))

        # Guard against duplicating the active user message if already persisted.
        if current_message is not None and chronological:
            last_msg = chronological[-1]
            if (
                last_msg.role == ChatMessage.Role.USER
                and last_msg.content.strip() == current_message.strip()
            ):
                chronological.pop()

        # Trim oldest messages first so the newest context fits the token budget.
        selected_reversed: list[ChatMessage] = []
        used_tokens = 0
        for msg in reversed(chronological):
            msg_tokens = self.estimate_tokens(msg.content)
            if used_tokens + msg_tokens > budget:
                break
            selected_reversed.append(msg)
            used_tokens += msg_tokens

        return list(reversed(selected_reversed))

    @staticmethod
    def to_langchain_messages(messages: Sequence[ChatMessage]) -> list[BaseMessage]:
        """Convert persisted ChatMessage records into LangChain HumanMessage/AIMessage objects."""
        lc_messages: list[BaseMessage] = []
        for msg in messages:
            if msg.role == ChatMessage.Role.USER:
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == ChatMessage.Role.ASSISTANT:
                lc_messages.append(AIMessage(content=msg.content))
        return lc_messages

    def load_langchain_history(
        self,
        conversation: Conversation,
        employee: TeamMember,
        window_size: Optional[int] = None,
        max_tokens: Optional[int] = None,
        current_message: Optional[str] = None,
    ) -> list[BaseMessage]:
        """Load sliding-window history directly as LangChain messages."""
        window_messages = self.get_sliding_window_messages(
            conversation=conversation,
            employee=employee,
            window_size=window_size,
            max_tokens=max_tokens,
            current_message=current_message,
        )
        return self.to_langchain_messages(window_messages)

    def save_turn(
        self,
        employee: TeamMember,
        user_message: str,
        assistant_message: str,
        conversation: Optional[Conversation] = None,
    ) -> Conversation:
        """Atomically persist a completed user + assistant turn without partial corruption."""
        self._validate_employee(employee)
        clean_user = (user_message or '').strip()
        clean_assistant = (assistant_message or '').strip()
        if not clean_user:
            raise ValueError('User message cannot be empty.')

        with transaction.atomic():
            if conversation is None:
                conversation = Conversation.objects.create(
                    employee=employee,
                    title=generate_conversation_title(clean_user),
                )
            else:
                if conversation.employee_id != employee.id:
                    raise ConversationAccessDeniedError(
                        'You do not have permission to modify this conversation.'
                    )

            ChatMessage.objects.create(
                conversation=conversation,
                role=ChatMessage.Role.USER,
                content=clean_user,
            )
            ChatMessage.objects.create(
                conversation=conversation,
                role=ChatMessage.Role.ASSISTANT,
                content=clean_assistant,
            )

            update_fields = ['updated_at']
            if conversation.title == 'New Conversation':
                conversation.title = generate_conversation_title(clean_user)
                update_fields.append('title')
            conversation.save(update_fields=update_fields)

        return conversation
