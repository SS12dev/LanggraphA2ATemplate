"""
Example: Running a LangGraph multiagent system with custom classes.
Demonstrates the Supervisor architecture with worker agents.
"""

import asyncio

from config import setup_logging
from core.logging import get_logger
from agents.langgraph import create_multiagent_system
from server import create_a2a_server

logger = get_logger(__name__)


async def main():
    """Run the multiagent system example with A2A server."""
    setup_logging()

    logger.info("example_start", example="langgraph_custom_multiagent")

    # Create the multiagent system using custom class approach
    multiagent_system = create_multiagent_system(
        use_checkpointing=True
    )

    logger.info("multiagent_system_created", approach="custom_supervisor")

    # Create A2A server
    server = create_a2a_server(
        multiagent_system,
        agent_name="Supervisor Multiagent System",
        agent_description="A multiagent system with supervisor coordination and specialized worker agents"
    )

    logger.info(
        "server_ready",
        url="http://localhost:8001",
        agent_card="http://localhost:8001/.well-known/agent-card.json"
    )

    # Run the server on a different port
    server.run(host="0.0.0.0", port=8001)


if __name__ == "__main__":
    asyncio.run(main())
