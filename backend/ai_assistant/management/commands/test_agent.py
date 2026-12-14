"""
Django management command to test the AI agent with tool calling.

Usage:
    python manage.py test_agent --employee <email> --question "What are my tasks?"
    python manage.py test_agent --employee <email> --question "Show me overdue tasks"
    python manage.py test_agent --health-check
"""

import json

from django.core.management.base import BaseCommand, CommandError

from ai_assistant.agent import create_agent_service
from team.models import TeamMember


class Command(BaseCommand):
    """Test the AI agent with tool calling."""

    help = 'Test the AI agent with tool calling for a specific employee.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--employee',
            type=str,
            help='Email of the employee to test as',
        )
        parser.add_argument(
            '--question',
            type=str,
            help='Question to ask the agent',
        )
        parser.add_argument(
            '--health-check',
            action='store_true',
            help='Run agent health check only',
        )
        parser.add_argument(
            '--timeout',
            type=int,
            default=120,
            help='Execution timeout in seconds (default: 120)',
        )
        parser.add_argument(
            '--max-tool-calls',
            type=int,
            default=5,
            help='Maximum tool calls per execution (default: 5)',
        )
        parser.add_argument(
            '--json',
            action='store_true',
            help='Output result as JSON',
        )

    def handle(self, *args, **options):
        health_check = options['health_check']
        employee_email = options['employee']
        question = options['question']
        timeout = options['timeout']
        max_tool_calls = options['max_tool_calls']
        output_json = options['json']

        agent = create_agent_service(
            timeout=timeout,
            max_tool_calls=max_tool_calls,
        )

        if health_check:
            self.stdout.write('Running agent health check...')
            health = agent.health_check()
            if output_json:
                self.stdout.write(json.dumps(health, indent=2, default=str))
            else:
                self._print_health(health)
            return

        if not employee_email:
            raise CommandError('--employee is required unless --health-check is used')

        if not question:
            raise CommandError('--question is required unless --health-check is used')

        try:
            employee = TeamMember.objects.get(email=employee_email)
        except TeamMember.DoesNotExist:
            raise CommandError(f'Employee with email "{employee_email}" not found')

        if not employee.auth_token:
            employee.generate_auth_token()
            self.stdout.write(
                self.style.WARNING(f'Generated auth token for {employee_email}')
            )

        self.stdout.write(f'Testing agent as {employee.full_name} ({employee.email})')
        self.stdout.write(f'Question: {question}')
        self.stdout.write('-' * 60)

        result = agent.run(question, employee)

        if output_json:
            self.stdout.write(json.dumps({
                'success': result.success,
                'answer': result.answer,
                'tool_calls': result.tool_calls,
                'error': result.error,
                'execution_time_ms': result.execution_time_ms,
            }, indent=2, default=str))
        else:
            self._print_result(result)

    def _print_health(self, health: dict):
        self.stdout.write(self.style.SUCCESS('Agent Health Check'))
        self.stdout.write(f"  Agent Ready: {health.get('agent_ready')}")
        self.stdout.write(f"  Model: {health.get('model')}")
        self.stdout.write(f"  Native Tool Calling: {health.get('supports_native_tool_calling')}")
        self.stdout.write(f"  Max Tool Calls: {health.get('max_tool_calls')}")
        self.stdout.write(f"  Timeout: {health.get('timeout_seconds')}s")
        provider = health.get('provider', {})
        self.stdout.write(f"  Provider Server Available: {provider.get('server_available')}")
        self.stdout.write(f"  Provider Model Available: {provider.get('model_available')}")
        self.stdout.write(f"  Provider Configured Model: {provider.get('configured_model')}")

    def _print_result(self, result):
        if result.success:
            self.stdout.write(self.style.SUCCESS('Agent Response:'))
            self.stdout.write(result.answer)
        else:
            self.stdout.write(self.style.ERROR('Agent Error:'))
            self.stdout.write(result.answer)
            if result.error:
                self.stdout.write(f'Error: {result.error}')

        if result.tool_calls:
            self.stdout.write('\n' + self.style.HTTP_INFO('Tool Calls Made:'))
            for i, call in enumerate(result.tool_calls, 1):
                self.stdout.write(f'  {i}. {call["tool"]}')
                self.stdout.write(f'     Args: {call["args"]}')
                result_summary = call['result']
                if isinstance(result_summary, dict):
                    if 'count' in result_summary:
                        self.stdout.write(f'     Result: {result_summary["count"]} items (total: {result_summary.get("total_count", "?")})')
                    elif 'total' in result_summary:
                        self.stdout.write(f'     Result: Statistics - {result_summary["total"]} total tasks')
                    elif 'error' in result_summary:
                        self.stdout.write(self.style.ERROR(f'     Error: {result_summary["error"]}'))
                    else:
                        self.stdout.write(f'     Result: {str(result_summary)[:100]}...')
                else:
                    self.stdout.write(f'     Result: {str(result_summary)[:100]}...')

        self.stdout.write(f'\nExecution time: {result.execution_time_ms}ms')