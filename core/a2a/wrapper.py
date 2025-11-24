"""
A2A Protocol Wrapper for LangGraph agents.
Wraps LangGraph agents to enable A2A protocol communication.
"""

from typing import Any, AsyncIterator

from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig

from core.logging import get_logger
from core.logging.logger import log_a2a_event
from .agent_card import AgentCard
from .skills import SkillRegistry

logger = get_logger(__name__)


class A2AWrapper:
    """
    Wraps a LangGraph agent to enable A2A protocol communication.
    Handles message translation, skill invocation, and protocol compliance.
    """

    def __init__(
        self,
        agent: Any,
        agent_card: AgentCard,
        skill_registry: SkillRegistry | None = None
    ):
        """
        Initialize A2A wrapper.

        Args:
            agent: LangGraph agent instance
            agent_card: Agent card describing capabilities
            skill_registry: Optional skill registry for skill-based invocation
        """
        self.agent = agent
        self.agent_card = agent_card
        self.skill_registry = skill_registry or SkillRegistry()
        self.logger = get_logger(__name__)

    async def invoke(
        self,
        message: str,
        config: RunnableConfig | None = None,
        **kwargs: Any
    ) -> dict[str, Any]:
        """
        Invoke the agent with an A2A message.

        Args:
            message: Input message
            config: Optional runnable configuration
            **kwargs: Additional parameters

        Returns:
            Response dictionary following A2A protocol
        """
        log_a2a_event(
            self.logger,
            "request",
            "incoming",
            message=message
        )

        try:
            # Convert A2A message to LangGraph format
            input_data = {
                "messages": [HumanMessage(content=message)]
            }

            # Invoke agent
            result = await self.agent.ainvoke(input_data, config=config)

            # Extract response
            response = self._extract_response(result)

            log_a2a_event(
                self.logger,
                "response",
                "outgoing",
                response=response
            )

            return {
                "status": "success",
                "response": response,
                "metadata": {
                    "agent": self.agent_card.name,
                    "version": self.agent_card.version
                }
            }

        except Exception as e:
            self.logger.error(
                "a2a_invoke_failed",
                error=str(e)
            )

            return {
                "status": "error",
                "error": str(e),
                "metadata": {
                    "agent": self.agent_card.name
                }
            }

    async def stream(
        self,
        message: str,
        config: RunnableConfig | None = None,
        **kwargs: Any
    ) -> AsyncIterator[dict[str, Any]]:
        """
        Stream agent responses following A2A protocol.

        Args:
            message: Input message
            config: Optional runnable configuration
            **kwargs: Additional parameters

        Yields:
            Response chunks following A2A protocol
        """
        log_a2a_event(
            self.logger,
            "stream_request",
            "incoming",
            message=message
        )

        try:
            # Convert A2A message to LangGraph format
            input_data = {
                "messages": [HumanMessage(content=message)]
            }

            # Stream agent responses
            async for chunk in self.agent.astream(input_data, config=config):
                response_chunk = self._extract_response(chunk)

                yield {
                    "status": "streaming",
                    "chunk": response_chunk,
                    "metadata": {
                        "agent": self.agent_card.name
                    }
                }

            # Final message
            yield {
                "status": "complete",
                "metadata": {
                    "agent": self.agent_card.name
                }
            }

        except Exception as e:
            self.logger.error(
                "a2a_stream_failed",
                error=str(e)
            )

            yield {
                "status": "error",
                "error": str(e),
                "metadata": {
                    "agent": self.agent_card.name
                }
            }

    async def invoke_skill(
        self,
        skill_id: str,
        **parameters: Any
    ) -> dict[str, Any]:
        """
        Invoke a specific skill by ID.

        Args:
            skill_id: Skill identifier
            **parameters: Skill parameters

        Returns:
            Skill execution result
        """
        log_a2a_event(
            self.logger,
            "skill_request",
            "incoming",
            skill_id=skill_id
        )

        try:
            result = await self.skill_registry.execute_skill(
                skill_id,
                **parameters
            )

            return {
                "status": "success",
                "result": result,
                "metadata": {
                    "skill_id": skill_id,
                    "agent": self.agent_card.name
                }
            }

        except Exception as e:
            self.logger.error(
                "skill_invocation_failed",
                skill_id=skill_id,
                error=str(e)
            )

            return {
                "status": "error",
                "error": str(e),
                "metadata": {
                    "skill_id": skill_id,
                    "agent": self.agent_card.name
                }
            }

    def _extract_response(self, result: Any) -> str:
        """
        Extract response from LangGraph result.

        Args:
            result: LangGraph agent result

        Returns:
            Extracted response string
        """
        # Handle different result formats
        if isinstance(result, dict):
            if "messages" in result:
                messages = result["messages"]
                if messages and len(messages) > 0:
                    last_message = messages[-1]
                    if isinstance(last_message, AIMessage):
                        return last_message.content
                    return str(last_message)
            return str(result)

        return str(result)

    def get_agent_card(self) -> dict[str, Any]:
        """
        Get agent card in A2A protocol format.

        Returns:
            Agent card dictionary
        """
        return self.agent_card.model_dump()
