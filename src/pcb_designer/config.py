"""Runtime settings loaded from environment / .env file."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderName = Literal["anthropic", "openai", "local", "deepseek"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="PCB_",
        extra="ignore",
        populate_by_name=True,
    )

    llm_provider: ProviderName = "anthropic"
    llm_model: str = "claude-sonnet-4-6"
    artifact_dir: Path = Field(default=Path("./artifacts"))

    local_base_url: str = "http://localhost:11434/v1"
    local_api_key: str = "ollama"

    deepseek_base_url: str = "https://api.deepseek.com/v1"

    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    deepseek_api_key: str | None = Field(default=None, alias="DEEPSEEK_API_KEY")

    def ensure_artifact_dir(self) -> Path:
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        return self.artifact_dir


def load_settings() -> Settings:
    return Settings()
