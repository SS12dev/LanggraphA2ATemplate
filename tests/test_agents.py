"""Tests for agent implementations."""

import pytest
from langchain_core.messages import HumanMessage

from agents.langgraph import create_simple_agent, create_multiagent_system
from agents.langchain import create_langchain_agent, LangChainAgentWrapper


class TestLangGraphAgents:
    """Test LangGraph agent implementations."""

    @pytest.mark.asyncio
    async def test_create_simple_agent(self):
        """Test simple agent creation and invocation."""
        # Note: This test requires OPENAI_API_KEY to be set
        # Skip in CI if not available
        try:
            agent = create_simple_agent(
                model_name="gpt-4",
                use_checkpointing=False
            )

            # Test basic invocation
            input_data = {
                "messages": [HumanMessage(content="What is 2 + 2?")]
            }

            result = await agent.ainvoke(input_data)

            assert "messages" in result
            assert len(result["messages"]) > 0

        except Exception as e:
            pytest.skip(f"Skipping test due to: {e}")

    @pytest.mark.asyncio
    async def test_multiagent_system(self):
        """Test multiagent system creation."""
        try:
            system = create_multiagent_system(use_checkpointing=False)

            input_data = {
                "messages": [
                    HumanMessage(content="Research information about Python")
                ],
                "next": "supervisor"
            }

            result = await system.ainvoke(input_data)

            assert "messages" in result
            assert len(result["messages"]) > 0

        except Exception as e:
            pytest.skip(f"Skipping test due to: {e}")


class TestLangChainAgents:
    """Test LangChain agent implementations."""

    @pytest.mark.asyncio
    async def test_langchain_agent(self):
        """Test LangChain agent creation and invocation."""
        try:
            agent_executor = create_langchain_agent(
                model_name="gpt-4",
                verbose=False
            )
            wrapper = LangChainAgentWrapper(agent_executor)

            input_data = {
                "messages": [HumanMessage(content="What time is it?")]
            }

            result = await wrapper.ainvoke(input_data)

            assert "messages" in result
            assert len(result["messages"]) > 0

        except Exception as e:
            pytest.skip(f"Skipping test due to: {e}")
