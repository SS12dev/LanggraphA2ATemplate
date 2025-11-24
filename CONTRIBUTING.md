# Contributing to LangGraph A2A Template

Thank you for your interest in contributing! This document provides guidelines and best practices.

## Development Setup

1. Fork and clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
3. Install development dependencies:
   ```bash
   make install-dev
   ```
4. Copy `.env.example` to `.env` and configure

## Code Standards

### Python Style

- Follow PEP 8 guidelines
- Use type hints for all function signatures
- Maximum line length: 100 characters
- Use Black for formatting: `make format`
- Use Ruff for linting: `make lint`

### Documentation

- All modules must have docstrings
- All classes must have docstrings
- All public functions must have docstrings with:
  - Description
  - Args section
  - Returns section
  - Raises section (if applicable)

Example:
```python
def my_function(param: str) -> dict[str, Any]:
    """
    Brief description of the function.

    Args:
        param: Description of parameter

    Returns:
        Description of return value

    Raises:
        ValueError: Description of when this is raised
    """
    pass
```

### Logging

- Use structured logging via `get_logger(__name__)`
- Log at appropriate levels:
  - DEBUG: Detailed diagnostic information
  - INFO: General informational messages
  - WARNING: Warning messages
  - ERROR: Error messages
  - CRITICAL: Critical issues

Example:
```python
from core.logging import get_logger

logger = get_logger(__name__)
logger.info("operation_complete", entity_id=123, status="success")
```

### Testing

- Write tests for all new functionality
- Use pytest and pytest-asyncio
- Aim for >80% code coverage
- Run tests: `make test`

Example:
```python
import pytest

class TestMyFeature:
    @pytest.mark.asyncio
    async def test_my_async_function(self):
        result = await my_async_function()
        assert result == expected_value
```

## Project Structure

### Adding New Agents

1. Create agent module in `agents/langgraph/` or `agents/langchain/`
2. Implement following the existing patterns
3. Add to `__init__.py` exports
4. Create example script in `examples/`
5. Add tests in `tests/`
6. Update documentation

### Adding New A2A Skills

1. Define skill using `AgentSkill` model
2. Implement handler function
3. Register with `SkillRegistry`
4. Update agent card
5. Add tests
6. Document in README

### Adding New Tools

1. Use `@tool` decorator
2. Include comprehensive docstring
3. Add parameter type hints
4. Add to appropriate agent
5. Test thoroughly

Example:
```python
from langchain_core.tools import tool

@tool
def my_tool(input: str) -> str:
    """
    Tool description for the LLM.

    Args:
        input: Description of input parameter

    Returns:
        Description of output
    """
    # Implementation
    return result
```

## Pull Request Process

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make changes following code standards
3. Write/update tests
4. Update documentation
5. Run formatters and linters:
   ```bash
   make format
   make lint
   make test
   ```
6. Commit with clear messages (see below)
7. Push to your fork
8. Create Pull Request with:
   - Clear description
   - Reference to related issues
   - Test results
   - Documentation updates

## Commit Message Guidelines

Format:
```
<type>: <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Test additions/changes
- `chore`: Build/tooling changes

Example:
```
feat: Add Redis checkpoint support

Implement Redis-based checkpoint saver for multi-instance deployments.
Includes configuration, connection pooling, and error handling.

Closes #123
```

## Code Review Guidelines

### For Contributors

- Respond to feedback promptly
- Be open to suggestions
- Ask questions if unclear
- Update PR based on feedback

### For Reviewers

- Be respectful and constructive
- Explain reasoning behind suggestions
- Approve when standards are met
- Test changes locally when possible

## Areas for Contribution

### High Priority

- Additional agent patterns (Swarm, Hierarchical Teams)
- Enhanced observability (OpenTelemetry, metrics)
- Security features (authentication, rate limiting)
- Integration tests
- Performance optimizations

### Documentation

- More examples and tutorials
- Architecture diagrams
- API documentation
- Deployment guides
- Video tutorials

### Testing

- Integration tests
- Load testing
- A2A protocol compliance tests
- Edge case coverage

### Tools and Skills

- Additional built-in tools
- Skill marketplace/registry
- Tool testing framework

## Questions or Issues?

- Check existing issues first
- Create new issue with:
  - Clear title
  - Detailed description
  - Steps to reproduce (for bugs)
  - Expected vs actual behavior
  - Environment details

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
