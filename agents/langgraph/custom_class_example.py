"""
LangGraph multiagent system using custom class approach.
Implements a Supervisor architecture with specialized worker agents.
"""

from typing import Any, Literal, TypedDict, Annotated
import operator

from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent

from config import settings
from core.logging import get_logger
from core.logging.logger import log_agent_event
from core.memory import get_checkpointer

logger = get_logger(__name__)


# Define the state schema for the multiagent system
class AgentState(TypedDict):
    """
    State schema for the multiagent system.
    Accumulates messages and tracks the next agent to execute.
    """
    messages: Annotated[list[BaseMessage], operator.add]
    next: str


class WorkerAgent:
    """
    Worker agent specialized for a specific domain.
    Custom class approach for fine-grained control.
    """

    def __init__(
        self,
        name: str,
        description: str,
        tools: list[Any],
        model_name: str = "gpt-4",
        temperature: float = 0.7
    ):
        """
        Initialize worker agent.

        Args:
            name: Agent name
            description: Agent description and capabilities
            tools: List of tools available to this agent
            model_name: Language model to use
            temperature: Model temperature
        """
        self.name = name
        self.description = description
        self.tools = tools

        log_agent_event(
            logger,
            "worker_agent_init",
            name,
            description=description
        )

        # Initialize the language model
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            api_key=settings.openai_api_key
        )

        # Create system prompt
        self.system_prompt = f"""You are {name}.
{description}

Use your tools to help accomplish the task. When done, respond with FINISH."""

        # Create the agent using create_react_agent
        self.agent = create_react_agent(
            self.llm,
            tools=self.tools,
        )

    async def execute(self, state: AgentState) -> dict[str, Any]:
        """
        Execute the worker agent.

        Args:
            state: Current agent state

        Returns:
            Updated state
        """
        log_agent_event(
            logger,
            "worker_execution_start",
            self.name,
            message_count=len(state["messages"])
        )

        # Add system prompt
        messages = [
            HumanMessage(content=self.system_prompt)
        ] + state["messages"]

        # Invoke the agent
        result = await self.agent.ainvoke({"messages": messages})

        log_agent_event(
            logger,
            "worker_execution_complete",
            self.name
        )

        return {"messages": result["messages"]}


class SupervisorAgent:
    """
    Supervisor agent that coordinates worker agents.
    Routes tasks to appropriate workers based on capabilities.
    """

    def __init__(
        self,
        workers: list[WorkerAgent],
        model_name: str = "gpt-4",
        temperature: float = 0.0
    ):
        """
        Initialize supervisor agent.

        Args:
            workers: List of worker agents to supervise
            model_name: Language model to use
            temperature: Model temperature (0.0 for deterministic routing)
        """
        self.workers = workers
        self.worker_names = [w.name for w in workers]

        log_agent_event(
            logger,
            "supervisor_agent_init",
            "supervisor",
            workers=self.worker_names
        )

        # Initialize the language model
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            api_key=settings.openai_api_key
        )

        # Create supervisor prompt
        worker_descriptions = "\n".join(
            f"- {w.name}: {w.description}"
            for w in workers
        )

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"""You are a supervisor managing these workers:

{worker_descriptions}

Given the user request, decide which worker should handle it next.
Respond with just the worker name, or FINISH if the task is complete.

Available workers: {', '.join(self.worker_names)}"""),
            MessagesPlaceholder(variable_name="messages"),
            ("human", "Who should work on this next?")
        ])

        # Create routing chain
        self.chain = self.prompt | self.llm

    async def route(self, state: AgentState) -> dict[str, str]:
        """
        Route to the next worker or finish.

        Args:
            state: Current agent state

        Returns:
            Dictionary with next agent to execute
        """
        log_agent_event(
            logger,
            "supervisor_routing",
            "supervisor"
        )

        # Get routing decision
        result = await self.chain.ainvoke({"messages": state["messages"]})

        # Extract next agent
        next_agent = result.content.strip()

        # Validate routing decision
        if next_agent not in self.worker_names and next_agent != "FINISH":
            next_agent = "FINISH"

        log_agent_event(
            logger,
            "supervisor_routed",
            "supervisor",
            next_agent=next_agent
        )

        return {"next": next_agent}


def create_multiagent_system(
    use_checkpointing: bool = True
) -> Any:
    """
    Create a multiagent system using custom class approach.

    This demonstrates the Supervisor architecture where:
    - A supervisor agent coordinates multiple worker agents
    - Each worker is specialized for specific tasks
    - The supervisor routes work based on capabilities

    Args:
        use_checkpointing: Whether to enable checkpointing

    Returns:
        Configured multiagent graph
    """
    from langchain_core.tools import tool

    log_agent_event(
        logger,
        "multiagent_system_creation_start",
        "supervisor_system"
    )

    # Define tools for research worker
    @tool
    def search_database(query: str) -> str:
        """Search internal database for information."""
        logger.info("tool_called", tool="search_database", query=query)
        return f"Database results for: {query}"

    # Define tools for analysis worker
    @tool
    def analyze_data(data: str) -> str:
        """Analyze data and provide insights."""
        logger.info("tool_called", tool="analyze_data")
        return f"Analysis complete for data: {data[:50]}..."

    # Create worker agents
    research_worker = WorkerAgent(
        name="Researcher",
        description="Specialized in finding and gathering information",
        tools=[search_database]
    )

    analysis_worker = WorkerAgent(
        name="Analyst",
        description="Specialized in analyzing data and providing insights",
        tools=[analyze_data]
    )

    workers = [research_worker, analysis_worker]

    # Create supervisor
    supervisor = SupervisorAgent(workers)

    # Build the graph
    workflow = StateGraph(AgentState)

    # Add nodes for each worker
    for worker in workers:
        workflow.add_node(worker.name, worker.execute)

    # Add supervisor node
    workflow.add_node("supervisor", supervisor.route)

    # Define edges
    # Workers always route back to supervisor
    for worker in workers:
        workflow.add_edge(worker.name, "supervisor")

    # Supervisor routes to workers or finish
    conditional_map = {worker.name: worker.name for worker in workers}
    conditional_map["FINISH"] = END

    workflow.add_conditional_edges(
        "supervisor",
        lambda x: x["next"],
        conditional_map
    )

    # Set entry point
    workflow.set_entry_point("supervisor")

    # Compile the graph
    checkpointer = get_checkpointer() if use_checkpointing else None
    graph = workflow.compile(checkpointer=checkpointer)

    log_agent_event(
        logger,
        "multiagent_system_created",
        "supervisor_system",
        workers=[w.name for w in workers],
        checkpointing=use_checkpointing
    )

    return graph


async def run_multiagent_example() -> None:
    """
    Example of running the multiagent system.
    """
    from core.logging.logger import LoggerContext

    # Create multiagent system
    system = create_multiagent_system()

    # Run with trace context
    with LoggerContext() as trace_id:
        logger.info("running_multiagent_example", trace_id=trace_id)

        # Example invocation
        input_data = {
            "messages": [
                HumanMessage(
                    content="Research information about LangGraph and analyze its architecture"
                )
            ],
            "next": "supervisor"
        }

        config = {"configurable": {"thread_id": "multiagent-example-1"}}

        result = await system.ainvoke(input_data, config=config)
        logger.info(
            "multiagent_result",
            message_count=len(result.get("messages", []))
        )


if __name__ == "__main__":
    import asyncio
    from config import setup_logging

    setup_logging()
    asyncio.run(run_multiagent_example())
