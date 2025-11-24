"""
LangChain agent implementation using traditional LangChain patterns.
This demonstrates the classic AgentExecutor approach for comparison.

Note: LangGraph is now the recommended approach for production agents,
but this example shows how to use traditional LangChain for simpler use cases.
"""

from typing import Any

from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI

from config import settings
from core.logging import get_logger
from core.logging.logger import log_agent_event
from core.memory import MemoryManager

logger = get_logger(__name__)


# Define tools
@tool
def get_weather(location: str) -> str:
    """
    Get weather information for a location.

    Args:
        location: City or location name

    Returns:
        Weather information
    """
    logger.info("tool_called", tool="get_weather", location=location)
    return f"Weather in {location}: Sunny, 72°F"


@tool
def get_time(timezone: str = "UTC") -> str:
    """
    Get current time in a timezone.

    Args:
        timezone: Timezone name

    Returns:
        Current time
    """
    from datetime import datetime
    logger.info("tool_called", tool="get_time", timezone=timezone)
    return f"Current time in {timezone}: {datetime.now().isoformat()}"


def create_langchain_agent(
    model_name: str = "gpt-4",
    temperature: float = 0.7,
    verbose: bool = True
) -> AgentExecutor:
    """
    Create a LangChain agent using AgentExecutor.

    This uses the traditional LangChain pattern with:
    - OpenAI Functions for tool calling
    - AgentExecutor for orchestration
    - Standard prompt templates

    Args:
        model_name: Name of the language model
        temperature: Model temperature
        verbose: Enable verbose logging

    Returns:
        Configured AgentExecutor
    """
    log_agent_event(
        logger,
        "langchain_agent_creation_start",
        "langchain_agent",
        model=model_name
    )

    # Initialize the language model
    llm = ChatOpenAI(
        model=model_name,
        temperature=temperature,
        api_key=settings.openai_api_key
    )

    # Define available tools
    tools = [get_weather, get_time]

    # Create prompt template
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a helpful assistant with access to tools.
Use the tools when needed to help answer questions.
Be concise and clear in your responses."""),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    # Create the agent
    agent = create_openai_functions_agent(
        llm=llm,
        tools=tools,
        prompt=prompt
    )

    # Create agent executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=verbose,
        max_iterations=settings.langgraph_recursion_limit,
        handle_parsing_errors=True
    )

    log_agent_event(
        logger,
        "langchain_agent_created",
        "langchain_agent",
        tools=[t.name for t in tools]
    )

    return agent_executor


class LangChainAgentWrapper:
    """
    Wrapper for LangChain agents to provide LangGraph-compatible interface.
    Bridges the gap between traditional LangChain and modern LangGraph patterns.
    """

    def __init__(
        self,
        agent_executor: AgentExecutor,
        memory_manager: MemoryManager | None = None
    ):
        """
        Initialize wrapper.

        Args:
            agent_executor: LangChain AgentExecutor instance
            memory_manager: Optional memory manager for conversation history
        """
        self.agent_executor = agent_executor
        self.memory_manager = memory_manager or MemoryManager()
        self.logger = get_logger(__name__)

    async def ainvoke(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Invoke the agent (LangGraph-compatible interface).

        Args:
            input_data: Input dictionary with 'messages' key
            config: Optional configuration

        Returns:
            Result dictionary with 'messages' key
        """
        log_agent_event(
            logger,
            "langchain_wrapper_invoke_start",
            "langchain_wrapper"
        )

        try:
            # Extract input from messages
            messages = input_data.get("messages", [])
            if not messages:
                return {"messages": []}

            last_message = messages[-1]
            input_text = (
                last_message.content
                if hasattr(last_message, "content")
                else str(last_message)
            )

            # Invoke agent
            result = await self.agent_executor.ainvoke({
                "input": input_text,
                "chat_history": messages[:-1]
            })

            # Convert result to LangGraph format
            output_message = AIMessage(content=result["output"])

            log_agent_event(
                logger,
                "langchain_wrapper_invoke_complete",
                "langchain_wrapper"
            )

            return {"messages": messages + [output_message]}

        except Exception as e:
            self.logger.error(
                "langchain_wrapper_invoke_failed",
                error=str(e)
            )
            raise

    async def astream(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any] | None = None
    ):
        """
        Stream agent responses (LangGraph-compatible interface).

        Args:
            input_data: Input dictionary with 'messages' key
            config: Optional configuration

        Yields:
            Response chunks
        """
        log_agent_event(
            logger,
            "langchain_wrapper_stream_start",
            "langchain_wrapper"
        )

        # Extract input
        messages = input_data.get("messages", [])
        if not messages:
            return

        last_message = messages[-1]
        input_text = (
            last_message.content
            if hasattr(last_message, "content")
            else str(last_message)
        )

        # Stream agent execution
        # Note: AgentExecutor doesn't natively support streaming,
        # so we invoke and yield the final result
        result = await self.agent_executor.ainvoke({
            "input": input_text,
            "chat_history": messages[:-1]
        })

        output_message = AIMessage(content=result["output"])

        yield {"messages": messages + [output_message]}

        log_agent_event(
            logger,
            "langchain_wrapper_stream_complete",
            "langchain_wrapper"
        )


async def run_langchain_example() -> None:
    """
    Example of running the LangChain agent.
    """
    from core.logging.logger import LoggerContext

    # Create agent
    agent_executor = create_langchain_agent()
    wrapper = LangChainAgentWrapper(agent_executor)

    # Run with trace context
    with LoggerContext() as trace_id:
        logger.info("running_langchain_example", trace_id=trace_id)

        # Example invocation
        input_data = {
            "messages": [
                HumanMessage(content="What's the weather in San Francisco?")
            ]
        }

        result = await wrapper.ainvoke(input_data)
        logger.info(
            "langchain_result",
            messages=result.get("messages", [])
        )


if __name__ == "__main__":
    import asyncio
    from config import setup_logging

    setup_logging()
    asyncio.run(run_langchain_example())
