"""
A2A Protocol client implementation.
Enables communication with A2A-compliant agents.
"""

from typing import Any, AsyncIterator
import json

import httpx
from pydantic import BaseModel

from core.logging import get_logger
from core.logging.logger import log_a2a_event, LoggerContext

logger = get_logger(__name__)


class AgentCardResponse(BaseModel):
    """Model for agent card response."""
    name: str
    description: str
    version: str
    skills: list[dict[str, Any]]
    endpoints: dict[str, str]
    metadata: dict[str, Any]


class A2AClient:
    """
    Client for communicating with A2A-compliant agents.
    Provides methods for discovery, invocation, and skill execution.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 30.0
    ):
        """
        Initialize A2A client.

        Args:
            base_url: Base URL of the A2A server
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.logger = get_logger(__name__)
        self._agent_card: AgentCardResponse | None = None

        self.logger.info(
            "a2a_client_initialized",
            base_url=base_url
        )

    async def get_agent_card(self) -> AgentCardResponse:
        """
        Retrieve the agent card from the A2A server.

        Returns:
            AgentCardResponse with agent capabilities

        Raises:
            httpx.HTTPError: If request fails
        """
        log_a2a_event(
            self.logger,
            "agent_card_request",
            "outgoing"
        )

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/.well-known/agent-card.json"
            )
            response.raise_for_status()

            data = response.json()
            self._agent_card = AgentCardResponse(**data)

            log_a2a_event(
                self.logger,
                "agent_card_received",
                "incoming",
                agent=self._agent_card.name
            )

            return self._agent_card

    async def invoke(
        self,
        message: str,
        thread_id: str | None = None,
        metadata: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Invoke the agent synchronously.

        Args:
            message: Input message for the agent
            thread_id: Optional thread ID for conversation continuity
            metadata: Optional metadata

        Returns:
            Agent response dictionary

        Raises:
            httpx.HTTPError: If request fails
        """
        with LoggerContext() as trace_id:
            log_a2a_event(
                self.logger,
                "invoke_request",
                "outgoing",
                trace_id=trace_id,
                message=message
            )

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/v1/invoke",
                    json={
                        "message": message,
                        "thread_id": thread_id,
                        "metadata": metadata or {}
                    }
                )
                response.raise_for_status()

                result = response.json()

                log_a2a_event(
                    self.logger,
                    "invoke_response",
                    "incoming",
                    trace_id=trace_id,
                    status=result.get("status")
                )

                return result

    async def stream(
        self,
        message: str,
        thread_id: str | None = None,
        metadata: dict[str, Any] | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        """
        Stream agent responses.

        Args:
            message: Input message for the agent
            thread_id: Optional thread ID for conversation continuity
            metadata: Optional metadata

        Yields:
            Response chunks from the agent

        Raises:
            httpx.HTTPError: If request fails
        """
        with LoggerContext() as trace_id:
            log_a2a_event(
                self.logger,
                "stream_request",
                "outgoing",
                trace_id=trace_id
            )

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/v1/stream",
                    json={
                        "message": message,
                        "thread_id": thread_id,
                        "metadata": metadata or {}
                    }
                ) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]  # Remove "data: " prefix
                            try:
                                chunk = json.loads(data)
                                yield chunk
                            except json.JSONDecodeError:
                                self.logger.warning(
                                    "stream_chunk_decode_error",
                                    data=data
                                )

            log_a2a_event(
                self.logger,
                "stream_complete",
                "incoming",
                trace_id=trace_id
            )

    async def invoke_skill(
        self,
        skill_id: str,
        **parameters: Any
    ) -> dict[str, Any]:
        """
        Invoke a specific skill on the agent.

        Args:
            skill_id: Skill identifier
            **parameters: Skill parameters

        Returns:
            Skill execution result

        Raises:
            httpx.HTTPError: If request fails
        """
        with LoggerContext() as trace_id:
            log_a2a_event(
                self.logger,
                "skill_invoke_request",
                "outgoing",
                trace_id=trace_id,
                skill_id=skill_id
            )

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/v1/skills/{skill_id}",
                    json={
                        "skill_id": skill_id,
                        "parameters": parameters
                    }
                )
                response.raise_for_status()

                result = response.json()

                log_a2a_event(
                    self.logger,
                    "skill_invoke_response",
                    "incoming",
                    trace_id=trace_id,
                    status=result.get("status")
                )

                return result

    async def health_check(self) -> dict[str, Any]:
        """
        Check agent health status.

        Returns:
            Health status dictionary

        Raises:
            httpx.HTTPError: If request fails
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()

    async def discover_skills(self) -> list[dict[str, Any]]:
        """
        Discover available skills from the agent.

        Returns:
            List of skill definitions

        Raises:
            httpx.HTTPError: If request fails
        """
        if not self._agent_card:
            await self.get_agent_card()

        return self._agent_card.skills if self._agent_card else []


async def example_client_usage():
    """Example usage of the A2A client."""
    from config import setup_logging

    setup_logging()

    # Initialize client
    client = A2AClient("http://localhost:8000")

    # Get agent card
    card = await client.get_agent_card()
    logger.info("agent_discovered", name=card.name, skills=len(card.skills))

    # Invoke agent
    result = await client.invoke(
        "What is 25 * 16?",
        thread_id="example-thread"
    )
    logger.info("invoke_result", result=result)

    # Stream responses
    logger.info("streaming_example_start")
    async for chunk in client.stream(
        "Search for information about A2A protocol",
        thread_id="example-thread"
    ):
        logger.info("stream_chunk", chunk=chunk)

    # Check health
    health = await client.health_check()
    logger.info("health_check", status=health)


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_client_usage())
