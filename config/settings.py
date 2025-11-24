"""Application settings using Pydantic for configuration management."""

from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # API Keys
    openai_api_key: str = Field(default="", description="OpenAI API key")
    anthropic_api_key: str = Field(default="", description="Anthropic API key")

    # A2A Configuration
    a2a_agent_name: str = Field(
        default="MultiAgent System",
        description="Name of the A2A agent"
    )
    a2a_agent_description: str = Field(
        default="A modular multiagent system using LangGraph and A2A protocol",
        description="Description of the A2A agent"
    )
    a2a_server_host: str = Field(default="0.0.0.0", description="A2A server host")
    a2a_server_port: int = Field(default=8000, description="A2A server port")
    a2a_server_base_url: str = Field(
        default="http://localhost:8000",
        description="Base URL for A2A server"
    )

    # LangGraph Configuration
    langgraph_recursion_limit: int = Field(
        default=50,
        description="Maximum recursion depth for LangGraph"
    )
    langgraph_checkpoint_backend: Literal["sqlite", "redis", "memory"] = Field(
        default="sqlite",
        description="Backend for LangGraph checkpoints"
    )

    # Memory and Persistence
    sqlite_db_path: str = Field(
        default="./data/checkpoints.db",
        description="SQLite database path for checkpoints"
    )
    redis_host: str = Field(default="localhost", description="Redis host")
    redis_port: int = Field(default=6379, description="Redis port")
    redis_db: int = Field(default=0, description="Redis database number")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging level"
    )
    log_format: Literal["json", "text"] = Field(
        default="json",
        description="Log format (json or text)"
    )
    log_file: str = Field(
        default="./logs/app.log",
        description="Log file path"
    )

    # Environment
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment"
    )


# Singleton instance
settings = Settings()
