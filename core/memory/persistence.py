"""
Persistence layer for LangGraph checkpointing.
Supports multiple backends: SQLite, Redis, and in-memory.
"""

from pathlib import Path
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from config import settings
from core.logging import get_logger

logger = get_logger(__name__)


def get_checkpointer() -> BaseCheckpointSaver:
    """
    Get the appropriate checkpointer based on configuration.

    Returns:
        BaseCheckpointSaver: Configured checkpoint saver

    Raises:
        ValueError: If unsupported checkpoint backend is specified
    """
    backend = settings.langgraph_checkpoint_backend

    try:
        if backend == "sqlite":
            # Ensure database directory exists
            db_path = Path(settings.sqlite_db_path)
            db_path.parent.mkdir(parents=True, exist_ok=True)

            logger.info(
                "checkpoint_backend_initialized",
                backend="sqlite",
                path=str(db_path)
            )
            return SqliteSaver.from_conn_string(str(db_path))

        elif backend == "redis":
            # Redis checkpointer (requires custom implementation or third-party package)
            logger.warning(
                "redis_checkpointer_not_fully_implemented",
                fallback="memory"
            )
            # TODO: Implement Redis checkpointer when available
            # For now, fall back to memory
            return MemorySaver()

        elif backend == "memory":
            logger.info(
                "checkpoint_backend_initialized",
                backend="memory"
            )
            return MemorySaver()

        else:
            raise ValueError(
                f"Unsupported checkpoint backend: {backend}. "
                f"Supported backends: sqlite, redis, memory"
            )

    except Exception as e:
        logger.error(
            "checkpoint_backend_initialization_failed",
            backend=backend,
            error=str(e)
        )
        raise


class PersistenceManager:
    """
    Manager for agent persistence and state recovery.
    Handles checkpoint lifecycle and state management.
    """

    def __init__(self, checkpointer: BaseCheckpointSaver):
        """
        Initialize persistence manager.

        Args:
            checkpointer: Checkpoint saver instance
        """
        self.checkpointer = checkpointer
        self.logger = get_logger(__name__)

    async def save_checkpoint(
        self,
        thread_id: str,
        checkpoint_data: dict[str, Any]
    ) -> None:
        """
        Save a checkpoint for a conversation thread.

        Args:
            thread_id: Unique identifier for the conversation thread
            checkpoint_data: Data to checkpoint
        """
        try:
            self.logger.debug(
                "checkpoint_save",
                thread_id=thread_id
            )
            # Checkpoint saving is handled by LangGraph automatically
            # This method is for custom checkpoint operations if needed

        except Exception as e:
            self.logger.error(
                "checkpoint_save_failed",
                thread_id=thread_id,
                error=str(e)
            )
            raise

    async def load_checkpoint(
        self,
        thread_id: str
    ) -> dict[str, Any] | None:
        """
        Load a checkpoint for a conversation thread.

        Args:
            thread_id: Unique identifier for the conversation thread

        Returns:
            Checkpoint data or None if not found
        """
        try:
            self.logger.debug(
                "checkpoint_load",
                thread_id=thread_id
            )
            # Checkpoint loading is handled by LangGraph automatically
            # This method is for custom checkpoint operations if needed
            return None

        except Exception as e:
            self.logger.error(
                "checkpoint_load_failed",
                thread_id=thread_id,
                error=str(e)
            )
            raise
