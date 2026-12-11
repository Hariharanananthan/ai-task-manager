"""
AI Assistant Tools Package.

Phase 2: Secure Employee Task Tools.
Provides LangChain-compatible read-only tools for retrieving employee-specific task information.
"""

from ai_assistant.tools.employee_tasks import (
    GetMyTasksTool,
    GetTasksByStatusTool,
    GetTasksByDateTool,
    GetTasksByPriorityTool,
    GetOverdueTasksTool,
    GetTaskStatisticsTool,
    SearchMyTasksTool,
    create_employee_task_tools,
)

__all__ = [
    'GetMyTasksTool',
    'GetTasksByStatusTool',
    'GetTasksByDateTool',
    'GetTasksByPriorityTool',
    'GetOverdueTasksTool',
    'GetTaskStatisticsTool',
    'SearchMyTasksTool',
    'create_employee_task_tools',
]