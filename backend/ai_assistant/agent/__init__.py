"""
AI Agent Package.

Phase 3: AI Agent with Tool Calling.
Provides LangChain agent with secure employee task tools integration.
"""

from ai_assistant.agent.agent_service import (
    AgentService,
    AgentExecutionError,
    AgentTimeoutError,
    ToolCallingUnsupportedError,
    create_agent_service,
)

__all__ = [
    'AgentService',
    'AgentExecutionError',
    'AgentTimeoutError',
    'ToolCallingUnsupportedError',
    'create_agent_service',
]