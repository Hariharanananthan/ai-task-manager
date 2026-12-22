"""API integration tests for persistent conversations, memory window, and cross-employee isolation."""

import uuid
from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from ai_assistant.agent.agent_service import AgentResult
from ai_assistant.agent.exceptions import AgentTimeoutError
from ai_assistant.api.services import ChatService
from ai_assistant.models import ChatMessage, Conversation
from team.models import TeamMember


class ConversationMemoryAPITestCase(TestCase):
    """End-to-end API tests (mocking only the LLM agent) for Phase 5.1."""

    @classmethod
    def setUpTestData(cls):
        cls.employee1 = TeamMember.objects.create(
            full_name='Alice Engineer',
            email='api_alice@taskflow.io',
            role='Backend Engineer',
            user_role=TeamMember.Role.EMPLOYEE,
        )
        cls.employee1.generate_auth_token()

        cls.employee2 = TeamMember.objects.create(
            full_name='Bob Designer',
            email='api_bob@taskflow.io',
            role='UI Designer',
            user_role=TeamMember.Role.EMPLOYEE,
        )
        cls.employee2.generate_auth_token()

    def setUp(self):
        self.client = APIClient()
        self.chat_url = reverse('ai-chat')
        self.conversations_url = reverse('ai-conversation-list')

    def _auth(self, employee: TeamMember):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {employee.auth_token}')

    @patch('ai_assistant.api.views.get_chat_service')
    def test_chat_creates_and_continues_conversation_with_history(self, mock_get_service):
        mock_agent = MagicMock()
        mock_agent.timeout = 60
        mock_agent.run.side_effect = [
            AgentResult(success=True, answer='Yes, I know Python.', tool_calls=[], execution_time_ms=120),
            AgentResult(
                success=True,
                answer='You can learn Python on python.org.',
                tool_calls=[],
                execution_time_ms=140,
            ),
        ]
        mock_get_service.return_value = ChatService(agent=mock_agent)

        self._auth(self.employee1)

        # First turn without conversation_id creates a new conversation
        res1 = self.client.post(self.chat_url, {'message': 'Do you know Python?'}, format='json')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        conv_id = str(res1.data['conversation_id'])
        self.assertEqual(res1.data['conversation_title'], 'Do you know Python?')
        self.assertEqual(ChatMessage.objects.filter(conversation_id=conv_id).count(), 2)

        # Second turn with conversation_id restores prior messages into agent history
        res2 = self.client.post(
            self.chat_url,
            {'message': 'Where can I learn that?', 'conversation_id': conv_id},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(str(res2.data['conversation_id']), conv_id)
        self.assertEqual(ChatMessage.objects.filter(conversation_id=conv_id).count(), 4)

        second_call_history = mock_agent.run.call_args_list[1][1]['history']
        self.assertEqual(
            [m.content for m in second_call_history],
            ['Do you know Python?', 'Yes, I know Python.'],
        )

    @patch('ai_assistant.api.views.get_chat_service')
    def test_failed_llm_response_does_not_corrupt_history(self, mock_get_service):
        mock_agent = MagicMock()
        mock_agent.timeout = 60
        mock_agent.run.side_effect = [
            AgentResult(success=True, answer='Initial reply.', tool_calls=[], execution_time_ms=100),
            AgentTimeoutError('Timed out'),
        ]
        mock_get_service.return_value = ChatService(agent=mock_agent)

        self._auth(self.employee1)
        res1 = self.client.post(self.chat_url, {'message': 'First message'}, format='json')
        conv_id = str(res1.data['conversation_id'])

        res_fail = self.client.post(
            self.chat_url,
            {'message': 'Second message that fails', 'conversation_id': conv_id},
            format='json',
        )
        self.assertEqual(res_fail.status_code, status.HTTP_504_GATEWAY_TIMEOUT)
        # Only the original 2 messages remain — no orphaned user message was stored.
        self.assertEqual(ChatMessage.objects.filter(conversation_id=conv_id).count(), 2)

        # Also verify a failed first turn does not leave an empty Conversation behind.
        mock_agent.run.side_effect = [AgentTimeoutError('Timed out')]
        before_count = Conversation.objects.count()
        res_new_fail = self.client.post(self.chat_url, {'message': 'Should not persist'}, format='json')
        self.assertEqual(res_new_fail.status_code, status.HTTP_504_GATEWAY_TIMEOUT)
        self.assertEqual(Conversation.objects.count(), before_count)

    @override_settings(AI_MEMORY_WINDOW_SIZE=2)
    @patch('ai_assistant.api.views.get_chat_service')
    def test_conversation_list_detail_pagination_delete_and_isolation(self, mock_get_service):
        mock_agent = MagicMock()
        mock_agent.timeout = 60
        mock_agent.run.return_value = AgentResult(
            success=True, answer='Reply', tool_calls=[], execution_time_ms=50
        )
        mock_get_service.return_value = ChatService(agent=mock_agent)

        self._auth(self.employee1)
        conv_ids = []
        for i in range(3):
            res = self.client.post(self.chat_url, {'message': f'Topic {i}'}, format='json')
            conv_ids.append(str(res.data['conversation_id']))

        # Continue first conversation so it has 4 messages in DB while window size is 2
        self.client.post(
            self.chat_url,
            {'message': 'Follow-up on Topic 0', 'conversation_id': conv_ids[0]},
            format='json',
        )
        self.assertEqual(ChatMessage.objects.filter(conversation_id=conv_ids[0]).count(), 4)

        # List with pagination (page_size=2)
        list_res = self.client.get(self.conversations_url, {'page': 1, 'page_size': 2})
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(list_res.data['count'], 3)
        self.assertEqual(len(list_res.data['results']), 2)
        self.assertIsNotNone(list_res.data['next'])

        # Restore messages for conversation 0 (page_size=2 pagination check)
        detail_url = reverse('ai-conversation-detail', args=[conv_ids[0]])
        detail_res = self.client.get(detail_url, {'page': 1, 'page_size': 2})
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_res.data['count'], 4)
        self.assertEqual([m['content'] for m in detail_res.data['results']], ['Topic 0', 'Reply'])

        # Cross-employee isolation: employee2 cannot list, read, continue, or delete employee1's conv
        self._auth(self.employee2)
        emp2_list = self.client.get(self.conversations_url)
        self.assertEqual(emp2_list.status_code, status.HTTP_200_OK)
        self.assertEqual(emp2_list.data['count'], 0)

        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(detail_url).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.post(
                self.chat_url,
                {'message': 'Hijack', 'conversation_id': conv_ids[0]},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Unauthenticated requests return 401
        self.client.credentials()
        self.assertEqual(self.client.get(self.conversations_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_401_UNAUTHORIZED)

        # Owner deletes conversation -> 200, subsequent GET returns 404
        self._auth(self.employee1)
        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.get(reverse('ai-conversation-detail', args=[uuid.uuid4()])).status_code,
            status.HTTP_404_NOT_FOUND,
        )
