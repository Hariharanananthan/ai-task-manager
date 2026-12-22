"""Live Ollama integration tests for Phase 5.1 multi-turn memory.

Separated from mocked unit/API tests. Run explicitly with:
  RUN_OLLAMA_TESTS=1 python manage.py test ai_assistant/tests --pattern="test_ollama_integration.py"
"""

import os
import unittest
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from tasks.models import Task
from team.models import TeamMember


@unittest.skipUnless(
    os.environ.get('RUN_OLLAMA_TESTS') == '1',
    'Set RUN_OLLAMA_TESTS=1 to run live Ollama integration tests.',
)
class OllamaConversationIntegrationTestCase(TestCase):
    """Live multi-turn tests against the configured local Ollama model."""

    @classmethod
    def setUpTestData(cls):
        cls.employee = TeamMember.objects.create(
            full_name='Ollama Test Employee',
            email='ollama_emp@taskflow.io',
            role='Backend Engineer',
            user_role=TeamMember.Role.EMPLOYEE,
        )
        cls.employee.generate_auth_token()

        today = date.today()
        Task.objects.create(
            title='Fix overdue API rate limiter',
            status=Task.Status.TODO,
            priority=Task.Priority.URGENT,
            due_date=today - timedelta(days=2),
            assignee=cls.employee,
        )
        Task.objects.create(
            title='Prepare today sprint notes',
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.MEDIUM,
            due_date=today,
            assignee=cls.employee,
        )
        Task.objects.create(
            title='Deploy tomorrow hotfix',
            status=Task.Status.TODO,
            priority=Task.Priority.HIGH,
            due_date=today + timedelta(days=1),
            assignee=cls.employee,
        )

    def setUp(self):
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.employee.auth_token}')
        self.chat_url = reverse('ai-chat')

    def test_example_1_python_followup(self):
        res1 = self.client.post(self.chat_url, {'message': 'Do you know Python?'}, format='json')
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        conv_id = str(res1.data['conversation_id'])

        res2 = self.client.post(
            self.chat_url,
            {'message': 'Where can I learn that?', 'conversation_id': conv_id},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertIn('python', res2.data['answer'].lower())

    def test_example_2_pending_to_overdue_followup(self):
        res1 = self.client.post(
            self.chat_url,
            {'message': 'What are my pending tasks?'},
            format='json',
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        conv_id = str(res1.data['conversation_id'])

        res2 = self.client.post(
            self.chat_url,
            {'message': 'Which of those are overdue?', 'conversation_id': conv_id},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertIn('rate limiter', res2.data['answer'].lower())

    def test_example_3_today_to_tomorrow_followup(self):
        res1 = self.client.post(
            self.chat_url,
            {'message': 'Show my tasks for today.'},
            format='json',
        )
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        conv_id = str(res1.data['conversation_id'])

        res2 = self.client.post(
            self.chat_url,
            {'message': 'What about tomorrow?', 'conversation_id': conv_id},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertIn('hotfix', res2.data['answer'].lower())
