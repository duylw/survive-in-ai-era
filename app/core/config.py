from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "local"
    log_level: str = "INFO"
    json_logs: bool = True

    database_url: str = "postgresql://postgres:postgres@localhost:5432/taroadmap"
    database_pool_min: int = 2
    database_pool_max: int = 10

    redis_url: str = "redis://localhost:6379/0"
    arq_max_tries: int = 3
    arq_job_timeout_seconds: int = 30
    arq_shutdown_grace_seconds: int = 10

    # Week 2: Rate limiting & concurrency guardrails
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    max_concurrent_streams: int = 20

    llm_provider: str = "mock"
    openai_api_key: str = ""


settings = Settings()
