"""Unit tests for Conversation, ChatMessage, and ConversationMemoryService."""

import uuid

from django.test import TestCase, override_settings
from langchain_core.messages import AIMessage, HumanMessage

from ai_assistant.models import ChatMessage, Conversation
from ai_assistant.services.memory_service import (
    ConversationAccessDeniedError,
    ConversationMemoryService,
    ConversationNotFoundError,
    generate_conversation_title,
)
from team.models import TeamMember


class ConversationMemoryServiceTestCase(TestCase):
    """Verify persistent storage, sliding window limits, token budget, and isolation."""

    @classmethod
    def setUpTestData(cls):
        cls.employee1 = TeamMember.objects.create(
            full_name='Alice Engineer',
            email='mem_alice@taskflow.io',
            role='Backend Engineer',
            user_role=TeamMember.Role.EMPLOYEE,
        )
        cls.employee2 = TeamMember.objects.create(
            full_name='Bob Designer',
            email='mem_bob@taskflow.io',
            role='UI Designer',
            user_role=TeamMember.Role.EMPLOYEE,
        )

    def setUp(self):
        self.memory = ConversationMemoryService()

    def test_generate_conversation_title(self):
        self.assertEqual(generate_conversation_title('   '), 'New Conversation')
        self.assertEqual(generate_conversation_title('What are my tasks?'), 'What are my tasks?')
        long_text = 'Please list every overdue high priority backend task assigned to me this week'
        title = generate_conversation_title(long_text, max_length=40)
        self.assertLessEqual(len(title), 40)
        self.assertTrue(title.endswith('...'))

    def test_save_turn_creates_conversation_and_persists_chronologically(self):
        conv = self.memory.save_turn(
            employee=self.employee1,
            user_message='Do you know Python?',
            assistant_message='Yes, I am familiar with Python.',
        )
        self.assertEqual(conv.employee, self.employee1)
        self.assertEqual(conv.title, 'Do you know Python?')

        self.memory.save_turn(
            employee=self.employee1,
            user_message='Where can I learn that?',
            assistant_message='You can learn Python via docs.python.org.',
            conversation=conv,
        )

        msgs = list(conv.messages.order_by('created_at', 'id'))
        self.assertEqual(len(msgs), 4)
        self.assertEqual([m.role for m in msgs], ['user', 'assistant', 'user', 'assistant'])
        self.assertEqual(
            [m.content for m in msgs],
            [
                'Do you know Python?',
                'Yes, I am familiar with Python.',
                'Where can I learn that?',
                'You can learn Python via docs.python.org.',
            ],
        )

    @override_settings(AI_MEMORY_WINDOW_SIZE=10, AI_MEMORY_MAX_TOKENS=2000, OLLAMA_CONTEXT_WINDOW=4096)
    def test_sliding_window_limits_to_most_recent_ten_messages(self):
        conv = self.memory.create_conversation(self.employee1, title='Long Thread')
        for i in range(1, 8):
            self.memory.save_turn(
                employee=self.employee1,
                user_message=f'User question {i}',
                assistant_message=f'Assistant answer {i}',
                conversation=conv,
            )

        self.assertEqual(conv.messages.count(), 14)

        window = self.memory.get_sliding_window_messages(conv, self.employee1)
        self.assertEqual(len(window), 10)
        self.assertEqual(window[0].content, 'User question 3')
        self.assertEqual(window[-1].content, 'Assistant answer 7')

        lc_messages = self.memory.to_langchain_messages(window)
        self.assertEqual(len(lc_messages), 10)
        self.assertIsInstance(lc_messages[0], HumanMessage)
        self.assertIsInstance(lc_messages[-1], AIMessage)

    @override_settings(AI_MEMORY_WINDOW_SIZE=4, AI_MEMORY_MAX_TOKENS=2000, OLLAMA_CONTEXT_WINDOW=4096)
    def test_sliding_window_respects_env_window_size(self):
        conv = self.memory.create_conversation(self.employee1, title='Window 4')
        for i in range(1, 5):
            self.memory.save_turn(
                employee=self.employee1,
                user_message=f'Q{i}',
                assistant_message=f'A{i}',
                conversation=conv,
            )

        window = self.memory.get_sliding_window_messages(conv, self.employee1)
        self.assertEqual([m.content for m in window], ['Q3', 'A3', 'Q4', 'A4'])

    @override_settings(AI_MEMORY_WINDOW_SIZE=10, AI_MEMORY_MAX_TOKENS=300, OLLAMA_CONTEXT_WINDOW=4096)
    def test_token_budget_trims_oldest_messages_preserving_newest(self):
        conv = self.memory.create_conversation(self.employee1, title='Token Budget')
        # Each message ~400 chars -> ~104 estimated tokens; budget 300 allows at most 2 messages.
        self.memory.save_turn(
            employee=self.employee1,
            user_message='A' * 400,
            assistant_message='B' * 400,
            conversation=conv,
        )
        self.memory.save_turn(
            employee=self.employee1,
            user_message='C' * 400,
            assistant_message='D' * 400,
            conversation=conv,
        )

        window = self.memory.get_sliding_window_messages(conv, self.employee1)
        self.assertEqual(len(window), 2)
        self.assertEqual(window[0].content, 'C' * 400)
        self.assertEqual(window[1].content, 'D' * 400)

    def test_sliding_window_avoids_duplicating_current_user_message(self):
        conv = self.memory.create_conversation(self.employee1, title='Dedup')
        ChatMessage.objects.create(conversation=conv, role='user', content='First question')
        ChatMessage.objects.create(conversation=conv, role='assistant', content='First answer')
        ChatMessage.objects.create(conversation=conv, role='user', content='Second question')

        window = self.memory.get_sliding_window_messages(
            conv,
            self.employee1,
            current_message='Second question',
        )
        self.assertEqual([m.content for m in window], ['First question', 'First answer'])

    def test_cross_employee_access_and_missing_conversation_raise(self):
        conv = self.memory.save_turn(
            employee=self.employee1,
            user_message='Private message',
            assistant_message='Private reply',
        )

        with self.assertRaises(ConversationAccessDeniedError):
            self.memory.get_conversation_for_employee(conv.id, self.employee2)

        with self.assertRaises(ConversationAccessDeniedError):
            self.memory.get_sliding_window_messages(conv, self.employee2)

        with self.assertRaises(ConversationAccessDeniedError):
            self.memory.delete_conversation_for_employee(conv.id, self.employee2)

        with self.assertRaises(ConversationNotFoundError):
            self.memory.get_conversation_for_employee(uuid.uuid4(), self.employee1)

        with self.assertRaises(ConversationNotFoundError):
            self.memory.get_conversation_for_employee('not-a-uuid', self.employee1)
