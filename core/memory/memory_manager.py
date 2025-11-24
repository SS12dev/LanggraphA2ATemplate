"""
Memory management for agent conversations.
Handles conversation history, context management, and memory optimization.
"""

from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.memory import BaseMemory

from core.logging import get_logger

logger = get_logger(__name__)


class MemoryManager:
    """
    Manages conversation memory and context for agents.
    Provides methods for adding, retrieving, and managing conversation history.
    """

    def __init__(
        self,
        max_history_length: int = 50,
        summarize_threshold: int = 30
    ):
        """
        Initialize memory manager.

        Args:
            max_history_length: Maximum number of messages to keep in history
            summarize_threshold: Number of messages before triggering summarization
        """
        self.max_history_length = max_history_length
        self.summarize_threshold = summarize_threshold
        self.logger = get_logger(__name__)

    def add_message(
        self,
        messages: list[BaseMessage],
        message: BaseMessage
    ) -> list[BaseMessage]:
        """
        Add a message to conversation history.

        Args:
            messages: Current message history
            message: New message to add

        Returns:
            Updated message history
        """
        messages.append(message)

        # Trim history if it exceeds max length
        if len(messages) > self.max_history_length:
            self.logger.debug(
                "memory_trimmed",
                original_length=len(messages),
                new_length=self.max_history_length
            )
            messages = messages[-self.max_history_length:]

        return messages

    def get_recent_messages(
        self,
        messages: list[BaseMessage],
        count: int = 10
    ) -> list[BaseMessage]:
        """
        Get the most recent messages from history.

        Args:
            messages: Full message history
            count: Number of recent messages to retrieve

        Returns:
            Recent messages
        """
        return messages[-count:] if len(messages) > count else messages

    def should_summarize(self, messages: list[BaseMessage]) -> bool:
        """
        Check if conversation history should be summarized.

        Args:
            messages: Current message history

        Returns:
            True if summarization is needed
        """
        return len(messages) >= self.summarize_threshold

    def create_context_window(
        self,
        messages: list[BaseMessage],
        window_size: int = 20
    ) -> dict[str, Any]:
        """
        Create a context window for the agent.

        Args:
            messages: Full message history
            window_size: Size of the context window

        Returns:
            Context dictionary with recent and summary information
        """
        recent_messages = self.get_recent_messages(messages, window_size)

        context = {
            "recent_messages": recent_messages,
            "total_message_count": len(messages),
            "should_summarize": self.should_summarize(messages)
        }

        self.logger.debug(
            "context_window_created",
            window_size=len(recent_messages),
            total_messages=len(messages)
        )

        return context

    @staticmethod
    def format_messages_for_prompt(messages: list[BaseMessage]) -> str:
        """
        Format messages for inclusion in a prompt.

        Args:
            messages: Messages to format

        Returns:
            Formatted string representation
        """
        formatted = []
        for msg in messages:
            role = "Human" if isinstance(msg, HumanMessage) else "AI"
            formatted.append(f"{role}: {msg.content}")
        return "\n".join(formatted)
