"""Tests for A2A protocol implementation."""

import pytest
from unittest.mock import Mock, AsyncMock

from core.a2a import AgentCard, create_agent_card, AgentSkill, SkillRegistry, A2AWrapper


class TestAgentCard:
    """Test agent card functionality."""

    def test_create_agent_card(self):
        """Test agent card creation."""
        card = create_agent_card(
            name="Test Agent",
            description="A test agent",
            version="1.0.0"
        )

        assert card.name == "Test Agent"
        assert card.description == "A test agent"
        assert card.version == "1.0.0"
        assert "invoke" in card.endpoints
        assert "stream" in card.endpoints

    def test_agent_card_validation(self):
        """Test agent card Pydantic validation."""
        card = AgentCard(
            name="Test",
            description="Test agent",
            version="1.0.0"
        )

        assert isinstance(card.skills, list)
        assert isinstance(card.endpoints, dict)
        assert isinstance(card.metadata, dict)


class TestSkills:
    """Test skill registry functionality."""

    def test_skill_creation(self):
        """Test skill creation."""
        skill = AgentSkill(
            id="test_skill",
            name="Test Skill",
            description="A test skill",
            parameters={
                "type": "object",
                "properties": {
                    "input": {"type": "string"}
                }
            }
        )

        assert skill.id == "test_skill"
        assert skill.name == "Test Skill"

    def test_skill_registry(self):
        """Test skill registry operations."""
        registry = SkillRegistry()

        skill = AgentSkill(
            id="test_skill",
            name="Test Skill",
            description="A test skill"
        )

        async def handler(**kwargs):
            return {"result": "success"}

        registry.register_skill(skill, handler)

        # Test retrieval
        retrieved = registry.get_skill("test_skill")
        assert retrieved.id == "test_skill"

        # Test listing
        skills = registry.list_skills()
        assert len(skills) == 1

    @pytest.mark.asyncio
    async def test_skill_execution(self):
        """Test skill execution."""
        registry = SkillRegistry()

        skill = AgentSkill(
            id="echo",
            name="Echo",
            description="Echo input"
        )

        async def echo_handler(message: str):
            return {"echo": message}

        registry.register_skill(skill, echo_handler)

        result = await registry.execute_skill("echo", message="hello")
        assert result["echo"] == "hello"


class TestA2AWrapper:
    """Test A2A wrapper functionality."""

    @pytest.mark.asyncio
    async def test_wrapper_invoke(self):
        """Test A2A wrapper invocation."""
        # Create mock agent
        mock_agent = AsyncMock()
        mock_agent.ainvoke.return_value = {
            "messages": [Mock(content="Test response")]
        }

        # Create agent card
        card = create_agent_card(
            name="Test Agent",
            description="Test"
        )

        # Create wrapper
        wrapper = A2AWrapper(
            agent=mock_agent,
            agent_card=card
        )

        # Test invocation
        result = await wrapper.invoke("test message")

        assert result["status"] == "success"
        assert "response" in result
        mock_agent.ainvoke.assert_called_once()

    @pytest.mark.asyncio
    async def test_wrapper_error_handling(self):
        """Test A2A wrapper error handling."""
        # Create mock agent that raises error
        mock_agent = AsyncMock()
        mock_agent.ainvoke.side_effect = Exception("Test error")

        card = create_agent_card(name="Test Agent", description="Test")
        wrapper = A2AWrapper(agent=mock_agent, agent_card=card)

        result = await wrapper.invoke("test message")

        assert result["status"] == "error"
        assert "error" in result
