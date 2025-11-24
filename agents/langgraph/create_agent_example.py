"""
LangGraph agent using create_react_agent function approach.
This demonstrates the simpler, function-based agent creation pattern.
"""

from typing import Any

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from config import settings
from core.logging import get_logger
from core.logging.logger import log_agent_event
from core.memory import get_checkpointer

logger = get_logger(__name__)


# Define tools for the agent
@tool
def search_web(query: str) -> str:
    """
    Search the web for information.

    Args:
        query: Search query

    Returns:
        Search results
    """
    logger.info("tool_called", tool="search_web", query=query)
    # Placeholder implementation
    return f"Search results for: {query}"


@tool
def calculate(expression: str) -> str:
    """
    Evaluate a mathematical expression.

    Args:
        expression: Mathematical expression to evaluate

    Returns:
        Calculation result
    """
    logger.info("tool_called", tool="calculate", expression=expression)
    try:
        # Safe evaluation for simple math
        result = eval(expression, {"__builtins__": {}})
        return f"Result: {result}"
    except Exception as e:
        return f"Error: {str(e)}"


def create_simple_agent(
    model_name: str = "gpt-4",
    temperature: float = 0.7,
    use_checkpointing: bool = True
) -> Any:
    """
    Create a simple ReAct agent using LangGraph's create_react_agent.

    This approach uses the built-in create_react_agent function which:
    - Automatically creates a graph-based agent runtime
    - Handles tool calling and message routing
    - Provides a standard ReAct (Reasoning + Acting) pattern

    Args:
        model_name: Name of the language model to use
        temperature: Model temperature for generation
        use_checkpointing: Whether to enable checkpointing

    Returns:
        Configured LangGraph agent
    """
    log_agent_event(
        logger,
        "agent_creation_start",
        "simple_react_agent",
        model=model_name
    )

    # Initialize the language model
    llm = ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key=settings.openai_api_key
    )

    # Define available tools
    tools = [search_web, calculate]

    # Create checkpointer if enabled
    checkpointer = get_checkpointer() if use_checkpointing else None

    # Create the agent using create_react_agent
    # This function creates a graph with nodes for:
    # - Agent reasoning
    # - Tool execution
    # - Response generation
    agent = create_react_agent(
        llm,
        tools=tools,
        checkpointer=checkpointer
    )

    log_agent_event(
        logger,
        "agent_created",
        "simple_react_agent",
        tools=[tool.name for tool in tools],
        checkpointing=use_checkpointing
    )

    return agent


async def run_simple_agent_example() -> None:
    """
    Example of running the simple agent.
    Demonstrates basic invocation and streaming.
    """
    from core.logging.logger import LoggerContext

    # Create agent
    agent = create_simple_agent()

    # Run with trace context
    with LoggerContext() as trace_id:
        logger.info("running_simple_agent_example", trace_id=trace_id)

        # Example 1: Basic invocation
        input_data = {
            "messages": [
                HumanMessage(content="What is 15 * 23 + 45?")
            ]
        }

        config = {"configurable": {"thread_id": "example-thread-1"}}

        result = await agent.ainvoke(input_data, config=config)
        logger.info(
            "agent_result",
            messages=result.get("messages", [])
        )

        # Example 2: Streaming
        logger.info("streaming_example_start")

        stream_input = {
            "messages": [
                HumanMessage(content="Search for information about LangGraph")
            ]
        }

        async for chunk in agent.astream(stream_input, config=config):
            logger.debug("stream_chunk", chunk=chunk)

        logger.info("streaming_example_complete")


if __name__ == "__main__":
    import asyncio
    from config import setup_logging

    setup_logging()
    asyncio.run(run_simple_agent_example())
