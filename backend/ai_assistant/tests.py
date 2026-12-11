"""Unit tests for the AI Assistant LLM service using mocked providers.

Uses SimpleTestCase (no database required) because all tests are fully mocked.
"""

from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from ai_assistant.exceptions import (
    OllamaConnectionError,
    OllamaModelUnavailableError,
    OllamaServiceError,
    OllamaTimeoutError,
)
from ai_assistant.services.llm_service import LLMService
from ai_assistant.services.ollama_service import OllamaService


class OllamaServiceTestCase(SimpleTestCase):
    """Tests for OllamaService using a mocked langchain ChatOllama client."""

    def _make_provider(self, **kwargs):
        defaults = dict(
            base_url='http://localhost:11434',
            model='qwen2.5:1.5b',
            temperature=0.0,
            timeout=30,
        )
        defaults.update(kwargs)
        return OllamaService(**defaults)

    @patch('ai_assistant.services.ollama_service.ChatOllama')
    def test_generate_returns_llm_content(self, mock_chat):
        mock_instance = MagicMock()
        mock_instance.invoke.return_value.content = 'The capital of France is Paris.'
        mock_chat.return_value = mock_instance

        provider = self._make_provider()
        result = provider.generate("What is the capital of France?")

        self.assertEqual(result, 'The capital of France is Paris.')
        mock_chat.assert_called_once_with(
            base_url='http://localhost:11434',
            model='qwen2.5:1.5b',
            temperature=0.0,
            timeout=30,
        )
        mock_instance.invoke.assert_called_once()

    @patch('ai_assistant.services.ollama_service.ChatOllama')
    def test_generate_overrides_temperature(self, mock_chat):
        mock_instance = MagicMock()
        mock_instance.invoke.return_value.content = 'response'
        mock_chat.return_value = mock_instance

        provider = self._make_provider()
        provider.generate("prompt", temperature=0.7)

        self.assertEqual(mock_instance.temperature, 0.7)
        mock_instance.invoke.assert_called_once()

    @patch('ai_assistant.services.ollama_service.ollama.Client')
    def test_list_available_models(self, mock_client_class):
        mock_client = MagicMock()
        mock_client.list.return_value = {
            'models': [
                {'name': 'qwen2.5:1.5b'},
                {'name': 'phi3:mini'},
                {'model': 'llama3.2:1b'},
            ]
        }
        mock_client_class.return_value = mock_client

        provider = self._make_provider()
        models = provider.list_available_models()

        self.assertEqual(models, ['qwen2.5:1.5b', 'phi3:mini', 'llama3.2:1b'])
        mock_client_class.assert_called_once_with(host='http://localhost:11434')

    @patch('ai_assistant.services.ollama_service.OllamaService.list_available_models')
    def test_is_model_available_true(self, mock_list):
        mock_list.return_value = ['qwen2.5:1.5b', 'phi3:mini']
        provider = self._make_provider()
        self.assertTrue(provider.is_model_available('qwen2.5:1.5b'))

    @patch('ai_assistant.services.ollama_service.OllamaService.list_available_models')
    def test_is_model_available_false(self, mock_list):
        mock_list.return_value = ['phi3:mini']
        provider = self._make_provider()
        self.assertFalse(provider.is_model_available('qwen2.5:1.5b'))

    @patch('ai_assistant.services.ollama_service.OllamaService.list_available_models')
    def test_is_available_true_when_models_listed(self, mock_list):
        mock_list.return_value = ['qwen2.5:1.5b']
        provider = self._make_provider()
        self.assertTrue(provider.is_available())

    @patch(
        'ai_assistant.services.ollama_service.OllamaService.list_available_models',
        side_effect=OllamaConnectionError('down'),
    )
    def test_is_available_false_when_server_down(self, mock_list):
        provider = self._make_provider()
        self.assertFalse(provider.is_available())

    @patch('ai_assistant.services.ollama_service.ollama.Client')
    def test_list_models_connection_error(self, mock_client_class):
        mock_client = MagicMock()
        mock_client.list.side_effect = ConnectionError('refused')
        mock_client_class.return_value = mock_client

        provider = self._make_provider()
        with self.assertRaises(OllamaConnectionError):
            provider.list_available_models()

    @patch('ai_assistant.services.ollama_service.ChatOllama')
    def test_generate_wraps_connection_error(self, mock_chat):
        mock_instance = MagicMock()
        mock_instance.invoke.side_effect = ConnectionError('refused')
        mock_chat.return_value = mock_instance

        provider = self._make_provider()
        with self.assertRaises(OllamaConnectionError):
            provider.generate("prompt")

    @patch('ai_assistant.services.ollama_service.ChatOllama')
    def test_generate_wraps_timeout(self, mock_chat):
        mock_instance = MagicMock()
        mock_instance.invoke.side_effect = TimeoutError('timed out')
        mock_chat.return_value = mock_instance

        provider = self._make_provider()
        with self.assertRaises(OllamaTimeoutError):
            provider.generate("prompt")


class LLMServiceTestCase(SimpleTestCase):
    """Tests for the high-level LLMService using a stubbed provider."""

    class StubProvider:
        def __init__(self, model='stub:model', base_url='http://stub', available=True):
            self.model = model
            self.base_url = base_url
            self._available = available

        def generate(self, prompt, temperature=None):
            if not prompt or not prompt.strip():
                raise ValueError("Prompt must not be empty.")
            return f"echo:{prompt}"

        def is_available(self):
            return self._available

        def list_available_models(self):
            return [self.model, 'other:model']

        def is_model_available(self, model_name):
            return model_name == self.model

    def test_generate_response_returns_provider_output(self):
        service = LLMService(provider=self.StubProvider())
        result = service.generate_response("hello")
        self.assertEqual(result, 'echo:hello')

    def test_generate_response_rejects_empty_prompt(self):
        service = LLMService(provider=self.StubProvider())
        with self.assertRaises(ValueError):
            service.generate_response("")
        with self.assertRaises(ValueError):
            service.generate_response("   ")

    def test_health_check_reports_model_available(self):
        service = LLMService(provider=self.StubProvider(available=True))
        health = service.health_check()
        self.assertTrue(health['server_available'])
        self.assertTrue(health['model_available'])
        self.assertEqual(health['configured_model'], 'stub:model')
        self.assertIn('stub:model', health['available_models'])

    def test_health_check_reports_server_unavailable(self):
        service = LLMService(provider=self.StubProvider(available=False))
        health = service.health_check()
        self.assertFalse(health['server_available'])
        self.assertFalse(health['model_available'])
        self.assertEqual(health['available_models'], [])

    @override_settings(
        OLLAMA_BASE_URL='http://localhost:11434',
        OLLAMA_MODEL='qwen2.5:1.5b',
        OLLAMA_TEMPERATURE=0.0,
        OLLAMA_TIMEOUT=30,
    )
    def test_settings_are_readable(self):
        from django.conf import settings

        self.assertEqual(settings.OLLAMA_BASE_URL, 'http://localhost:11434')
        self.assertEqual(settings.OLLAMA_MODEL, 'qwen2.5:1.5b')
        self.assertEqual(settings.OLLAMA_TEMPERATURE, 0.0)
        self.assertEqual(settings.OLLAMA_TIMEOUT, 30)
