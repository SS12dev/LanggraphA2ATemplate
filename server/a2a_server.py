"""
A2A Protocol server implementation using FastAPI.
Exposes agents through A2A-compliant HTTP endpoints.
"""

from typing import Any
import uvicorn

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import settings, setup_logging
from core.logging import get_logger
from core.logging.logger import LoggerContext, log_a2a_event
from core.a2a import A2AWrapper, AgentCard, create_agent_card, SkillRegistry

logger = get_logger(__name__)


# Request/Response models
class InvokeRequest(BaseModel):
    """Request model for agent invocation."""
    message: str
    thread_id: str | None = None
    metadata: dict[str, Any] | None = None


class SkillInvokeRequest(BaseModel):
    """Request model for skill invocation."""
    skill_id: str
    parameters: dict[str, Any]


class A2AServer:
    """
    A2A Protocol server for exposing agents.
    Provides HTTP endpoints following A2A specification.
    """

    def __init__(
        self,
        agent_wrapper: A2AWrapper,
        agent_card: AgentCard | None = None
    ):
        """
        Initialize A2A server.

        Args:
            agent_wrapper: A2A-wrapped agent
            agent_card: Optional custom agent card
        """
        self.agent_wrapper = agent_wrapper
        self.agent_card = agent_card or agent_wrapper.agent_card
        self.app = FastAPI(
            title=self.agent_card.name,
            description=self.agent_card.description,
            version=self.agent_card.version
        )
        self.logger = get_logger(__name__)

        # Setup CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Register routes
        self._register_routes()

        self.logger.info(
            "a2a_server_initialized",
            agent=self.agent_card.name,
            version=self.agent_card.version
        )

    def _register_routes(self) -> None:
        """Register all A2A protocol routes."""

        @self.app.get("/")
        async def root():
            """Root endpoint."""
            return {
                "name": self.agent_card.name,
                "description": self.agent_card.description,
                "version": self.agent_card.version,
                "endpoints": self.agent_card.endpoints
            }

        @self.app.get("/.well-known/agent-card.json")
        async def get_agent_card():
            """
            A2A Protocol: Agent Card endpoint.
            Returns agent capabilities and metadata.
            """
            log_a2a_event(
                self.logger,
                "agent_card_request",
                "incoming"
            )
            return JSONResponse(content=self.agent_wrapper.get_agent_card())

        @self.app.post("/api/v1/invoke")
        async def invoke(request: InvokeRequest):
            """
            A2A Protocol: Invoke endpoint.
            Synchronously invoke the agent.
            """
            with LoggerContext() as trace_id:
                log_a2a_event(
                    self.logger,
                    "invoke_request",
                    "incoming",
                    trace_id=trace_id,
                    thread_id=request.thread_id
                )

                try:
                    # Prepare config
                    config = None
                    if request.thread_id:
                        config = {
                            "configurable": {"thread_id": request.thread_id}
                        }

                    # Invoke agent
                    result = await self.agent_wrapper.invoke(
                        request.message,
                        config=config
                    )

                    log_a2a_event(
                        self.logger,
                        "invoke_response",
                        "outgoing",
                        trace_id=trace_id,
                        status=result.get("status")
                    )

                    return JSONResponse(content=result)

                except Exception as e:
                    self.logger.error(
                        "invoke_error",
                        trace_id=trace_id,
                        error=str(e)
                    )
                    raise HTTPException(status_code=500, detail=str(e))

        @self.app.post("/api/v1/stream")
        async def stream(request: InvokeRequest):
            """
            A2A Protocol: Stream endpoint.
            Stream agent responses.
            """
            with LoggerContext() as trace_id:
                log_a2a_event(
                    self.logger,
                    "stream_request",
                    "incoming",
                    trace_id=trace_id
                )

                async def generate():
                    """Generate streaming response."""
                    try:
                        config = None
                        if request.thread_id:
                            config = {
                                "configurable": {"thread_id": request.thread_id}
                            }

                        async for chunk in self.agent_wrapper.stream(
                            request.message,
                            config=config
                        ):
                            import json
                            yield f"data: {json.dumps(chunk)}\n\n"

                    except Exception as e:
                        self.logger.error(
                            "stream_error",
                            trace_id=trace_id,
                            error=str(e)
                        )
                        import json
                        yield f"data: {json.dumps({'status': 'error', 'error': str(e)})}\n\n"

                return StreamingResponse(
                    generate(),
                    media_type="text/event-stream"
                )

        @self.app.post("/api/v1/skills/{skill_id}")
        async def invoke_skill(skill_id: str, request: SkillInvokeRequest):
            """
            A2A Protocol: Skill invocation endpoint.
            Invoke a specific skill by ID.
            """
            with LoggerContext() as trace_id:
                log_a2a_event(
                    self.logger,
                    "skill_invoke_request",
                    "incoming",
                    trace_id=trace_id,
                    skill_id=skill_id
                )

                try:
                    result = await self.agent_wrapper.invoke_skill(
                        skill_id,
                        **request.parameters
                    )

                    return JSONResponse(content=result)

                except Exception as e:
                    self.logger.error(
                        "skill_invoke_error",
                        trace_id=trace_id,
                        skill_id=skill_id,
                        error=str(e)
                    )
                    raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/health")
        async def health():
            """Health check endpoint."""
            return {"status": "healthy", "agent": self.agent_card.name}

    def run(
        self,
        host: str | None = None,
        port: int | None = None,
        **kwargs: Any
    ) -> None:
        """
        Run the A2A server.

        Args:
            host: Server host (defaults to settings)
            port: Server port (defaults to settings)
            **kwargs: Additional uvicorn arguments
        """
        host = host or settings.a2a_server_host
        port = port or settings.a2a_server_port

        self.logger.info(
            "a2a_server_starting",
            host=host,
            port=port,
            agent=self.agent_card.name
        )

        uvicorn.run(
            self.app,
            host=host,
            port=port,
            **kwargs
        )


def create_a2a_server(
    agent: Any,
    agent_name: str | None = None,
    agent_description: str | None = None,
    skills: SkillRegistry | None = None
) -> A2AServer:
    """
    Create an A2A server for an agent.

    Args:
        agent: LangGraph or LangChain agent
        agent_name: Optional agent name
        agent_description: Optional agent description
        skills: Optional skill registry

    Returns:
        Configured A2AServer instance
    """
    # Create agent card
    agent_card = create_agent_card(
        name=agent_name,
        description=agent_description,
        skills=skills.to_dict_list() if skills else []
    )

    # Wrap agent with A2A
    wrapper = A2AWrapper(
        agent=agent,
        agent_card=agent_card,
        skill_registry=skills
    )

    # Create server
    server = A2AServer(wrapper, agent_card)

    return server


if __name__ == "__main__":
    # Example: Run server with simple agent
    from agents.langgraph import create_simple_agent

    setup_logging()

    agent = create_simple_agent()
    server = create_a2a_server(
        agent,
        agent_name="Simple Research Agent",
        agent_description="A simple agent with search and calculation capabilities"
    )

    server.run()
