# Architecture Documentation

## Overview

This template implements a modular architecture for building multiagent systems using LangGraph and Google's A2A (Agent-to-Agent) protocol. The design emphasizes:

- Modularity and reusability
- Production-ready patterns
- Industry best practices
- Clear separation of concerns

## Architecture Layers

### 1. Configuration Layer (`config/`)

Manages all application configuration using Pydantic settings.

**Components:**
- `settings.py`: Environment-based configuration
- `logging_config.py`: Structured logging setup

**Key Features:**
- Type-safe configuration with Pydantic
- Environment variable support with `.env` files
- Validation and default values
- Multiple environment support (dev, staging, prod)

### 2. Core Layer (`core/`)

Provides foundational utilities and abstractions.

#### A2A Protocol (`core/a2a/`)

Implements Google's A2A protocol for agent interoperability.

**Components:**
- `agent_card.py`: Agent identity and capabilities
- `skills.py`: Skill definition and registry
- `wrapper.py`: A2A protocol wrapper for agents

**Design Patterns:**
- Registry pattern for skill management
- Adapter pattern for protocol wrapping
- Builder pattern for agent cards

#### Memory Management (`core/memory/`)

Handles conversation persistence and memory.

**Components:**
- `persistence.py`: Checkpoint management (SQLite, Redis, Memory)
- `memory_manager.py`: Conversation history and context

**Features:**
- Pluggable backend support
- Automatic trimming and summarization
- Context window management

#### Logging (`core/logging/`)

Production-ready structured logging.

**Components:**
- `logger.py`: Context-aware logging utilities

**Features:**
- Trace ID tracking across requests
- Structured JSON logging
- Agent-specific event logging
- A2A protocol event tracking

### 3. Agent Layer (`agents/`)

Implements different agent patterns.

#### LangGraph Agents (`agents/langgraph/`)

**create_agent Approach:**
- Uses `create_react_agent` function
- Suitable for single-purpose agents
- Minimal boilerplate
- Standard ReAct pattern

**Custom Class Approach:**
- Full control over agent behavior
- Supervisor architecture
- Multiple specialized workers
- Custom routing logic

#### LangChain Agents (`agents/langchain/`)

**Traditional AgentExecutor:**
- Backward compatibility
- OpenAI Functions integration
- Standard tool calling
- Wrapper for LangGraph compatibility

### 4. Server Layer (`server/`)

Exposes agents via A2A-compliant HTTP API.

**Components:**
- `a2a_server.py`: FastAPI-based server

**Endpoints:**
- `GET /.well-known/agent-card.json`: Agent discovery
- `POST /api/v1/invoke`: Synchronous invocation
- `POST /api/v1/stream`: Streaming responses
- `POST /api/v1/skills/{skill_id}`: Skill invocation
- `GET /health`: Health check

**Features:**
- CORS support
- Request tracing
- Error handling
- Streaming responses

### 5. Client Layer (`client/`)

Client library for A2A communication.

**Components:**
- `a2a_client.py`: HTTP client for A2A agents

**Capabilities:**
- Agent discovery
- Synchronous invocation
- Streaming support
- Skill execution
- Health checks

## Design Patterns

### 1. Repository Pattern
Used in persistence layer for checkpoint management.

### 2. Strategy Pattern
Used for pluggable checkpoint backends (SQLite, Redis, Memory).

### 3. Adapter Pattern
Used in A2A wrapper to adapt agents to protocol.

### 4. Registry Pattern
Used for skill management and discovery.

### 5. Builder Pattern
Used for agent card creation with defaults.

### 6. Wrapper Pattern
Used to provide LangGraph-compatible interface for LangChain agents.

## Data Flow

### Synchronous Invocation

```
Client Request
    ↓
FastAPI Server (a2a_server.py)
    ↓
A2A Wrapper (wrapper.py)
    ↓
LangGraph/LangChain Agent
    ↓
Tools Execution
    ↓
Response Generation
    ↓
A2A Wrapper (format response)
    ↓
FastAPI Server (JSON response)
    ↓
Client Response
```

### Streaming Invocation

```
Client Request
    ↓
FastAPI Server (streaming endpoint)
    ↓
A2A Wrapper (stream method)
    ↓
LangGraph Agent (astream)
    ↓
For each chunk:
    Tool Execution → Chunk Generation → SSE Event
    ↓
Client (receives stream)
```

### Checkpointing Flow

```
Agent Invocation with thread_id
    ↓
LangGraph Runtime
    ↓
Checkpoint Saver (get checkpoint)
    ↓
Backend (SQLite/Redis/Memory)
    ↓
Restore State
    ↓
Execute Agent
    ↓
Save Checkpoint
    ↓
Backend (SQLite/Redis/Memory)
```

## Agent Architectures

### 1. Simple ReAct Agent

```
User Input
    ↓
ReAct Loop:
    Thought → Action (Tool Call) → Observation
    ↓
Final Response
```

### 2. Supervisor Multiagent

```
User Input
    ↓
Supervisor Agent
    ↓
Route to Worker:
    - Research Worker
    - Analysis Worker
    - Code Worker
    ↓
Worker Execution
    ↓
Back to Supervisor
    ↓
Route to Next Worker or Finish
    ↓
Final Response
```

### 3. Swarm Architecture (Future)

```
User Input
    ↓
Active Agent
    ↓
Execute or Handoff:
    - Execute task
    - Handoff to peer agent
    ↓
Next Active Agent
    ↓
Repeat until completion
    ↓
Final Response
```

## State Management

### Agent State Schema

```python
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    next: str  # For routing in multiagent systems
```

### Message Flow

Messages are accumulated using the `operator.add` reducer, allowing each node to append to the conversation history.

## Extensibility Points

### 1. Custom Tools
Add new tools to any agent:

```python
@tool
def my_custom_tool(input: str) -> str:
    """Tool description."""
    return result
```

### 2. Custom Agents
Extend the WorkerAgent class:

```python
class MyCustomAgent(WorkerAgent):
    async def execute(self, state):
        # Custom logic
        return await super().execute(state)
```

### 3. Custom Checkpointers
Implement `BaseCheckpointSaver`:

```python
class MyCheckpointer(BaseCheckpointSaver):
    # Implement required methods
    pass
```

### 4. Custom Skills
Register new A2A skills:

```python
skill = AgentSkill(
    id="my_skill",
    name="My Skill",
    description="Custom skill"
)
registry.register_skill(skill, handler)
```

## Performance Considerations

### 1. Checkpointing
- SQLite: Good for single-instance deployments
- Redis: Required for multi-instance deployments
- Memory: Development only

### 2. Streaming
- Use streaming for long-running tasks
- Reduces perceived latency
- Enables progress updates

### 3. Memory Management
- Automatic message history trimming
- Context window optimization
- Summarization for long conversations

### 4. Logging
- JSON format for production (structured)
- Text format for development (readable)
- Trace IDs for request tracking

## Security Considerations

### 1. API Keys
- Never commit to version control
- Use environment variables
- Rotate regularly

### 2. Input Validation
- Pydantic models for request validation
- Sanitize user inputs
- Rate limiting (not implemented, add as needed)

### 3. Tool Safety
- Validate tool parameters
- Sandbox tool execution
- Audit tool usage

### 4. Authentication
- Not implemented in template
- Add JWT or API key auth as needed
- Consider OAuth for production

## Monitoring and Observability

### 1. Logging
- All agent events logged
- A2A protocol events tracked
- Trace IDs for correlation

### 2. Metrics (To Add)
- Request duration
- Token usage
- Error rates
- Tool invocation counts

### 3. Tracing
- LoggerContext provides trace IDs
- Correlate logs across services
- Track request flow

## Deployment Strategies

### 1. Single Instance
- SQLite checkpointing
- Simplest deployment
- Good for development

### 2. Multi-Instance
- Redis checkpointing required
- Load balancer needed
- Shared state across instances

### 3. Containerized
- Docker/Kubernetes
- Health checks enabled
- Resource limits configured

## Future Enhancements

### Planned Features

1. **Advanced Routing**
   - Dynamic agent selection
   - Load-based routing
   - Capability-based matching

2. **Observability**
   - OpenTelemetry integration
   - Metrics collection
   - Distributed tracing

3. **Security**
   - Authentication middleware
   - Rate limiting
   - API key management

4. **Agent Patterns**
   - Swarm architecture
   - Hierarchical teams
   - Plan-and-execute

5. **Testing**
   - Integration tests
   - Load testing
   - A2A protocol compliance tests

## References

- [LangGraph Conceptual Guide](https://langchain-ai.github.io/langgraph/)
- [A2A Protocol Specification](https://a2a-protocol.org/)
- [LangChain Agent Guide](https://python.langchain.com/docs/modules/agents/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
