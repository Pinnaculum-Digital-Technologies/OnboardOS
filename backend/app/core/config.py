from pathlib import Path
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_DIR / ".env"), str(PROJECT_DIR / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_ENV: str = "development"
    FRONTEND_URL: str = "http://localhost:3003"
    SECRET_KEY: str = "change-me"

    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str = "onboardos-agent-artifacts"
    CLOUDWATCH_LOG_GROUP: str = "/onboardos/agents"

    NOVA_ACT_API_KEY: str | None = None
    CHROME_BIN: str | None = None
    SESSIONS_DIR: str = "./sessions"
    DATABASE_PATH: str = "./data/onboardos.db"
    SERVICE_TEMPLATES_PATH: str = "./data/service_templates.json"
    GITHUB_ORG: str = "YOUR_ORG"
    AGENT_EXECUTION_MODE: Literal["nova_act"] = "nova_act"
    NOVA_ACT_HEADLESS: bool = True
    NOVA_ACT_BOOTSTRAP_TIMEOUT_SECONDS: float = 90.0
    NOVA_ACT_LOGS_DIR: str = "./logs/nova_act"
    NOVA_ACT_IGNORE_HTTPS_ERRORS: bool = True
    SECRETS_PREFIX: str = "onboardos"
    USE_MOCK_SECRETS: bool = True

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
