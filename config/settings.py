import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # Application Info
    APP_NAME: str = "Agent WAF Enterprise Gateway"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    # Backend Mock Tool Microservices URL
    TARGET_TOOL_BASE_URL: str = "http://localhost:8001"

    # Storage & Persistence
    # Supports postgresql+asyncpg:// or sqlite+aiosqlite:///
    DATABASE_URL: str = "sqlite+aiosqlite:///./agent_waf.db"
    # Redis URL: redis://localhost:6379/0 (if empty, uses high-speed in-memory fakeredis)
    REDIS_URL: Optional[str] = None

    # Global WAF Policy Mode: "enforce", "shadow", "disabled"
    WAF_GLOBAL_MODE: str = "enforce"

    # LLM Providers (Optional for Live LLM Agents)
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    DEFAULT_MODEL: str = "gpt-4o-mini"

    # Rules file path
    RULES_CONFIG_PATH: str = os.path.join(
        os.path.dirname(__file__), "rules.yaml"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
