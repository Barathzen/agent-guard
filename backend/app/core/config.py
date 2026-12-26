from pathlib import Path

from pydantic import model_validator, SecretStr
from typing import Literal
from pydantic_settings import BaseSettings

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent

class Settings(BaseSettings):
    APP_ENV: str = "development"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/agentguard"
    GATEWAY_API_KEY: str = "dev-gateway-key"
    CORS_ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    LLM_PROVIDER: Literal["mock", "openai", "anthropic", "gemini"] = "mock"
    OPENAI_API_KEY: SecretStr = SecretStr("")
    ANTHROPIC_API_KEY: SecretStr = SecretStr("")
    GEMINI_API_KEY: SecretStr = SecretStr("")
    GATEWAY_TIMEOUT_SECONDS: float = 30.0
    RESERVATION_STALENESS_MINUTES: int = 60
    RESERVATION_RECOVERY_INTERVAL_MINUTES: int = 5
    MONITORING_SSE_INTERVAL_SECONDS: float = 5.0
    RUNAWAY_WINDOW_MINUTES: int = 60
    RUNAWAY_MONTHLY_BUDGET_PCT: int = 20

    @model_validator(mode="after")
    def validate_production(self):
        if self.LLM_PROVIDER != "mock":
            key = getattr(self, self.LLM_PROVIDER.upper() + "_API_KEY")
            if not key.get_secret_value().strip():
                raise ValueError("Selected LLM provider requires an API key")
        if self.APP_ENV.strip().lower() in {"production", "prod"}:
            if self.GATEWAY_API_KEY.strip() == "dev-gateway-key" or len(self.GATEWAY_API_KEY.strip()) < 32:
                raise ValueError("Production requires a non-default gateway API key of at least 32 characters")
            if "*" in self.CORS_ALLOWED_ORIGINS:
                raise ValueError("Production CORS must use explicit origins")
        return self

    class Config:
        env_file = (str(BACKEND_DIR / ".env"), str(ROOT_DIR / ".env"))
        extra = "ignore"

settings = Settings()