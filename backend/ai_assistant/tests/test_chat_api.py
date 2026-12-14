"""
Unit tests for AI Assistant Chat API.

Tests cover:
- Authentication requirements
- Input validation
- Successful responses
- Error handling (rate limiting, timeouts, Ollama failures)
- Cross-employee data isolation
"""

from unittest.mock import MagicMock, patch

from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from ai_assistant.agent.exceptions import AgentTimeoutError, AgentExecutionError
from team.models import TeamMember
from tasks.models import Task


class ChatAPITestCase(TestCase):
    """Test chat API endpoint."""

    @classmethod
    def setUpTestData(cls):
        cls.employee1 = TeamMember.objects.create(
            full_name='Alice Engineer',
            email='alice@taskflow.io',
            role='Backend Engineer',
            user_role=TeamMember.Role.EMPLOYEE,
            department=TeamMember.Department.ENGINEERING,
        )
        cls.employee1.generate_auth_token()

        cls.employee2 = TeamMember.objects.create(
            full_name='Bob Designer',
            email='bob@taskflow.io',
            role='UI Designer',
            user_role=TeamMember.Role.EMPLOYEE,
            department=TeamMember.Department.DESIGN,
        )
        cls.employee2.generate_auth_token()

        cls.task1 = Task.objects.create(
            title='API Integration',
            description='Implement REST API',
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.HIGH,
            assignee=cls.employee1,
            tags='backend,api',
        )
        cls.task2 = Task.objects.create(
            title='Write Tests',
            description='Unit tests for API',
            status=Task.Status.TODO,
            priority=Task.Priority.MEDIUM,
            assignee=cls.employee1,
            tags='backend,testing',
        )
        cls.task3 = Task.objects.create(
            title='Design Review',
            description='Review mockups',
            status=Task.Status.IN_REVIEW,
            priority=Task.Priority.HIGH,
            assignee=cls.employee2,
            tags='design,review',
        )

    def setUp(self):
        self.client = APIClient()
        self.chat_url = reverse('ai-chat')
        self.health_url = reverse('ai-health')

    def _authenticate(self, employee: TeamMember):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {employee.auth_token}')

    def test_unauthenticated_request_returns_401(self):
        response = self.client.post(self.chat_url, {'message': 'Hello'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token invalid_token')
        response = self.client.post(self.chat_url, {'message': 'Hello'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_empty_message_returns_400(self):
        self._authenticate(self.employee1)
        response = self.client.post(self.chat_url, {'message': ''}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertIn('errors', response.data)

    def test_whitespace_only_message_returns_400(self):
        self._authenticate(self.employee1)
        response = self.client.post(self.chat_url, {'message': '   '}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_message_field_returns_400(self):
        self._authenticate(self.employee1)
        response = self.client.post(self.chat_url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_message_too_long_returns_400(self):
        self._authenticate(self.employee1)
        long_message = 'x' * 4001
        response = self.client.post(self.chat_url, {'message': long_message}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('ai_assistant.api.views.get_chat_service')
    def test_successful_chat_response(self, mock_get_service):
        self._authenticate(self.employee1)

        mock_service = MagicMock()
        mock_service.process_message.return_value = {
            'success': True,
            'answer': 'You have 2 tasks: API Integration (in progress) and Write Tests (todo).',
            'tool_calls': [
                {'tool': 'get_my_tasks', 'args': {}, 'result': {'count': 2, 'total_count': 2}}
            ],
            'execution_time_ms': 1250,
        }
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'What are my tasks?'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('2 tasks', response.data['answer'])
        self.assertEqual(len(response.data['tool_calls']), 1)
        self.assertEqual(response.data['tool_calls'][0]['tool'], 'get_my_tasks')
        self.assertEqual(response.data['execution_time_ms'], 1250)

        mock_service.process_message.assert_called_once()
        call_args = mock_service.process_message.call_args
        self.assertEqual(call_args[1]['employee'], self.employee1)
        self.assertEqual(call_args[1]['message'], 'What are my tasks?')

    @patch('ai_assistant.api.views.get_chat_service')
    def test_greeting_without_tools(self, mock_get_service):
        self._authenticate(self.employee1)

        mock_service = MagicMock()
        mock_service.process_message.return_value = {
            'success': True,
            'answer': 'Hello! How can I help you with your tasks today?',
            'tool_calls': [],
            'execution_time_ms': 150,
        }
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'Hello!'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('Hello', response.data['answer'])
        self.assertEqual(response.data['tool_calls'], [])

    @patch('ai_assistant.api.views.get_chat_service')
    def test_agent_timeout_returns_504(self, mock_get_service):
        self._authenticate(self.employee1)

        mock_service = MagicMock()
        mock_service.process_message.side_effect = AgentTimeoutError('Timed out')
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'Complex question'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_504_GATEWAY_TIMEOUT)
        self.assertFalse(response.data['success'])
        self.assertIn('timed out', response.data['message'].lower())

    @patch('ai_assistant.api.views.get_chat_service')
    def test_agent_execution_error_returns_500(self, mock_get_service):
        self._authenticate(self.employee1)

        mock_service = MagicMock()
        mock_service.process_message.side_effect = AgentExecutionError('Ollama unavailable')
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'What are my tasks?'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertFalse(response.data['success'])
        self.assertIn('error', response.data['message'].lower())

    @patch('ai_assistant.api.views.get_chat_service')
    def test_chat_service_error_returns_500(self, mock_get_service):
        self._authenticate(self.employee1)

        mock_service = MagicMock()
        mock_service.process_message.side_effect = Exception('Unexpected error')
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'What are my tasks?'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertFalse(response.data['success'])

    @patch('ai_assistant.api.views.get_chat_service')
    def test_cross_employee_isolation(self, mock_get_service):
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        self._authenticate(self.employee1)
        mock_service.process_message.return_value = {
            'success': True,
            'answer': 'You have 2 tasks.',
            'tool_calls': [{'tool': 'get_my_tasks', 'args': {}, 'result': {'total_count': 2}}],
            'execution_time_ms': 500,
        }
        response1 = self.client.post(self.chat_url, {'message': 'My tasks?'}, format='json')
        self.assertEqual(response1.status_code, status.HTTP_200_OK)

        self._authenticate(self.employee2)
        mock_service.process_message.return_value = {
            'success': True,
            'answer': 'You have 1 task.',
            'tool_calls': [{'tool': 'get_my_tasks', 'args': {}, 'result': {'total_count': 1}}],
            'execution_time_ms': 500,
        }
        response2 = self.client.post(self.chat_url, {'message': 'My tasks?'}, format='json')
        self.assertEqual(response2.status_code, status.HTTP_200_OK)

        self.assertEqual(mock_service.process_message.call_count, 2)

        calls = mock_service.process_message.call_args_list
        self.assertEqual(calls[0][1]['employee'], self.employee1)
        self.assertEqual(calls[1][1]['employee'], self.employee2)

    @patch('ai_assistant.api.views.get_chat_service')
    def test_agent_error_response_format(self, mock_get_service):
        self._authenticate(self.employee1)

        from ai_assistant.api.services import ChatServiceError
        mock_service = MagicMock()
        mock_service.process_message.side_effect = ChatServiceError(
            message='Agent failed',
            status_code=400,
            details={'agent_error': 'Tool not found'}
        )
        mock_get_service.return_value = mock_service

        response = self.client.post(
            self.chat_url,
            {'message': 'Bad request'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], 'Agent failed')
        self.assertIn('agent_error', response.data['errors'])

class ChatHealthAPITestCase(TestCase):
    """Test chat health endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.health_url = reverse('ai-health')

    @patch('ai_assistant.api.views.get_chat_service')
    def test_health_check_no_auth_required(self, mock_get_service):
        mock_agent = MagicMock()
        mock_agent.health_check.return_value = {
            'agent_ready': True,
            'model': 'qwen2.5:1.5b',
            'supports_native_tool_calling': False,
            'max_tool_calls': 5,
            'timeout_seconds': 120,
            'provider': {'server_available': True, 'model_available': True},
        }
        mock_service = MagicMock()
        mock_service.agent = mock_agent
        mock_get_service.return_value = mock_service

        response = self.client.get(self.health_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertTrue(response.data['agent']['agent_ready'])

    @patch('ai_assistant.api.views.get_chat_service')
    def test_health_check_shows_tool_calling_support(self, mock_get_service):
        mock_agent = MagicMock()
        mock_agent.health_check.return_value = {
            'supports_native_tool_calling': False,
            'model': 'qwen2.5:1.5b',
        }
        mock_service = MagicMock()
        mock_service.agent = mock_agent
        mock_get_service.return_value = mock_service

        response = self.client.get(self.health_url)
        self.assertFalse(response.data['agent']['supports_native_tool_calling'])


@override_settings(REST_FRAMEWORK={
    'DEFAULT_THROTTLE_RATES': {'chat': '2/minute'},
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.UserRateThrottle'],
})
class ChatRateLimitTestCase(TestCase):
    """Test rate limiting on chat endpoint."""

    @classmethod
    def setUpTestData(cls):
        cls.employee = TeamMember.objects.create(
            full_name='Rate Limit Test',
            email='ratelimit@taskflow.io',
            role='Engineer',
            user_role=TeamMember.Role.EMPLOYEE,
        )
        cls.employee.generate_auth_token()

    def setUp(self):
        self.client = APIClient()
        self.chat_url = reverse('ai-chat')
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.employee.auth_token}')

    @patch('ai_assistant.api.views.get_chat_service')
    def test_rate_limit_enforced(self, mock_get_service):
        mock_service = MagicMock()
        mock_service.process_message.return_value = {
            'success': True,
            'answer': 'OK',
            'tool_calls': [],
            'execution_time_ms': 100,
        }
        mock_get_service.return_value = mock_service

        for i in range(2):
            response = self.client.post(self.chat_url, {'message': f'Test {i}'}, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK, f'Request {i+1} failed')

        response = self.client.post(self.chat_url, {'message': 'Test 3'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertFalse(response.data['success'])