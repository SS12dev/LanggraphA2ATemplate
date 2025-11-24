"""
Example: Running a LangGraph agent created with create_react_agent.
Demonstrates the simple function-based approach.
"""

import asyncio

from config import setup_logging
from core.logging import get_logger
from agents.langgraph import create_simple_agent
from server import create_a2a_server

logger = get_logger(__name__)


async def main():
    """Run the simple agent example with A2A server."""
    setup_logging()

    logger.info("example_start", example="langgraph_create_agent")

    # Create the agent using create_react_agent approach
    agent = create_simple_agent(
        model_name="gpt-4",
        temperature=0.7,
        use_checkpointing=True
    )

    logger.info("agent_created", approach="create_react_agent")

    # Create A2A server
    server = create_a2a_server(
        agent,
        agent_name="Simple ReAct Agent",
        agent_description="A simple agent with search and calculation capabilities using create_react_agent"
    )

    logger.info(
        "server_ready",
        url=f"http://{server.app.root_path}:8000",
        agent_card="http://localhost:8000/.well-known/agent-card.json"
    )

    # Run the server
    server.run(host="0.0.0.0", port=8000)


if __name__ == "__main__":
    asyncio.run(main())
