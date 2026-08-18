from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "FinPilot AI API"
    app_version: str = "0.1.0"
    environment: str = "development"

    database_url: str

    frontend_url: str = "http://localhost:3000"

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    max_csv_bytes: int = Field(default=5 * 1024 * 1024)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
