"""Management command to test the Ollama connection and a basic LLM response."""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ai_assistant.services.llm_service import LLMService
from ai_assistant.services.ollama_service import OllamaService


class Command(BaseCommand):
    help = "Test the Ollama connection and generate a basic LLM response."

    def add_arguments(self, parser):
        parser.add_argument(
            '--model',
            type=str,
            default=None,
            help="Ollama model to use (defaults to OLLAMA_MODEL env var).",
        )
        parser.add_argument(
            '--prompt',
            type=str,
            default="Say 'hello' in one word.",
            help="Prompt to send to the LLM for the response test.",
        )
        parser.add_argument(
            '--no-generate',
            action='store_true',
            default=False,
            help="Only check connectivity; do not generate a response.",
        )

    def handle(self, *args, **options):
        base_url = getattr(settings, 'OLLAMA_BASE_URL', 'http://localhost:11434')
        model = options['model'] or getattr(settings, 'OLLAMA_MODEL', 'qwen2.5:1.5b')
        temperature = float(getattr(settings, 'OLLAMA_TEMPERATURE', 0.0))
        timeout = int(getattr(settings, 'OLLAMA_TIMEOUT', 60))

        provider = OllamaService(
            base_url=base_url,
            model=model,
            temperature=temperature,
            timeout=timeout,
        )
        service = LLMService(provider=provider)

        self.stdout.write(f"Ollama base URL: {base_url}")
        self.stdout.write(f"Configured model: {model}")

        health = service.health_check()
        if not health['server_available']:
            raise CommandError(
                f"Ollama server is not reachable at {base_url}. "
                "Ensure Ollama is running (e.g. `ollama serve`)."
            )
        self.stdout.write(self.style.SUCCESS("Ollama server is reachable."))

        available_models = health['available_models']
        if available_models:
            self.stdout.write("Available models:")
            for m in available_models:
                marker = " (configured)" if m == model or m.startswith(model + ':') else ""
                self.stdout.write(f"  - {m}{marker}")
        else:
            self.stdout.write(self.style.WARNING("No models listed by the server."))

        if not health['model_available']:
            self.stdout.write(
                self.style.WARNING(
                    f"Configured model '{model}' is not available. "
                    f"Pull it with: ollama pull {model}"
                )
            )

        if options['no_generate']:
            self.stdout.write(self.style.SUCCESS("Connectivity test complete."))
            return

        self.stdout.write(f"\nSending test prompt: '{options['prompt']}'")
        try:
            response = service.generate_response(options['prompt'])
            self.stdout.write(self.style.SUCCESS("LLM response:"))
            self.stdout.write(response)
        except Exception as exc:  # noqa: BLE001
            raise CommandError(f"LLM generation failed: {exc}")

        self.stdout.write(self.style.SUCCESS("\nOllama integration test complete."))
