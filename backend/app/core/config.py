from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./chat.db"
    cors_origins: list[str] = ["http://localhost:5173"]

    jwt_secret: str = "dev-only-insecure-secret-change-me-in-env"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60

    # Any "provider:model" string supported by langchain's init_chat_model.
    llm_model: str = "anthropic:claude-sonnet-5-5"
    llm_temperature: float = 0.2
    tavily_api_key: str | None = None
    history_messages: int = 20

    system_prompt: str = (
        "You are a concise, helpful assistant. Use the web_search tool for anything that "
        "depends on current events or facts you are unsure about, and cite the URLs you used. "
        "Use the calculator for arithmetic instead of computing in your head."
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
