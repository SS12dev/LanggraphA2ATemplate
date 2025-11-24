"""
Agent Card implementation for A2A Protocol.
Agent cards describe agent capabilities, skills, and metadata.
"""

from typing import Any
from pydantic import BaseModel, Field

from config import settings
from core.logging import get_logger

logger = get_logger(__name__)


class AgentCard(BaseModel):
    """
    A2A Agent Card following the protocol specification.
    This is the digital identity of an A2A-enabled agent.
    """

    name: str = Field(
        description="Human-readable name of the agent"
    )
    description: str = Field(
        description="Description of the agent's purpose and capabilities"
    )
    version: str = Field(
        default="1.0.0",
        description="Agent version"
    )
    skills: list[dict[str, Any]] = Field(
        default_factory=list,
        description="List of skills the agent can perform"
    )
    endpoints: dict[str, str] = Field(
        default_factory=dict,
        description="API endpoints for agent communication"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional agent metadata"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "name": "Research Agent",
                "description": "An agent specialized in research and information gathering",
                "version": "1.0.0",
                "skills": [
                    {
                        "id": "web_search",
                        "name": "Web Search",
                        "description": "Search the web for information"
                    }
                ],
                "endpoints": {
                    "invoke": "/api/v1/invoke",
                    "stream": "/api/v1/stream"
                },
                "metadata": {
                    "author": "Your Organization",
                    "created": "2025-01-01"
                }
            }]
        }
    }


def create_agent_card(
    name: str | None = None,
    description: str | None = None,
    skills: list[dict[str, Any]] | None = None,
    version: str = "1.0.0",
    **metadata: Any
) -> AgentCard:
    """
    Create an agent card with default values from settings.

    Args:
        name: Agent name (defaults to settings)
        description: Agent description (defaults to settings)
        skills: List of agent skills
        version: Agent version
        **metadata: Additional metadata

    Returns:
        AgentCard instance
    """
    card = AgentCard(
        name=name or settings.a2a_agent_name,
        description=description or settings.a2a_agent_description,
        version=version,
        skills=skills or [],
        endpoints={
            "invoke": f"{settings.a2a_server_base_url}/api/v1/invoke",
            "stream": f"{settings.a2a_server_base_url}/api/v1/stream",
            "card": f"{settings.a2a_server_base_url}/.well-known/agent-card.json"
        },
        metadata={
            "environment": settings.environment,
            **metadata
        }
    )

    logger.info(
        "agent_card_created",
        name=card.name,
        version=card.version,
        skill_count=len(card.skills)
    )

    return card


def save_agent_card(card: AgentCard, path: str) -> None:
    """
    Save agent card to a JSON file.

    Args:
        card: AgentCard instance to save
        path: File path to save to
    """
    import json
    from pathlib import Path

    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        json.dump(card.model_dump(), f, indent=2)

    logger.info(
        "agent_card_saved",
        path=str(file_path)
    )
