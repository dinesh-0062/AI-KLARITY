from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed configuration; local development works without secrets."""

    DATABASE_URL: str = "sqlite:///./ai_klarity.db"
    FIREBASE_CREDENTIALS_PATH: str = "firebase-service-account.json"
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    AI_MODE: str = "mock"
    LLM_API_KEY: str | None = None
    LLM_MODEL: str = "gemini-3.6-flash"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.6-flash"
    MAX_UPLOAD_MB: int = 5
    SANDBOX_SOCKET_PATH: str = "/run/sandbox/runner.sock"
    JOB_MARKET_API_KEY: str | None = None
    JOB_MARKET_API_URL: str | None = None
    SECRET_KEY: str = "local-development-only-change-before-deploying"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
