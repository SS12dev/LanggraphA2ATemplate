"""
Agent Skills implementation for A2A Protocol.
Skills define the capabilities that agents can expose to other agents.
"""

from typing import Any, Callable
from pydantic import BaseModel, Field

from core.logging import get_logger

logger = get_logger(__name__)


class AgentSkill(BaseModel):
    """
    Represents a single agent skill in the A2A protocol.
    A skill is a discrete capability that can be invoked.
    """

    id: str = Field(
        description="Unique identifier for the skill"
    )
    name: str = Field(
        description="Human-readable name of the skill"
    )
    description: str = Field(
        description="Detailed description of what the skill does"
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="JSON Schema describing the skill's input parameters"
    )
    returns: dict[str, Any] = Field(
        default_factory=dict,
        description="JSON Schema describing the skill's return value"
    )
    examples: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Example invocations of the skill"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "id": "summarize_text",
                "name": "Summarize Text",
                "description": "Summarize a given text into key points",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to summarize"
                        },
                        "max_length": {
                            "type": "integer",
                            "description": "Maximum summary length"
                        }
                    },
                    "required": ["text"]
                },
                "returns": {
                    "type": "object",
                    "properties": {
                        "summary": {
                            "type": "string",
                            "description": "Generated summary"
                        }
                    }
                }
            }]
        }
    }


class SkillRegistry:
    """
    Registry for managing agent skills.
    Provides registration, lookup, and execution of skills.
    """

    def __init__(self):
        """Initialize the skill registry."""
        self._skills: dict[str, AgentSkill] = {}
        self._handlers: dict[str, Callable] = {}
        self.logger = get_logger(__name__)

    def register_skill(
        self,
        skill: AgentSkill,
        handler: Callable
    ) -> None:
        """
        Register a skill with its handler function.

        Args:
            skill: AgentSkill definition
            handler: Callable that implements the skill
        """
        self._skills[skill.id] = skill
        self._handlers[skill.id] = handler

        self.logger.info(
            "skill_registered",
            skill_id=skill.id,
            skill_name=skill.name
        )

    def get_skill(self, skill_id: str) -> AgentSkill | None:
        """
        Retrieve a skill by ID.

        Args:
            skill_id: Unique skill identifier

        Returns:
            AgentSkill or None if not found
        """
        return self._skills.get(skill_id)

    def list_skills(self) -> list[AgentSkill]:
        """
        List all registered skills.

        Returns:
            List of all skills
        """
        return list(self._skills.values())

    async def execute_skill(
        self,
        skill_id: str,
        **parameters: Any
    ) -> dict[str, Any]:
        """
        Execute a registered skill.

        Args:
            skill_id: Unique skill identifier
            **parameters: Skill parameters

        Returns:
            Skill execution result

        Raises:
            ValueError: If skill not found
        """
        if skill_id not in self._handlers:
            raise ValueError(f"Skill not found: {skill_id}")

        skill = self._skills[skill_id]
        handler = self._handlers[skill_id]

        self.logger.info(
            "skill_execution_start",
            skill_id=skill_id,
            skill_name=skill.name
        )

        try:
            result = await handler(**parameters)

            self.logger.info(
                "skill_execution_complete",
                skill_id=skill_id,
                success=True
            )

            return result

        except Exception as e:
            self.logger.error(
                "skill_execution_failed",
                skill_id=skill_id,
                error=str(e)
            )
            raise

    def to_dict_list(self) -> list[dict[str, Any]]:
        """
        Convert skills to dictionary list for agent card.

        Returns:
            List of skill dictionaries
        """
        return [skill.model_dump() for skill in self._skills.values()]
