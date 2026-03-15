"""
Configuration for Competitor Monitor app.
Loads from .env in project root or venv/.env. Для desktop exe — .env рядом с исполняемым файлом.
"""
import logging
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _env_paths():
    """Resolve .env paths: exe dir (если сборка), затем project root, venv."""
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        yield exe_dir / ".env"
    root = Path(__file__).resolve().parent.parent
    yield root / ".env"
    venv = root / "venv" / ".env"
    if venv.exists():
        yield venv


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(p) for p in _env_paths()],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_vision_model: str = "gpt-4o-mini"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # URL сайтов конкурентов для автоматического сбора (через Selenium)
    # В .env: COMPETITOR_URLS=https://example.com,https://competitor2.com
    competitor_urls: str = ""

    @property
    def competitor_urls_list(self) -> list[str]:
        """Список URL конкурентов из конфига (разделитель — запятая)."""
        if not self.competitor_urls:
            return []
        return [u.strip() for u in self.competitor_urls.split(",") if u.strip()]

    @property
    def proxy_api_key(self) -> str:
        """Alias for run.py display; uses OPENAI_API_KEY."""
        return self.openai_api_key


settings = Settings()

logger = logging.getLogger("competitor_monitor")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
