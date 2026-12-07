from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    store_db: Path = Path("data/store.sqlite3")
    analysis_db: Path = Path("data/analysis.sqlite3")
    store_url: str = "http://127.0.0.1:8001"
    analysis_url: str = "http://127.0.0.1:8002"


settings = Settings()
