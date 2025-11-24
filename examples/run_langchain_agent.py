"""
Example: Running a traditional LangChain agent.
Demonstrates the AgentExecutor approach for comparison.
"""

import asyncio

from config import setup_logging
from core.logging import get_logger
from agents.langchain import create_langchain_agent, LangChainAgentWrapper
from server import create_a2a_server

logger = get_logger(__name__)


async def main():
    """Run the LangChain agent example with A2A server."""
    setup_logging()

    logger.info("example_start", example="langchain_agent")

    # Create the agent using traditional LangChain approach
    agent_executor = create_langchain_agent(
        model_name="gpt-4",
        temperature=0.7,
        verbose=True
    )

    # Wrap for LangGraph compatibility
    wrapped_agent = LangChainAgentWrapper(agent_executor)

    logger.info("agent_created", approach="langchain_agent_executor")

    # Create A2A server
    server = create_a2a_server(
        wrapped_agent,
        agent_name="LangChain Agent",
        agent_description="A traditional LangChain agent with weather and time tools using AgentExecutor"
    )

    logger.info(
        "server_ready",
        url="http://localhost:8002",
        agent_card="http://localhost:8002/.well-known/agent-card.json"
    )

    # Run the server on a different port
    server.run(host="0.0.0.0", port=8002)


if __name__ == "__main__":
    asyncio.run(main())
