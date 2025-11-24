"""
Logger utilities for deployment-level logging.
Provides context-aware logging with trace IDs and structured fields.
"""

import uuid
from contextvars import ContextVar
from typing import Any, Optional

from config.logging_config import get_logger

# Context variable for request/trace ID
trace_id_var: ContextVar[Optional[str]] = ContextVar("trace_id", default=None)


class LoggerContext:
    """Context manager for adding trace ID to logs."""

    def __init__(self, trace_id: Optional[str] = None):
        self.trace_id = trace_id or str(uuid.uuid4())
        self.token = None

    def __enter__(self) -> str:
        """Enter context and set trace ID."""
        self.token = trace_id_var.set(self.trace_id)
        return self.trace_id

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context and reset trace ID."""
        if self.token:
            trace_id_var.reset(self.token)


def log_agent_event(
    logger: Any,
    event_type: str,
    agent_name: str,
    **kwargs: Any
) -> None:
    """
    Log agent-specific events with structured data.

    Args:
        logger: Structlog logger instance
        event_type: Type of event (e.g., 'agent_start', 'tool_call', 'error')
        agent_name: Name of the agent
        **kwargs: Additional event data
    """
    trace_id = trace_id_var.get()
    logger.info(
        event_type,
        agent=agent_name,
        trace_id=trace_id,
        **kwargs
    )


def log_a2a_event(
    logger: Any,
    event_type: str,
    direction: str,
    **kwargs: Any
) -> None:
    """
    Log A2A protocol events.

    Args:
        logger: Structlog logger instance
        event_type: Type of event (e.g., 'request', 'response', 'error')
        direction: Direction of communication ('incoming' or 'outgoing')
        **kwargs: Additional event data
    """
    trace_id = trace_id_var.get()
    logger.info(
        f"a2a_{event_type}",
        direction=direction,
        trace_id=trace_id,
        **kwargs
    )
