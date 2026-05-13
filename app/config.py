"""Configuration loader — loads from .env file with sensible defaults."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Claude API (legacy, kept for backwards compatibility)
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    # LLM Provider — unified config
    llm_provider: str = os.getenv("LLM_PROVIDER", "anthropic")  # "anthropic" | "openai"
    llm_api_key: str = os.getenv("LLM_API_KEY", "")              # fallback: ANTHROPIC_API_KEY or request header
    llm_model: str = os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")
    llm_api_base: str = os.getenv("LLM_API_BASE", "")

    # Database
    database_path: str = os.getenv("DATABASE_PATH", "./data/zhaopin.db")

    # Scraper
    scrape_interval_hours: int = int(os.getenv("SCRAPE_INTERVAL_HOURS", "6"))

    # App
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    debug: bool = os.getenv("DEBUG", "").lower() in ("1", "true", "yes")

    # Ensure paths are absolute
    @property
    def db_path(self) -> str:
        p = self.database_path
        if not os.path.isabs(p):
            p = os.path.join(Path(__file__).resolve().parent.parent, p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p


settings = Settings()
