# Makefile for LangGraph A2A Template

.PHONY: help install test lint format clean run-simple run-multiagent run-langchain docker-build docker-run

help:
	@echo "LangGraph A2A Template - Available Commands:"
	@echo ""
	@echo "Setup:"
	@echo "  make install          Install dependencies"
	@echo "  make install-dev      Install with dev dependencies"
	@echo ""
	@echo "Development:"
	@echo "  make format           Format code with black"
	@echo "  make lint             Run ruff linter"
	@echo "  make test             Run tests"
	@echo "  make clean            Clean build artifacts"
	@echo ""
	@echo "Run Servers:"
	@echo "  make run-simple       Run simple LangGraph agent (port 8000)"
	@echo "  make run-multiagent   Run multiagent system (port 8001)"
	@echo "  make run-langchain    Run LangChain agent (port 8002)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build     Build Docker image"
	@echo "  make docker-run       Run Docker container"

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements.txt
	pip install pytest pytest-asyncio black ruff mypy

format:
	black .
	ruff check --fix .

lint:
	ruff check .
	mypy .

test:
	pytest tests/ -v

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf build/ dist/ *.egg-info
	rm -rf .pytest_cache/ .mypy_cache/ .ruff_cache/

run-simple:
	python examples/run_langgraph_create_agent.py

run-multiagent:
	python examples/run_langgraph_custom.py

run-langchain:
	python examples/run_langchain_agent.py

docker-build:
	docker build -t langgraph-a2a-template .

docker-run:
	docker run -p 8000:8000 --env-file .env langgraph-a2a-template
