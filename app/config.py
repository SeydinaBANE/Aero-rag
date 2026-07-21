from __future__ import annotations

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM — OpenRouter
    openrouter_api_key: str = Field(..., description="OpenRouter API key (required)")
    openrouter_model: str = Field(default="anthropic/claude-sonnet-4-6")
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1")
    openrouter_site_url: str = Field(default="https://aerorag.dev")
    llm_timeout: int = Field(default=60, description="LLM request timeout in seconds")

    # Database
    database_url: str = Field(..., description="Async postgres URL (postgresql+asyncpg://...)")
    db_pool_size: int = Field(default=5, description="Sync DB connection pool size")
    db_max_overflow: int = Field(default=10, description="Sync DB max overflow connections")

    # Embeddings
    embedding_model: str = Field(default="sentence-transformers/all-mpnet-base-v2")
    embedding_dimension: int = Field(default=768)

    # RAG retrieval
    retriever_top_k: int = Field(default=5, ge=1, le=20)
    retriever_score_threshold: float = Field(default=0.5, ge=0.0, le=1.0)

    # API
    api_keys: list[str] = Field(
        default_factory=list, description="Valid API keys (empty = no auth)"
    )
    log_level: str = Field(default="info")
    rate_limit: str = Field(default="20/minute")
    cors_origins: list[str] = Field(default=["http://localhost:3000"])

    @model_validator(mode="after")
    def validate_database_url(self) -> Settings:
        """Ensure DATABASE_URL starts with a PostgreSQL scheme."""
        if not self.database_url.startswith("postgresql"):
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return self


settings = Settings()
