"""Application settings, loaded from environment / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- TMDB ---
    tmdb_api_key: str = ""
    tmdb_base_url: str = "https://api.themoviedb.org/3"
    tmdb_image_base: str = "https://image.tmdb.org/t/p/w500"
    tmdb_timeout: float = 10.0
    tmdb_cache_size: int = 2048

    # --- Apriori thresholds ---
    min_support: float = 0.03
    min_confidence: float = 0.3
    min_lift: float = 1.0
    top_n: int = 10

    # --- Artifacts ---
    artifacts_dir: Path = BASE_DIR / "artifacts"
    rules_file: str = "rules.parquet"
    catalog_file: str = "catalog.parquet"

    # --- API ---
    app_name: str = "Video Recommender API"
    cors_origins: list[str] = ["*"]

    @property
    def rules_path(self) -> Path:
        return self.artifacts_dir / self.rules_file

    @property
    def catalog_path(self) -> Path:
        return self.artifacts_dir / self.catalog_file


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
